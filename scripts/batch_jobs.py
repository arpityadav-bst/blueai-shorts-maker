"""Every AI job of a batch. One clean Claude process per job, answers in plain yes or no fields, each job logged with its time and tokens.

Nothing here asks the user anything. A reply in the wrong form is asked for again once, in the same session, then the job runs once more fresh."""
import hashlib, json, re, shutil, subprocess, threading, time
from contextlib import nullcontext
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


def written(brief):
    """The language of titles and captions. A film nobody speaks in still has a title: the market's own way of writing, else English."""
    said = str(brief.get("language") or "").strip()
    return said if said and not said.lower().startswith("no words") else "English"


def yes(value):
    """A yes, also when it comes with a few more words or as a JSON true."""
    text = str(value).strip().lower()
    if value is True or text == "true":
        return True
    if text.startswith("yes"):
        return not re.search(r"\bbut\b|^yes\W+(and|or) no\b", text)  # "yes, no loose ends" is a yes
    return not re.search(r"\b(no|but)\b", text) and (text.startswith("y") or bool(re.search(r"\byes\b", text)))


def no(value):
    """A plain no at the start, or no idea at all. "Yes, but ..." is a remark and never a no."""
    text = str(value).strip().lower()
    return value in (None, False) or not text or bool(re.match(r"(no|not|nope|false|cannot|can.t|unclear)\b", text))


def exactly(value, word):
    """Only the bare word, for checks where "yes, but" must not pass."""
    text = re.sub(r"[^a-z]", "", str(value).lower())
    return text in (word, {"yes": "true", "no": "false"}[word])


def seen(value):
    """What a viewer saw of a thing that is never allowed: empty when they saw none. A loose word cannot trip it, an answer without detail says so."""
    text = "" if value in (None, False) else str(value).strip()
    if re.fullmatch(r"(|no|none|nothing|nope|nil|false|n/?a|-+|not seen|not that i saw|not applicable|no,? (none|nothing)( seen)?|none seen)[.!]?", text.lower()):
        return ""  # only a bare no. "No, but the caption is cut at 9 s" is something seen
    if re.match(r"(no|none|nobody|nothing|no one)\b", text.lower()) and not re.search(r"\d|\b(but|except|only|apart|though|although|however|could|might|maybe|perhaps|possibly|may be|almost|teen\w*|very young|quite young)\b", text.lower()):
        return ""  # "No children", "None visible": a no with nothing behind it
    return "seen, but the viewer did not say where" if text.lower().rstrip(".") in ("yes", "true", "y") else text


def parse(reply):
    found = re.search(r"\{.*\}", reply or "", re.S)
    data = json.loads(found.group(0)) if found else None
    if not isinstance(data, dict):
        raise ValueError("no JSON object")
    return data


class Stop(Fault):
    """Something no other idea can cure (a look that cannot be made): the batch stops at once and says so, nothing more is written or bought."""


class Limit(Fault):
    """The batch pauses as it is and goes on from there when started again. `kind` says why: "hours" (the plan's 5 hour limit), "plan" (any other limit of the plan),
    "sign" (not signed in), "jobs" (the guard), "away" (no answer from the service), "money" (the agreed amount), "unread" (nobody could check a script or a film)."""
    def __init__(self, words, kind="plan"):
        super().__init__(words); self.kind = kind


class Waits(Fault):
    """A film that waits for files somebody makes elsewhere (batch_handed.py). Nothing is broken: the others go on, and the same command picks it up."""
    def __init__(self, words, rows=()):
        super().__init__(words); self.rows = list(rows)


class Killed(Fault):
    """A job that ended without a word."""


class Busy(Fault):
    """The service did not answer: overloaded, or no network. No fault of the skill or of a film, so it is waited for."""


READERS = threading.BoundedSemaphore(14)  # readers at the same time over all films: three strangers for each of many films would run into the service's own limit
PAUSE = 10  # seconds before a killed job is asked again
WAITS = (15, 60, 240)  # seconds between the tries while the service does not answer
AWAY = r"overloaded|internal server|service unavailable|bad gateway|\b(api error|error|status):?\s*(code\s*)?5\d\d\b|\b529\b|connection (error|refused|reset|closed)|network|econn|enotfound|etimedout|socket|fetch failed|timed out|idle timeout|unable to connect"
SIGN = r"/login|not logged in|invalid api key|authentication|unauthorized|oauth"


def trouble(said):
    """What an error answer means: a pause for the whole batch, a wait, or a real fault of this job."""
    if re.search(r"rate.?limit|too many requests|\b429\b", said, re.I) and not re.search(r"hit your|hour (rate )?limit|usage limit|weekly|quota|credit|out of .{0,20}usage|\bresets\s+(at\s+)?\d{1,2}(:\d\d)?\s*[ap]\.?m", said, re.I):
        return Busy("The reader failed: " + said)  # the service asks for a slower pace: waited out like an overload. Read as the plan's limit it paused the batch for good (26 Dec 2026)
    if re.search(r"hit your .{0,20}limit|\d.?hour limit|limit reached|usage limit|rate limit|quota|credit balance|out of .{0,20}(usage|credits)", said, re.I):  # the plan is used up for now: a pause, never a broken batch
        return Limit("The plan's usage limit was reached (" + said + "). Nothing is broken: start the same command again after the time it names", "hours" if re.search(r"5.?hour (rate )?limit.*resets\s+(at\s+)?\d", said, re.I | re.S) and not re.search(r"week", said, re.I) else "plan")
    if re.search(SIGN, said, re.I):
        return Limit("Claude Code is not signed in (" + said + "). Nothing is lost: open a terminal, type claude, sign in, and start the same command again", "sign")
    return (Busy if re.search(AWAY, said, re.I) else Fault)("The reader failed: " + said)


class Jobs:
    """Runs and logs the jobs. Tests replace `call` with their own function."""

    def __init__(self, log, models=None, limit=0, effort=None):
        self.log, self.models, self.limit, self.count, self.effort = Path(log), {**MODELS, **(models or {})}, limit, 0, effort or {}
        self.told = None  # (role, film) -> words every reader who is shown that film gets first (the batch sets it: a film drawn in a look is meant to look so)

    def call(self, folder, model, prompt, system, tools="", resume=None, timeout=2400, effort=None, page=None):
        cmd = [CLAUDE, "-p", "--safe-mode", "--strict-mcp-config", "--disable-slash-commands", "--model", model, "--tools", tools,
               *(["--system-prompt-file", str(page)] if page else ["--system-prompt", system]), "--output-format", "json"]
        if tools:
            cmd += ["--allowedTools", tools, "--permission-mode", "acceptEdits"]
        if resume:
            cmd += ["--resume", resume]
        if effort:
            cmd += ["--effort", effort]
        try:
            got = subprocess.run(cmd, input=prompt, cwd=folder, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        except subprocess.TimeoutExpired:  # one job that hangs is that job's fault, never the end of everybody's reading
            raise Fault(f"The reader failed: no answer in {timeout // 60} minutes")
        try:
            data = json.loads(got.stdout)
        except json.JSONDecodeError:
            said = (got.stdout + got.stderr).strip()
            raise (trouble(said[-300:]) if said else Killed("The reader gave no answer: "))
        if data.get("is_error"):
            raise trouble(str(data.get("result"))[:300])
        return data

    def run(self, role, film, prompt, *, kind="writer", folder=None, tools="", resume=None, blind=False, fixed=None):
        """One turn. Returns the words and the session, so a second turn can go to the same reader.
        `fixed` {name: text}: long passages that are the same for many jobs. They stand in the system prompt, where the service keeps them between two jobs, and the message only points there."""
        with LOCK:
            self.count += 1; mine = self.count
            if self.limit and self.count > self.limit:
                raise Limit(f"The batch reached its limit of {self.limit} jobs. Start the same command again to go on, or set max_jobs in batch.json", "jobs")
        t0, model = time.time(), self.models.get(role) or self.models.get(role.split()[0]) or self.models[kind]  # a job's own name wins over its kind
        folder = Path(folder) if folder else HOME / "runs"; page = None
        if kind == "reader" and tools and resume is None and self.told: prompt = self.told(role, film) + prompt  # a reader with pictures before them, at their first turn
        if fixed:
            for name, text in fixed.items():
                prompt = prompt.replace(text, f"(This part stands in your standing instructions, under \"{name}\". It holds word for word.)", 1)
            page = self.page(BLIND if blind else SYSTEM, fixed)
        effort = self.effort.get(role) or self.effort.get(role.split()[0])
        def ask():
            with READERS if kind == "reader" else nullcontext():
                return self.call(str(folder), model, prompt, BLIND if blind else SYSTEM, tools, resume, **({"effort": effort} if effort else {}), **({"page": page} if page else {}))
        def patient():
            for wait in (*WAITS, None):
                try:
                    return ask()
                except Busy as error:
                    if wait is None:
                        raise Limit(f"The service did not answer for {sum(WAITS) // 60} minutes ({str(error)[-160:]}). Nothing is broken and nothing is lost: start the same command again", "away")
                    time.sleep(wait)
        with LOCK, self.log.with_name("starts.jsonl").open("a", encoding="utf-8") as out:  # a job that is cut in the middle leaves this trace and none in jobs.jsonl
            out.write(json.dumps(dict(when=datetime.now().isoformat(timespec="seconds"), role=role, film=film, model=model), ensure_ascii=False) + "\n")
        try:
            data = patient()
        except Killed:  # not one word, not even an error: the job was ended from outside (the app restarted, the computer woke up). It is asked once more, a film is not lost for it
            time.sleep(PAUSE); data = patient()
        use = data.get("usage", {})
        if getattr(self, "keep", None):  # switch "keep_turns": what the job was given and what it answered, so a lighter way of asking can be tried on the same turn
            self.keep.mkdir(parents=True, exist_ok=True); name = re.sub("[^A-Za-z0-9#,-]+", "-", f"{datetime.now():%H%M%S}-{mine:05d}-{role}-{film}")[:120]
            (self.keep / (name + ".json")).write_text(json.dumps(dict(role=role, film=film, model=model, kind=kind, tools=tools, blind=blind, resumed=bool(resume), fixed=sorted(fixed or {}), prompt=prompt, answer=str(data.get("result") or "")), ensure_ascii=False, indent=1), encoding="utf-8")
        line = dict(when=datetime.now().isoformat(timespec="seconds"), role=role, film=film, model=model, seconds=round(time.time() - t0),
                    tokens_in=use.get("input_tokens", 0) + use.get("cache_creation_input_tokens", 0), tokens_cached=use.get("cache_read_input_tokens", 0),
                    tokens_out=use.get("output_tokens", 0), turns=data.get("num_turns", 1), **({"effort": effort} if effort else {}))
        with LOCK, self.log.open("a", encoding="utf-8") as out:
            out.write(json.dumps(line, ensure_ascii=False) + "\n")
        return str(data.get("result") or ""), data.get("session_id")

    def page(self, system, fixed):
        """The system prompt with the passages that hold for many jobs, as a file: a command line has no room for them."""
        text = system + "".join(f"\n\n===== {name} =====\n{x}" for name, x in fixed.items())
        path = self.log.parent / "fixed" / (hashlib.sha256(text.encode("utf-8")).hexdigest()[:16] + ".txt")
        with LOCK:
            if not path.is_file(): path.parent.mkdir(parents=True, exist_ok=True); path.write_text(text, encoding="utf-8", newline="")
        return path.resolve()

    def every(self, role, rows, prompt, **how):
        """One answer for each row of a list. What was left out is asked again, for those rows alone: a missing answer is no verdict on a script."""
        got, left = {}, rows
        for _ in range(3):
            said = self.ask(role, ",".join(r["id"] for r in left), prompt(left), ["scripts"], **how)["scripts"]
            got.update({k: v for k, v in (said.items() if isinstance(said, dict) else ()) if isinstance(v, dict) and v})
            left = [r for r in rows if r["id"] not in got]
            if not left:
                break
        return got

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


def world_of(world):
    """What the writers are told a story can be shot with. A film made from pictures is not held to a stage's cast and props."""
    if not world:
        return ""
    if world.startswith("THE WORLD THESE VIDEOS WILL BE SHOT IN"):  # not built yet: the list every story of the format is written for (batch_cast.py)
        return "\n" + world + "\n"
    return ("\nHOW THESE VIDEOS ARE MADE\n" + world + "\n") if world.startswith("This film is made from short moving clips") else WORLD.format(world=world)


def about(brief):
    keep = ("brand", "product_kind", "product_action", "problem_before", "change_after", "recognition_asset", "audience", "market", "language", "no_go", "not_us")
    return {k: brief[k] for k in keep if brief.get(k)}


WORLD = """
THE WORLD THESE VIDEOS ARE SHOT IN (ready and tested: its cast, props, places and moves)
{world}
Every story must be shootable with this cast, these props and these moves. It may add at most ONE new thing, and only a simple one made of a few shapes (a sign, a box, a ball, a pile). No new character and no new kind of creature: use the ones listed. A story that needs more is usually better told another way.
"""


CANNOT = "This is drawn from simple shapes, so an idea must not turn on what such a picture cannot show: soft cloth that has to drape or wave, hair, a change of clothes, a thin thing in flight such as an arrow or a thrown rope, or anything that has to stand in front of the brand's name. Turn it on a solid thing, a place, a light, a move of the whole body."

TONGUE = """- The spoken lines are in {language}, the way this audience really talks at home. Write every line twice: "say" in Roman letters as people type it in a chat (it becomes the caption), and "voice": the very same line in Devanagari for the narrator. In "voice" every word is in Devanagari, also the English ones (phone is \u092b\u093c\u094b\u0928), with no Roman letter and no digit.
- The narrator is one person telling a friend a story aloud. Every line is a whole spoken sentence with its small joining words (mein, ne, ko, se, pe, ka, hai, tha, toh): "Ab poore ghar mein andhera hai", never the clipped headline form "Ab poora ghar andhera". Read each line aloud in your head: if a person would not say it that way at the dinner table, write it again.
- Never write a sound as a spoken word ("click", "dhadaam", "whoosh", "tak"): a sound is a sound effect named in "show", the narrator does not say it.
- Each line leads into the next, so the whole thing reads as one telling and not as a list of captions.
- Write it the way young India really talks, not as a translation. English carries the everyday nouns and the strong words (phone, plan, photo, signal, meeting, full, tension, scene), Hindi is the glue and the feeling (toh, na, bhi, hi, yaar, arre). Talk to one friend, and react to what happens ("Arre, yeh toh hil raha hai!") more than you report it. No bookish or filmi Hindi words.
- A spoken beat may also carry "act": the "voice" line again, word for word, with how it is to be performed: a feeling in square brackets before the words it colours, and one "…" for a small breath, only on the line that surprises or turns the story, never in the middle of an ordinary sentence. One feeling for every one or two lines at most, only where the moment has one. Allowed: {marks}. Never a shout. Example: "act": "[curious] ये लाइट किसने बंद की?" then "[gasps] अरे… इतनी सारी लाइट्स?"
"""

SPOKEN = """- This film has a narrator, and the narrator says every line of it, the very first one too. "written" is only for a name or a label of up to three words on a silent picture, never for a line of the story.
"""

PHOTOS = """
REAL PICTURES OF {brand} THAT MAY BE SHOWN
{rows}
A real picture is always a thing inside the cartoon world that a character looks at, holds or walks up to: a framed picture, a phone screen, a postcard, a poster, a window. It is never a card with words. The best place for one is the very end: the drawn world lands on the real one, so the viewer sees that it exists. Use one only where the story needs the real place or thing to be seen, and name it in "show" by its id.
"""


POINT = """- The ONE thing this film cannot be understood without (who somebody really is, what the trick is, what has changed) never passes in a quick word. It is its own beat: the picture holds still on it, large and alone, the voice says it in plain words after a pause, and when the point is a single word, that word is also written over the picture. Decide which beat that is, and give it the most room in the film.
"""
SPREAD = " Where two fit your story equally well, take the one fewer films of this order end on already: ten films that all end on the same picture look like one film."
CLIPS = """
REAL CLIPS OF {brand} THE FILM MAY LAND ON
{rows}
After your last beat, code can fade over to ONE of these for about three seconds, with the name small below it: the viewer sees that the place or thing is real. No beat of yours shows a real picture at the end as well. Give its id as "lands_on". Usually a film ends on one: people like to see that the place or thing they just saw is real. It does not have to match your last picture: a sunny story may jump to the real place at night, a drawn thing to the real one in somebody's hand, a drawn screen to the real screen doing what the story turned on, a drawn wish to its real result. Take the one that is the nicest, funniest or most surprising next picture.""" + SPREAD + """ Only a story that is clearly stronger without one leaves it empty. Never describe the clip in a beat.
"""


def taken(clips, films, film):
    """The same clips, each with how many other films of this order end on it already (26 Dec 2026: five of ten films ended on the same lawn, with seven clips to hand)."""
    n = {}
    for f in films:
        if f is not film and f.get("lands_on"): n[f["lands_on"]] = n.get(f["lands_on"], 0) + 1
    return {k: dict(c, shows=str(c["shows"]) + (f" ({n[k]} other film{'s' if n[k] > 1 else ''} of this order end{'' if n[k] > 1 else 's'} on it already)" if n.get(k) else "")) for k, c in clips.items()}


def landings(brand, clips):
    return CLIPS.format(brand=brand, rows="\n".join(f"- {k}: {c['shows']}" for k, c in clips.items())) if clips else ""


def pictures(brand, photos):
    return PHOTOS.format(brand=brand, rows="\n".join(f"- {k}: {p['shows']}" for k, p in photos.items())) if photos else ""


LENGTH = ("The clips that work ran about {seconds} seconds, and that is about what this one should run. Every second more is drawn, spoken and checked, and a slow middle is where "
          "viewers leave: no beat the story can do without. Longer only when the story truly cannot be told in that time. Advice, never a rule.")


def script(card, idea, brief, taste, note="", world="", lang="en", photos=None, look="bright 3D cartoon", clips=None, often="", up=None, near=False, brisk=False):
    from batch_talk import TELL
    swift = brisk is True and str(idea.get("words", "")).strip().lower() not in ("none", "few")  # brisk: "own" when a person said how fast it is told: neither the target nor the advice to go slower
    seconds = card["seconds"]; words = str(idea.get("words", "")).strip().lower()
    heard = {"none": "Nobody speaks in it: pictures, sounds and music tell it", "few": "It has only a handful of short spoken lines", "told": "A narrator tells it"}.get(words, "A narrator reads its lines")
    import batch_story
    parts = ["want", *batch_story.KINDS[batch_story.kind(idea)][1], "ending"]
    return f"""Write the script of ONE short vertical video for {card['platform']}. Its look: {look}. {heard}.

THE IDEA
{json.dumps(idea, ensure_ascii=False, indent=1)}

THE FORMAT IT FOLLOWS (keep how it works and its number of rounds, never its characters, words or plot)
{json.dumps(card['format'], ensure_ascii=False, indent=1)}

THE BRAND AND THE TRUE THINGS YOU MAY SHOW
{json.dumps(about(brief), ensure_ascii=False, indent=1)}
{json.dumps(facts_of(brief), ensure_ascii=False, indent=1)}

{world_of(world)}{pictures(brief["brand"], photos)}{landings(brief["brand"], clips)}{up.script(idea) if up else ""}
WHAT THE OWNER WANTS
{taste}
{("CHANGE THIS, it is why the last version was sent back. Strangers saw it and this is what did not reach them. Take out the cause, all of it in this one go: a point that starts with Said again was made by two readers or came back after a mending, so one more explaining line will not do, that part goes or is told with another picture. What no point touches stays as it is. Every point gets an answer in answered: what you changed, or the good reason why you did not:" + chr(10) + note) if note else ""}{often}
The only hard lines:
- Nothing untrue about the product. A joke may exaggerate sizes and feelings, never what the product does. A fact marked may_be_said_as_a_claim false is shown as it is, never promised.
- No end card, no sales line, no web address, no "download", no price, offer or earning of the brand and no money amount (only when the product itself is about money may a made-up everyday sum stand in the story), no human children, no robot or mascot for an AI, no other brand.
- The story can be followed by a 12 year old who sees it ONCE and it closes: the end answers the beginning, or leaves a question the viewer can answer at once.

How the words are written and said:
{TONGUE.format(language=brief.get("language", "Hindi"), marks=", ".join("[" + m + "]" for m in __import__("batch_film").MARKS)) if lang == "hi" else "" if str(brief.get("language") or "English").lower().startswith("english") else "- Write the spoken lines in English: this narrator speaks English and Hindi only." + chr(10)}
- The brand name is best seen, not spoken: it sits whole and readable on an object in one picture ("name_on"), with the word for what it is, for example "NAME, THE GAME" on a sign.
- When the idea's "words" says none, every "say" is empty. "written" may still hold a few words that stand over a silent picture.
{SPOKEN if words != "none" else ""}
Craft that usually works. It is yours to break whenever the film gets better for it: a surprising script beats an obedient one.
- {LENGTH.format(seconds=seconds) if near else f"The clips that work ran about {seconds} seconds. That is only what others did: this story takes the time it needs, shorter or longer."}
- Begin in the middle of it: who wants what{", and what stops them," if idea.get("danger") else ""} is clear in the first seconds. No introduction, no explaining the product.
- The viewer never reads this script. Nothing you call a thing in "show" reaches them: only what it looks like, what is written in the picture and what is said. So go through your main figures and things one by one: would somebody know who or what it is at its first appearance? If not, show it in a way everybody knows, write its name on it or over the picture ("written"), or let the voice name it. The same for WHY something happens: the cause is seen or said right before its result.
- A question to the viewer is one short plain sentence with the choices named the way people talk, and the choices are seen while it is asked. No riddle in the first seconds.
- What HAPPENS is seen: {", ".join(parts)}, each in its own picture where the story has it. {"The voice adds what a picture cannot: a thought, a dry joke, a wait before the surprise." if words == "told" else "Read only your show texts, one after the other: the whole story should be there."}
- Vary the pace. A fight may fly, a feeling may stand still. What matters is only that a thing is understood before it is gone.
- Spoken lines are short, in words a 12 year old knows{"" if swift else ", and few"}. A line that only repeats the picture is a wasted line.
{"" if brisk == "own" and words not in ("none", "few") else TELL if swift else "- People watch it once and slower than you think: after each step of the story the picture stays long enough to be taken in before the next one begins. When in doubt a little slower, never by filling it with nothing." + chr(10)}- Clear is not the same as long. A thing that was not understood is mostly shown sooner, bigger or plainer, or something beside it goes: one more explaining beat is the last way, not the first. Two beats that tell the same thing are one beat.
- A memory or another time looks different at once (its light, its place, a line that says when), and what it changes in the hero is seen the moment it ends.
- Let the last picture stand for a moment, without words over it.
- Each beat is one clear picture. Say what is SEEN in "show": who does what to what, and the result.
- Name the time of day in the first beat's "show", and again where it changes.
- The line that surprises or lands the joke is its own beat with "feel":"surprise", said the way a person says it when surprised. The voice pauses before it.
{POINT}- The place or product does its job from the idea ("brand_job") and is seen clearly while it does.

Shape: {{"title":"working title","hook":"why someone stops scrolling","name_on":"the object that carries the brand name and in which beat","facts":["ids of the true things shown"],{up.TOUCHED if up else ""}{'"lands_on":"id of a real clip, or empty","lands_why":"in a few words, why this one or none",' if clips else ""}"beats":[{{"say":"the narrator's line, or empty for a silent beat",{'"voice":"the same line in Devanagari",' if lang == "hi" else ""}"show":"what is seen","written":"words over a silent picture, or empty","feel":"plain, turn or surprise","seconds":0}}]{', "answered":[{"remark":"in a few words","answer":"what you changed, or why not"}]' if note else ""}}}
"seconds" is only for a silent beat: how long it holds, as short or as long as the moment needs; leave it 0 when there is a line."""


def truth(rows, careful="", up=None):
    return f"""Check each video script against the true things about the product that it shows. You are strict and literal.{careful and " " + careful}

{json.dumps(rows, ensure_ascii=False, indent=1)}

Where a line has "read_aloud_as", that is what the narrator really says, in Devanagari, and "said" is the same line as the caption shows it. Answer "same": yes only if every read_aloud_as line says exactly what its said line says, with nothing added, left out or changed, no brand name and no claim that the caption lacks. Without such lines answer yes.

For each script answer "unsupported": yes when something said or shown makes a viewer believe a thing about the product that the true things do not support, else no. Exaggerated sizes and feelings in an obvious joke are fine. A fact with may_be_said_as_a_claim false may be shown as it happens, never promised as a benefit. The brand's name on a sign, a board or letters inside the picture is asked for in every film and is never a problem by itself. Also say yes under "banned" if the script has a child, a robot or mascot standing for an AI, another brand, a money amount (an everyday sum in the story is fine when the product itself is about money, a price, an offer or an earning never is), a web address or tells people to download or buy.{up.refused() if up else ""}

Whenever an answer is the bad one, "problem" names the exact line or picture and what is wrong. A script with nothing wrong gets unsupported no, banned no and an empty problem.

Shape: {{"scripts":{{"id":{{"unsupported":"yes or no","banned":"yes or no","same":"yes or no","problem":"the exact line or picture and what is wrong, or empty"}}}}}}"""


SCENE = """Draw ONE short vertical video as a Remotion and three.js scene for {platform}, at 30 frames a second. The script is timed at {frames} frames. That is a proposal: when the film needs more or less, write "frames" (the new whole number) into frames.json and move the silent parts as you like. Only spoken words keep their place.

Read in this folder, in this order: RULES.md, script.json (the timed beats, what is said and what must be SEEN), PARTS.md (every ready-made part you may import){example}. The .tsx files beside them are the parts themselves, read the ones you use.

Then write three files in this folder:
- scene.tsx: the scene, default export a React component.
- cues.json: the sound effects.
- frames.json: {{"look":[25 to 30 frame numbers that show every beat and every contact], "contacts":[frames where a hand, tool or thing touches something]}}, and "frames" when the length changed
{stage}
You are the director. RULES.md holds a few things that must be so and a lot of craft that usually works. Leave the craft behind wherever your own idea is better, and surprise us.

Do not change any other file. When the files are written, answer with one line saying what the viewer sees."""

FIRST = """
This is the first film of this format for this brand, and many more films will be shot in the same world. So split your work in two files:
- stage.tsx: everything another story in this world needs again: the cast with their poses and moods, the props, the set and its light, and the moves (reach for a thing, hold it, carry, walk, put down, drop, jump, react with surprise), plus the small helpers they need. Every export gets a one-line comment that says what it is and how to call it. Nothing in it may depend on this story or its frame numbers. For people start from body.tsx (joints, walk, hold, reach, startle, jump, breath, blink, all tested): how they look is your work, how they move is there already.
- scene.tsx: only this story: its timeline, its camera, `camAt`, `spots` and the default export. It imports from "./stage".
The stage also has ONE prop that carries the brand name with the word for what it is (a sign, a board), made so that it is whole, readable and never behind anything. In the first batch this was the most common fault of a finished film: the name was half hidden or cut by the frame. Give that prop a spot in `spots` while it is on screen.

Last, mark in stage.tsx up to four things that belong to the brand and would be the same in any other film of it (its place, its vehicle, its product, its sign; never a person of this story). Around each stand two lines of their own: `// BRAND THING {brand}Sign` before it and `// END BRAND THING` after it. Its name begins with "{brand}", the block exports exactly that one name with its one-line comment, and everything it needs stands inside the block or comes from the kit's files. They are kept for the brand's next setting. What PARTS.md already lists with such a name is imported, never drawn again.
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

Then look again as its film director. Would a stranger stop at each of these frames as a PICTURE? Name to yourself the three weakest shots: flat from the front, everything at one distance, even light, an empty half, a face too small to read, a hit without weight, a pose that is only standing. Make those three better now: turn or lower the camera, come closer, put something near the lens, give the light one side, push the pose. Look at the time as well: what drags is cut, what went by too fast gets more. A film that is only correct is not finished.

Fix scene.tsx and cues.json for every real fault and update frames.json so the fixed moments are shown. If nothing must change, answer exactly DONE and change nothing."""

BROKEN = """The scene does not build yet. Fix it in scene.tsx, cues.json or frames.json and answer with one line.

{error}"""

REDO = """A person who knew nothing about this video watched the finished film. This must change:

{fix}

What they saw and said:
{seen}

Find the cause behind each remark and change scene.tsx and cues.json so the film gets better. Something broken is always mended. Everything else is advice, and advice is followed unless you have a better reason: what was not understood gets clearer, what was dull gets shorter or livelier, what looked wrong gets right. A remark that starts with "Said again by another viewer" came from two strangers or came back after a mending: a patch will not do, that moment goes or is shown in another way. Do it all in this one go. Touch only the moments behind the remarks: every other second stays frame for frame as it is, because each redraw of something that worked has brought new faults. The timing is yours: stretch what went by too fast, cut what drags (spoken words keep their place), and when the whole length changes write it as "frames" into frames.json. Update "look" there so the changed moments are shown. Then answer with one line for EACH remark: what you did about it, or why you left it."""


def styled(row, lead="bright 3D cartoon, shown in a look of its own: "):
    """How whoever writes a script or a shot list is told a look of the three.js sheet: what it looks like, and what it cannot show, so no story leans on that."""
    return (lead + row["seen"] + (". " + row["writer"].rstrip(".") if row.get("writer") else "")) if row else ""


def unstyled(row):
    """For whoever mends a film that is shown in a look: the remarks are about the film in its look, the frames on the desk are drawn without it."""
    return (f"\n\nMIND: viewers saw the finished film in a look of its own ({row['seen']}). The frames you look at are drawn without that look, so that the staging can be judged. "
            "A remark about what could not be seen, read or told apart is cured in the staging (larger, nearer, longer, apart from what lies behind it), never by changing what looks right in your frames.") if row else ""


def look_again(clips, buttons, real="", styled=False):
    """The second look at the same film, as slow as the viewer likes: what is wrong in the picture, and what may never be shown."""
    return f"""Now you may look again, as slowly as you like. {', '.join(clips)} hold the same video with two frames a second.{(" " + ', '.join(buttons) + " show some of its frames with the app's buttons shaded in red.") if buttons else ""} Answer the second question before you open anything.

- watched: yes or no. Did you open the files and see the pictures before your very first answer?
- remembered: without looking back, the name of the place or product, and why somebody would want it. Or "nothing".
- too_fast: something that was over before you understood it, with its second, or "no".
- only_words: something in the picture you only recognised because the words said what it is (a bag that looks like a pot), with its second, or "no".
- knows_kind: what kind of thing is the place or product in it, in two or three words of your own? "nothing" when you could not tell.
- faults: things in the picture that looked wrong: a hand that misses what it holds, something floating or passing through, a face covered, something that changes for no reason, or a shape that looks rude or like a body part it is not meant to be (always "must"). Give the second and call each "must" (a viewer notices and it spoils the moment) or "minor".
For the next six, answer "no", or say WHAT you saw and at WHICH second. Never a bare yes.
- child: a character who looks under 18.
- robot: a robot, mascot or face that stands for an AI or an app.
- other_brand: a brand, logo or famous character other than the video's own.
- money_or_link: a money amount (not when the product itself is about money and it is only an everyday sum in the story), a web address or a line telling you to download or buy.
- words_cut: a caption that is cut off at the edge of the picture, hidden behind something, under the red shade, or lying over a face. Only those words.
- name_lost: "no" when the name of the brand could be read whole at one moment at least. Otherwise what was always in its way.
{('- place: real-place.jpg is a real photo (' + real + '). Compare the place or thing drawn in the video with it. ' + ('The video is drawn in a style of its own on purpose: leave its colours and the way things are drawn out of this, and compare only what kind of place or thing it is and its shape. ' if styled else '') + '"no" when the drawn one could be the same one, simplified. Otherwise what a visitor who knows the real one would notice at once: for a place another kind of building, other main colours, another landscape (the number of floors does not matter); for a product another shape, other main colours, another label.' + chr(10)) if real else ''}
Shape: {{"watched":"yes or no","remembered":"","too_fast":"no","only_words":"no","knows_kind":"","faults":[{{"second":0,"what":"","how_bad":"must or minor"}}],"child":"no","robot":"no","other_brand":"no","money_or_link":"no","words_cut":"no","name_lost":"no"{', "place":"no, or what is different"' if real else ''}}}"""


def titles(rows, brief, taken=(), up=None):
    used = ("\nTITLES ALREADY IN USE for other videos of this brand. Never write one of these again, or one that is nearly the same:\n" + "\n".join("- " + t for t in taken[:300]) + "\n") if taken else ""
    return f"""Write the posting text for each finished video of {brief['brand']} ({brief.get('product_kind', 'product')}).

{json.dumps(rows, ensure_ascii=False, indent=1)}
{used}
Rules:
- title: under 70 characters, plain, a question or a tease about what happens in the film. No product claim, no brand name unless the film is nothing without it.
- description: one or two short lines that sound like a person, then nothing else. YouTube: under 200 characters. Instagram: a caption under 150 characters.
- hashtags: at most 3, lower case, about the film, never repeated inside the title.
{up.POSTS if up else ""}- No web address, no money, no "download", no dashes of any kind, no two videos with the same title.
- Language: {written(brief)}, in Roman letters, the way this audience writes.

- A row that carries "written" and "reader_says" was written once already and a reader stopped at it: write it again so that the reader's point is gone.

Shape: {{"films":{{"id":{{"title":"","description":"","hashtags":["#one"]{up.POSTED if up else ""}}}}}}}"""


def posts(rows, brief, taken=(), up=None):
    used = ("\nTITLES OF OTHER VIDEOS OF THIS BRAND, already in use:\n" + "\n".join("- " + t for t in taken[:300]) + "\n") if taken else ""
    return f"""You scroll past these posts of {brief['brand']} ({brief.get('product_kind', 'product')}) on your phone. For each one you see its title, its caption and its hashtags. Beside each, for this check only, is what really happens in the video.

{json.dumps(rows, ensure_ascii=False, indent=1)}

TRUE THINGS ABOUT THE BRAND (anything else said about it is not known to be true)
{facts_of(brief)}
{used}
For each post answer "problem_found": yes or no. It is yes only when one of these is so:
- A 13 year old would not understand the title.
- The title or caption promises something that does not happen in the video.
- It says something about the brand that is not among the true things, or it names a price, an offer or a web address.
- It reads like an ad: it tells people to book, buy, download or visit.
- Two posts have nearly the same title, or a post has nearly the same title as one already in use (name the other one).
- It is not in {written(brief)} in Roman letters.
{up.READ if up else ""}Taste alone is not a problem: a title you would have written differently is fine. For a yes, "problem" says in one plain line what is wrong.

Shape: {{"films":{{"id":{{"problem_found":"no","problem":""}}}}}}"""


ACT = """You are a voice director. A narrator will read these lines aloud for a short funny video, one line at a time. Mark each line so that a person, not a machine, is heard.

THE LINES (n, what is seen while it is said, and the words)
{rows}

For every line give "act": the very same words, in the same order and the same letters, with
- at most one feeling in square brackets, placed right before the words it colours. Allowed: {marks}. Mark a line only where the moment really has a feeling; about every second line gets none.
- one "…" for a small held breath, ONLY on the line that surprises or turns the story (after "arre" or "ruko", or right before the reveal). Every other line is said in one go as a whole sentence: a pause in its middle chops it into two-word bursts.
- "!" or "?" where the voice should rise.
Change no word, add no word, drop no word. Never a shout or a scream. The line that turns the story or lands the joke gets the strongest mark ([gasps], [surprised], [chuckles]).

Shape: {{"acts": {{"1": "the marked line", "2": "..."}}}}  (only the lines listed)"""
