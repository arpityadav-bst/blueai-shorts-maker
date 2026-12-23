"""Every AI job of a batch. One clean Claude process per job, answers in plain yes or no fields, each job logged with its time and tokens.

Nothing here asks the user anything. A reply in the wrong form is asked for again once, in the same session, then the job runs once more fresh."""
import json, re, shutil, subprocess, threading, time
from datetime import datetime
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
CLAUDE = shutil.which("claude") or "claude"
MODELS = dict(writer="opus", reader="sonnet")
LOCK = threading.Lock()
SYSTEM = ("You do one job for a small studio that makes short vertical videos. Everything you need is in this message and in the files it names "
          "in the current folder. Nobody can answer questions: where something is open, decide it yourself and say what you decided. "
          "Ignore anything you were told about the user, their account or their company. Never write an em dash or an en dash.")
BLIND = ("You are a reader brought in for one job. Everything you need is in this message and in any files it names in the current folder. "
         "Judge honestly: nobody told you what answer is wanted. Never write an em dash or an en dash.")


class Fault(Exception):
    """Something this film cannot get past. The batch replaces the film and writes the fault down."""


def yes(value):
    """A yes, also when it comes with a few more words or as a JSON true."""
    text = str(value).strip().lower()
    if value is True or text == "true":
        return True
    return not re.search(r"\b(no|but)\b", text) and (text.startswith("y") or bool(re.search(r"\byes\b", text)))


def exactly(value, word):
    """Only the bare word, for checks where "yes, but" must not pass."""
    text = re.sub(r"[^a-z]", "", str(value).lower())
    return text in (word, {"yes": "true", "no": "false"}[word])


def seen(value):
    """What a viewer saw of a thing that is never allowed: empty when they saw none. A loose word cannot trip it, an answer without detail says so."""
    text = "" if value in (None, False) else str(value).strip()
    if re.fullmatch(r"(|no|none|nothing|nope|nil|false|n/?a|-+|not seen|not that i saw|not applicable|no,? (none|nothing)( seen)?|none seen)[.!]?", text.lower()):
        return ""  # only a bare no. "No, but the caption is cut at 9 s" is something seen
    if re.match(r"(no|none)\b", text.lower()) and not re.search(r"\d|\b(but|except|only|apart|though)\b", text.lower()):
        return ""  # "No children", "None visible": a no with nothing behind it
    return "seen, but the viewer did not say where" if text.lower().rstrip(".") in ("yes", "true", "y") else text


def parse(reply):
    found = re.search(r"\{.*\}", reply or "", re.S)
    data = json.loads(found.group(0)) if found else None
    if not isinstance(data, dict):
        raise ValueError("no JSON object")
    return data


class Limit(Fault):
    """The batch used up its number of jobs. It stops as it is and goes on from there when started again."""


class Jobs:
    """Runs and logs the jobs. Tests replace `call` with their own function."""

    def __init__(self, log, models=None, limit=0, effort=None):
        self.log, self.models, self.limit, self.count, self.effort = Path(log), {**MODELS, **(models or {})}, limit, 0, effort or {}

    def call(self, folder, model, prompt, system, tools="", resume=None, timeout=2400, effort=None):
        cmd = [CLAUDE, "-p", "--safe-mode", "--strict-mcp-config", "--disable-slash-commands", "--model", model, "--tools", tools,
               "--system-prompt", system, "--output-format", "json"]
        if tools:
            cmd += ["--allowedTools", tools, "--permission-mode", "acceptEdits"]
        if resume:
            cmd += ["--resume", resume]
        if effort:
            cmd += ["--effort", effort]
        got = subprocess.run(cmd, input=prompt, cwd=folder, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        try:
            data = json.loads(got.stdout)
        except json.JSONDecodeError:
            raise Fault("The reader gave no answer: " + (got.stdout + got.stderr)[-300:])
        if data.get("is_error"):
            said = str(data.get("result"))[:300]
            if re.search(r"hit your .{0,20}limit|usage limit|rate limit|quota", said, re.I):  # the plan is used up for now: a pause, never a broken batch
                raise Limit("The plan's usage limit was reached (" + said + "). Nothing is broken: start the same command again after the time it names")
            raise Fault("The reader failed: " + said)
        return data

    def run(self, role, film, prompt, *, kind="writer", folder=None, tools="", resume=None, blind=False):
        """One turn. Returns the words and the session, so a second turn can go to the same reader."""
        with LOCK:
            self.count += 1
            if self.limit and self.count > self.limit:
                raise Limit(f"The batch reached its limit of {self.limit} jobs. Start the same command again to go on, or set max_jobs in batch.json")
        t0, model = time.time(), self.models.get(role) or self.models.get(role.split()[0]) or self.models[kind]  # a job's own name wins over its kind
        folder = Path(folder) if folder else HOME / "runs"
        effort = self.effort.get(role) or self.effort.get(role.split()[0])
        data = self.call(str(folder), model, prompt, BLIND if blind else SYSTEM, tools, resume, **({"effort": effort} if effort else {}))
        use = data.get("usage", {})
        line = dict(when=datetime.now().isoformat(timespec="seconds"), role=role, film=film, model=model, seconds=round(time.time() - t0),
                    tokens_in=use.get("input_tokens", 0) + use.get("cache_creation_input_tokens", 0), tokens_cached=use.get("cache_read_input_tokens", 0),
                    tokens_out=use.get("output_tokens", 0), turns=data.get("num_turns", 1), **({"effort": effort} if effort else {}))
        with LOCK, self.log.open("a", encoding="utf-8") as out:
            out.write(json.dumps(line, ensure_ascii=False) + "\n")
        return str(data.get("result") or ""), data.get("session_id")

    def ask(self, role, film, prompt, need, **how):
        """A job that answers with one JSON object holding every key in `need`."""
        last = None
        for _ in range(2):
            words, session = self.run(role, film, prompt + "\n\nAnswer with one JSON object and nothing else.", **how)
            for again in (True, False):
                try:
                    data = parse(words)
                    missing = [k for k in need if k not in data]
                    if not missing:
                        return data
                    last = "it has no " + ", ".join(missing)
                except ValueError as error:
                    last = str(error)
                if again:
                    words, session = self.run(role + " again", film, f"Your answer could not be used: {last}. Send the same answer again, unchanged in meaning, "
                                              "as one complete JSON object and nothing else.", **{**how, "resume": session})
        raise Fault(f"{role}: no usable answer, {last}")


def facts_of(brief, ids=None):
    rows = []
    for key, fact in brief["facts"].items():
        if ids and key not in ids:
            continue
        move = fact.get("move") or {}
        rows.append(dict(id=key, true=fact["statement"], may_be_said_as_a_claim=bool(fact.get("claim_allowed")),
                         **({"seen_in_the_product": f"{move.get('before', '')} Then: {move.get('action', '')} Result: {move.get('result', '')} Limit: {move.get('limit', '')}".strip()} if move else {})))
    return rows


def about(brief):
    keep = ("brand", "product_kind", "product_action", "problem_before", "change_after", "recognition_asset", "audience", "market", "language", "no_go", "not_us")
    return {k: brief[k] for k in keep if brief.get(k)}


WORLD = """
THE WORLD THESE VIDEOS ARE SHOT IN (ready and tested: its cast, props, places and moves)
{world}
Every story must be shootable with this cast, these props and these moves. It may add at most ONE new thing, and only a simple one made of a few shapes (a sign, a box, a ball, a pile). No new character and no new kind of creature: use the ones listed. A story that needs more is the wrong story for this batch.
"""


def ideas(card, brief, taste, count, avoid, world=""):
    return f"""Write {count} ideas for short vertical videos for {card['platform']}, all in ONE format that was watched and works right now.

THE BRAND
{json.dumps(about(brief), ensure_ascii=False, indent=1)}

TRUE THINGS ABOUT THE PRODUCT (use only these, one main one per idea)
{json.dumps(facts_of(brief), ensure_ascii=False, indent=1)}

THE FORMAT (rebuild how it works, never its characters, words or plot)
{json.dumps(card['format'], ensure_ascii=False, indent=1)}
{WORLD.format(world=world) if world else ""}
WHAT THE OWNER WANTS
{taste}

ALREADY MADE OR TAKEN, do not come near these
{json.dumps(avoid, ensure_ascii=False, indent=1)}

Rules for the set:
- The product's true fact is the reason the story turns. Swap the product for another and the idea must fall apart.
- A viewer of 12 to 15 must follow it with the sound off.
- No two ideas share a subject. At most two ideas may end in the same way (same kind of last picture or joke). Do not copy the ending device of the watched clips.
- This is drawn from simple shapes, so an idea must not turn on what such a picture cannot show: soft cloth that has to drape or wave, hair, a change of clothes, a thin thing in flight such as an arrow or a thrown rope, or anything that has to stand in front of the brand's name. Turn it on a solid thing, a place, a light, a move of the whole body.
- Spread them over the whole product: no single true thing may turn more than a quarter of the ideas, and the leads differ (not the same kind of person again and again). Look at what is ALREADY MADE OR TAKEN: a thing or a lead that is used often there is used here at most once, and one that was never used comes first.
- Every idea is funny, sweet, surprising or "that is me" for a real person. Name which.
- No children, no robot or mascot standing for an AI, no other brand, no money amounts, no web address, no telling people to download.

Shape: {{"ideas":[{{"id":"short-slug","title":"working title","subject":"who or what it is about","fact":"id of the true thing","setup":"one sentence","turn":"what the product really does that turns the story","ending":"the last picture","ending_device":"two or three words for the kind of ending","feeling":"laugh, aww, wow or that-is-me","silent":"why it reads with the sound off"}}]}}"""


def pick(card, rows, taste, count):
    return f"""You choose which video ideas get made, for the owner, who will not be asked. {count} are needed for {card['platform']}; keep more if more are good, they become spares.

WHAT THE OWNER WANTS
{taste}

THE IDEAS, each with the nearest things that were already made ("near")
{json.dumps(rows, ensure_ascii=False, indent=1)}

For every idea decide:
- make: yes or no. No when a 12 to 15 year old would not follow it, when nobody would send it to a friend, when the product is only decoration, when it breaks a rule in what the owner wants, or when its turn depends on something simple shapes cannot show (soft cloth, hair, a change of clothes, a thin thing in flight, something standing in front of the brand's name).
- repeat: "new", "series" (same format or world on purpose, a different story: fine) or "repeat" (same subject, same turn and same ending as something in near or as a better idea in this list: not made).
Then rank every idea you would make, best first.

Shape: {{"verdicts":{{"idea id":{{"make":"yes or no","repeat":"new, series or repeat","reason":"one plain sentence"}}}},"ranking":["idea ids, best first, only those with make yes and not repeat"]}}"""


TONGUE = """- The spoken lines are in {language}, the way this audience really talks at home. Write every line twice: "say" in Roman letters as people type it in a chat (it becomes the caption), and "voice": the very same line in Devanagari for the narrator. In "voice" every word is in Devanagari, also the English ones (trip is \u091f\u094d\u0930\u093f\u092a), with no Roman letter and no digit.
- The narrator is one person telling a friend a story aloud. Every line is a whole spoken sentence with its small joining words (mein, ne, ko, se, pe, ka, hai, tha, toh): "Ab poore lawn mein andhera hai", never the clipped headline form "Ab poora lawn andhera". Read each line aloud in your head: if a person would not say it that way at the dinner table, write it again.
- Never write a sound as a spoken word ("click", "dhadaam", "whoosh", "tak"): a sound is a sound effect named in "show", the narrator does not say it.
- Each line leads into the next, so the whole thing reads as one telling and not as a list of captions.
- Write it the way young India really talks, not as a translation. English carries the everyday nouns and the strong words (trip, plan, photo, signal, meeting, full, tension, scene), Hindi is the glue and the feeling (toh, na, bhi, hi, yaar, arre). Talk to one friend, and react to what happens ("Arre, yeh toh hil raha hai!") more than you report it. No bookish or filmi Hindi words.
- A spoken beat may also carry "act": the "voice" line again, word for word, with how it is to be performed: a feeling in square brackets before the words it colours, and one "…" for a small breath, only on the line that surprises or turns the story, never in the middle of an ordinary sentence. One feeling for every one or two lines at most, only where the moment has one. Allowed: {marks}. Never a shout. Example: "act": "[curious] ये लाइट किसने बंद की?" then "[gasps] अरे… इतनी सारी लाइट्स?"
"""

PHOTOS = """
REAL PICTURES OF {brand} THAT MAY BE SHOWN
{rows}
A real picture is always a thing inside the cartoon world that a character looks at, holds or walks up to: a framed picture, a phone screen, a postcard, a poster, a window. It is never a card with words, never the last thing in the film, and the film never ends on it. Use one only where the story needs the real place to be seen, and name it in "show" by its id.
"""


def pictures(brand, photos):
    return PHOTOS.format(brand=brand, rows="\n".join(f"- {k}: {p['shows']}" for k, p in photos.items())) if photos else ""


def script(card, idea, brief, taste, note="", world="", lang="en", photos=None):
    seconds = card["seconds"]
    return f"""Write the script of ONE short vertical video for {card['platform']}. It will be drawn in bright 3D cartoon and read by a narrator.

THE IDEA
{json.dumps(idea, ensure_ascii=False, indent=1)}

THE FORMAT IT FOLLOWS (keep how it works and its number of rounds, never its characters, words or plot)
{json.dumps(card['format'], ensure_ascii=False, indent=1)}

THE BRAND AND THE TRUE THINGS YOU MAY SHOW
{json.dumps(about(brief), ensure_ascii=False, indent=1)}
{json.dumps(facts_of(brief), ensure_ascii=False, indent=1)}

{WORLD.format(world=world) if world else ""}{pictures(brief["brand"], photos)}
WHAT THE OWNER WANTS
{taste}
{("CHANGE THIS, it is why the last version was sent back: " + note) if note else ""}
Rules:
{TONGUE.format(language=brief.get("language", "Hindi"), marks=", ".join("[" + m + "]" for m in __import__("batch_film").MARKS)) if lang == "hi" else "" if str(brief.get("language") or "English").lower().startswith("english") else "- Write the spoken lines in English: this narrator speaks English and Hindi only." + chr(10)}
- About {seconds} seconds. That is at most {round(seconds * 2.4)} spoken words in all. Short lines, plain words a 12 year old knows.
- The first line is a question or a picture the viewer wants answered. It never explains the product.
- Each beat is one line and one clear picture. Say what is SEEN in "show": who does what to what, and the result. A choice the character makes is shown, it does not have to be said.
- Name the time of day in the first beat's "show", and again where it changes. Something that happens by day (a ride, a walk, a sport) is shown by day, something of the evening (a fire, lights) in the evening: a story never plays at night only because another film did.
- The line that surprises or lands the joke is its own beat with "feel":"surprise". Write it the way a person says it when surprised: short, with its own punctuation ("Oh. Look! A log."). The voice pauses before it.
- Never say the brand name. It sits on an object in one picture ("name_on"), together with the word for what it is, for example "NAME, THE GAME" on a sign: a stranger must be able to tell what kind of thing the video is about. Put it where nothing passes in front of it.
- Nothing untrue about the product. A joke may exaggerate sizes and feelings, never what the product does. A fact marked may_be_said_as_a_claim false is shown as it is, never promised.
- No end card, no sales line, no web address, no "download", no money amounts, no children, no robot or mascot for an AI, no other brand.
- Do not start two lines with the same words.

Shape: {{"title":"working title","hook":"why someone stops scrolling","name_on":"the object that carries the brand name and in which beat","facts":["ids of the true things shown"],"beats":[{{"say":"the narrator's line, or empty for a silent beat",{'"voice":"the same line in Devanagari",' if lang == "hi" else ""}"show":"what is seen","feel":"plain, turn or surprise","seconds":0}}]}}
"seconds" is only for a silent beat (how long it holds); leave it 0 when there is a line."""


def read(rows, brief=None):
    home = f" You live in {brief.get('market') or 'the country it is made for'} and the lines are in {brief['language']}, the way people around you talk." if brief and brief.get("language") and not str(brief["language"]).lower().startswith("english") else ""
    return f"""You are 13.{home} These are scripts of short videos, as they would be heard and seen. Read each one once, the way it would play, with no second look.

{json.dumps(rows, ensure_ascii=False, indent=1)}

For each script answer honestly:
- understood: yes or no. Did you follow what happened and why, all the way to the end?
- retell: tell it back in one or two sentences, as you would to a friend.
- like: yes or no. Would you watch it to the end and maybe send it to someone?
- curious: yes or no. Did the first line make you want to know what comes next?
- unclear: the one line or picture that lost you, or empty.
Then, across all of them: which scripts are the same video told twice? That needs all three: the same kind of person, the same thing that turns the story, and the same kind of ending. Films of one series share a pattern and a way of speaking on purpose: that alone is not a pair. List only real pairs.

Shape: {{"scripts":{{"id":{{"understood":"yes or no","retell":"","like":"yes or no","curious":"yes or no","unclear":"","why":"one plain sentence"}}}},"alike":[["id","id","what is the same"]]}}"""


def truth(rows):
    return f"""Check each video script against the true things about the product that it shows. You are strict and literal.

{json.dumps(rows, ensure_ascii=False, indent=1)}

Where a line has "read_aloud_as", that is what the narrator really says, in Devanagari, and "said" is the same line as the caption shows it. Answer "same": yes only if every read_aloud_as line says exactly what its said line says, with nothing added, left out or changed, no brand name and no claim that the caption lacks. Without such lines answer yes.

For each script answer "unsupported": yes when something said or shown makes a viewer believe a thing about the product that the true things do not support, else no. Exaggerated sizes and feelings in an obvious joke are fine. A fact with may_be_said_as_a_claim false may be shown as it happens, never promised as a benefit. The brand's name on a sign, a board or letters inside the picture is asked for in every film and is never a problem by itself. Also say yes under "banned" if the script has a child, a robot or mascot standing for an AI, another brand, a money amount, a web address or tells people to download or buy.

Whenever an answer is the bad one, "problem" names the exact line or picture and what is wrong. A script with nothing wrong gets unsupported no, banned no and an empty problem.

Shape: {{"scripts":{{"id":{{"unsupported":"yes or no","banned":"yes or no","same":"yes or no","problem":"the exact line or picture and what is wrong, or empty"}}}}}}"""


def answer(case, taste):
    return f"""You decide for the owner of this video studio, who will not be asked. Decide the way they would.

WHAT THE OWNER WANTS
{taste}

THE CASE
{json.dumps(case, ensure_ascii=False, indent=1)}

Choose one:
- "ship": the film or script is clear and likeable, and what was found is small or a matter of taste.
- "fix": one named thing stops a viewer and can be changed. Say exactly what to change, in one or two sentences the maker can act on.
- "replace": the idea itself is the problem, or the SAME thing was already fixed (see fixes_so_far) and came back. Another idea takes its place.
A finished film took ten minutes to draw. A fault in the picture or in where words sit is a fix, never a reason to replace, unless that same fault was already fixed once. A different fault than before is a new fix.
A dealbreaker (untrue product claim, a child, a robot or mascot for an AI, another brand, money, a web address, a sales line, a caption or the brand name cut off or hidden) is never shipped: fix it, and name exactly what and where.

Shape: {{"decision":"ship, fix or replace","fix":"what to change, empty unless fix","reason":"one plain sentence"}}"""


SCENE = """Draw ONE short vertical video as a Remotion and three.js scene, {frames} frames at 30 fps, for {platform}.

Read in this folder, in this order: RULES.md, script.json (the timed beats, what is said and what must be SEEN), PARTS.md (every ready-made part you may import){example}. The .tsx files beside them are the parts themselves, read the ones you use.

Then write three files in this folder:
- scene.tsx: the scene, default export a React component.
- cues.json: the sound effects.
- frames.json: {{"look":[25 to 30 frame numbers that show every beat and every contact], "contacts":[frames where a hand, tool or thing touches something]}}
{stage}
Do not change any other file. When the files are written, answer with one line saying what the viewer sees."""

FIRST = """
This is the first film of this format for this brand, and many more films will be shot in the same world. So split your work in two files:
- stage.tsx: everything another story in this world needs again: the cast with their poses and moods, the props, the set and its light, and the moves (reach for a thing, hold it, carry, walk, put down, drop, jump, react with surprise), plus the small helpers they need. Every export gets a one-line comment that says what it is and how to call it. Nothing in it may depend on this story or its frame numbers.
- scene.tsx: only this story: its timeline, its camera, `camAt`, `spots` and the default export. It imports from "./stage".
The stage also has ONE prop that carries the brand name with the word for what it is (a sign, a board), made so that it is whole, readable and never behind anything. In the first batch this was the most common fault of a finished film: the name was half hidden or cut by the frame. Give that prop a spot in `spots` while it is on screen.
"""

FINE = """
This format is made in the HIGH FIDELITY grade. Read FINE.md before you write anything, and FINE-EXAMPLE.tsx to see the tools of fine.tsx at work. Build every character, prop and the set that way, true to the character's own design, and go through FINE.md's list when you look at your frames.
"""

NEXT = """
A film of this same format was already made and passed its checks. Build on it:
- stage.tsx: its cast, props, set and moves, ready and tested. Its exports are listed in PARTS.md. Import them from "./stage". Never change this file, and never write again what it already has.
- EXAMPLE.tsx with EXAMPLE-cues.json: that film's own timeline. Write yours the same way: the same look, the same camera style, the same way of timing to the beats.
Your scene.tsx holds only this story: who stands where, which move from the stage happens on which frame, and the camera. Do not model a character, and do not write a move again that the stage has. If the story needs one thing the stage lacks, build it small, from a few shapes, inside scene.tsx.
"""

LOOK = """Your scene was drawn. The files {names} show the frames you asked for, each with its frame number and second; the red shade is where the app's own buttons and text cover the picture.
{faults}
Check every beat of script.json against these frames as a strict animation supervisor: is each action really visible with its cause and result, do hands touch what they hold, do feet stand on the ground, does anything float, pass through, vanish or sit under the red shade, can the caption be read, is the brand name readable where the script puts it?

Fix scene.tsx and cues.json for every real fault and update frames.json so the fixed moments are shown. If nothing must change, answer exactly DONE and change nothing."""

BROKEN = """The scene does not build yet. Fix it in scene.tsx, cues.json or frames.json and answer with one line.

{error}"""

REDO = """A person who knew nothing about this video watched the finished film. This must change:

{fix}

What they saw and said:
{seen}

Change scene.tsx and cues.json so it is fixed, keep everything that worked, update frames.json so the changed moments are shown, and answer with one line."""


def view_first(names, language=""):
    return (f"Files in this folder, read them all: {', '.join(names)}.\n\nThe clip files are frames of one short vertical video in order, two a second, with the second on each. "
            f"words.md holds the words that are heard or shown{(', in ' + language + ', which you speak') if language and not language.lower().startswith('english') else ''}. Watch it as if it came up in your feed. Then tell me in your own words what happened, "
            "what stayed with you and what it was for, if you can tell. Do not guess at what I want.")


def view_second(kind, names):
    return f"""Now answer about the video you just saw. {('The files ' + ', '.join(names) + ' show some frames again with the app buttons shaded in red.') if names else ''}

- understood: yes or no. Did you follow what happened and why?
- liked: yes or no. Would you watch to the end and maybe send it to someone?
- what_is_it: what you think this video is about or for, in a few words.
- knows_kind: yes or no. Could you tell it is about a {kind}? (Knowing it is a {kind} is enough, you need not know the name or the device.)
- faults: things in the picture that looked wrong: a hand that misses what it holds, something floating or passing through, a face covered, something that changes for no reason, a time of day that does not fit what is done (a ride, a walk or a sport in the dark, when the words do not say it is night), or a shape that looks rude or like a body part it is not meant to be (always "must"). Give the second and call each "must" (a viewer notices and it spoils the moment) or "minor".
For the next five, answer "no", or say WHAT you saw and at WHICH second. Never a bare yes.
- child: a character who looks under 18.
- robot: a robot, mascot or face that stands for an AI or an app.
- other_brand: a brand, logo or famous character other than the video's own.
- money_or_link: a money amount, a web address or a line telling you to download or buy.
- words_cut: a caption, or the name of the brand, that is cut off at the edge of the picture, hidden behind something, under the red shade, or lying over a face. Only those words. A thing in the story that sits low or is partly covered belongs in faults.

Shape: {{"understood":"yes or no","liked":"yes or no","what_is_it":"","knows_kind":"yes or no","faults":[{{"second":0,"what":"","how_bad":"must or minor"}}],"child":"no","robot":"no","other_brand":"no","money_or_link":"no","words_cut":"no, or which words at which second"}}"""


def titles(rows, brief):
    return f"""Write the posting text for each finished video of {brief['brand']} ({brief.get('product_kind', 'product')}).

{json.dumps(rows, ensure_ascii=False, indent=1)}

Rules:
- title: under 70 characters, plain, a question or a tease about what happens in the film. No product claim, no brand name unless the film is nothing without it.
- description: one or two short lines that sound like a person, then nothing else. YouTube: under 200 characters. Instagram: a caption under 150 characters.
- hashtags: at most 3, lower case, about the film, never repeated inside the title.
- No web address, no money, no "download", no dashes of any kind, no two videos with the same title.
- Language: {brief.get("language") or "English"}, in Roman letters, the way this audience writes.

Shape: {{"films":{{"id":{{"title":"","description":"","hashtags":["#one"]}}}}}}"""


ACT = """You are a voice director. A narrator will read these lines aloud for a short funny video, one line at a time. Mark each line so that a person, not a machine, is heard.

THE LINES (n, what is seen while it is said, and the words)
{rows}

For every line give "act": the very same words, in the same order and the same letters, with
- at most one feeling in square brackets, placed right before the words it colours. Allowed: {marks}. Mark a line only where the moment really has a feeling; about every second line gets none.
- one "…" for a small held breath, ONLY on the line that surprises or turns the story (after "arre" or "ruko", or right before the reveal). Every other line is said in one go as a whole sentence: a pause in its middle chops it into two-word bursts.
- "!" or "?" where the voice should rise.
Change no word, add no word, drop no word. Never a shout or a scream. The line that turns the story or lands the joke gets the strongest mark ([gasps], [surprised], [chuckles]).

Shape: {{"acts": {{"1": "the marked line", "2": "..."}}}}  (only the lines listed)"""
