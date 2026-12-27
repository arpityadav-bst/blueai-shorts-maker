"""What is settled before anything is drawn (switch "upstream" in batch.json): what the films are for, the one thing only this brand has, the first picture,
what people would type under it, the real shot that answers the story, where a script is over for a stranger, and what made the watched format work.

Everything here is a question, a field or a hint. An empty answer never costs an idea or a film. The writers' and readers' prompts take an `Up` or nothing;
without it they are letter for letter what they were. What the brief's sealed form has no place for stands in the run's own `brief-more.json`:
  {"only_here": [{"id": "o1", "what": "...", "shown_by": "id of a real clip or picture in the brief, or no clip"}],
   "weeks": {"f07": {"from": "11-01", "to": "04-30", "why": "the park is open"}}}
Nothing here knows any brand, format or film."""
import json, re
from collections import Counter
from datetime import date
from pathlib import Path
import core, first_set

PAGE = Path(__file__).resolve().parents[1] / "references/upstream.md"
TOUCHES = ("animals", "water", "roads", "food", "health", "money", "festivals", "family roles")
NONE_FITS = "none fits"
OVER = """
And two more, by the number of the picture, numbers only:
- over: Where was the story over for you? The number of the picture after which you had everything. The last number when you needed all of it.
- spare: Which seconds could go, and you would not miss them? The numbers of those pictures, or "none"."""
MUTE = "It is played to you here picture after picture, each for a second or two. The sound of your phone is off: you see the pictures and the words written in them, and nothing else"


# ---- the run's own page beside the brief
def more(root, brief):
    """(what brief-more.json says, what is wrong with it in plain words). A slip in it is told and left out: it never stops a run."""
    path, wrong = root / "brief-more.json", []
    try:
        said = core.read(path) if path.is_file() else {}
    except ValueError as error:
        said, wrong = {}, [f"brief-more.json cannot be read: {error}"]
    said = said if isinstance(said, dict) else {}; only, real = [], brief.get("assets") or {}
    for i, row in enumerate(said.get("only_here") or [], 1):
        if not isinstance(row, dict) or not str(row.get("what") or "").strip():
            wrong.append(f"only_here, entry {i}: it needs \"what\", the thing in plain words"); continue
        by = str(row.get("shown_by") or "no clip").strip()
        if by not in real and by != "no clip":
            wrong.append(f"only_here, entry {i}: the brief has no clip or picture called {by!r}"); by = "no clip"
        only.append(dict(id=str(row.get("id") or f"o{i}"), what=str(row["what"]).strip(), shown_by=by))
    weeks = {}
    for key, row in (said.get("weeks") or {}).items():
        if key in (brief.get("facts") or {}) and isinstance(row, dict) and all(re.fullmatch(r"(\d{4}-)?\d\d-\d\d", str(row.get(k) or "")) for k in ("from", "to")):
            weeks[key] = dict(row)
        else:
            wrong.append(f'weeks, {key}: it needs the id of a fact in the brief, with "from" and "to" as month-day (11-01) or a whole date')
    return dict(only_here=only, weeks=weeks), wrong


def now_true(row, today):
    """Whether a day lies in the weeks of a dated fact. Weeks without a year come back every year and may run over New Year."""
    a, z = str(row["from"]), str(row["to"]); day = today.isoformat()
    if len(a) == len(z) == 10:
        return a <= day <= z
    a, z, day = a[-5:], z[-5:], day[-5:]
    return a <= day <= z if a <= z else day >= a or day <= z


def advice(root, brief):
    """What the session reads after the scout, before any idea is written."""
    said, wrong = more(root, brief); assumed = [k for k in ("campaign_goal", "takeaway") if k in (brief.get("assumed") or [])]
    out = dict(films_are_for=dict(goal=brief.get("campaign_goal") or "not said", takeaway=brief.get("takeaway") or "not said", **({"assumed": assumed} if assumed else {})),
               only_here=said["only_here"] or "Missing, nothing waits for it: write three to five things only this brand has into brief-more.json (references/batch.md, \"Before anything is drawn\"), each with the id of the real clip or picture that shows it, or \"no clip\"")
    return dict(out, **({"dated_facts": said["weeks"]} if said["weeks"] else {}), **({"brief_more_says_wrong": wrong} if wrong else {}))


# ---- what the writers and readers are told
class Up:
    def __init__(self, root, brief, clips=None, today=None, series=None):
        self.brief, self.clips, self.today, self.series = brief, clips or {}, today or date.today(), series
        said, self.wrong = more(root, brief); self.only, self.weeks = said["only_here"], said["weeks"]
        asked = core.read(Path(root) / "request.json").get("order") or {} if root and (Path(root) / "request.json").is_file() else {}; self.shape = first_set.SHAPES.get(asked.get("shape"), "")  # only when the user named it
        self.page = PAGE.read_text(encoding="utf-8").strip()

    def purpose(self, now=True):
        goal = {"awareness": "strangers learn that it exists and remember one thing about it", "comments": "people write under it", "views": "many people watch it to the end"}
        word = str(self.brief.get("campaign_goal") or "").strip(); rows = ["", "WHAT THESE FILMS ARE FOR"]
        rows.append(f"- The aim: {word or 'nobody said, so take it that strangers should learn that it exists'}{': ' + goal[word] if word in goal else ''}")
        if self.shape: rows.append(f"- The set: {self.shape}")
        if self.brief.get("takeaway"): rows.append(f"- What a stranger can say after a film: {self.brief['takeaway']}")
        if now and str(self.brief.get("timely_hook") or "").strip(): rows.append(f"- On people's minds in these weeks: {self.brief['timely_hook']}")
        if self.only:
            rows.append("- What only this brand has. Each film carries ONE of these: best SEEN in what happens, said only when the story needs it:")
            rows += [f"  - {o['id']}: {o['what']}" + (f" (a real shot shows it: {o['shown_by']})" if o["shown_by"] != "no clip" else "") for o in self.only]
        if self.weeks:
            rows.append(f"- True only in some weeks (today is {self.today.isoformat()}):")
            rows += [f"  - {k}: from {w['from']} to {w['to']}{', ' + str(w['why']) if w.get('why') else ''}. " + ("It holds now" if now_true(w, self.today) else "It does NOT hold now: leave it for its own weeks") for k, w in self.weeks.items()]
        return "\n".join(rows) + "\n"

    def shots(self, platform):
        rows = self.clips.get(platform) or {}
        return "\nREAL SHOTS A FILM MAY END ON\n" + "\n".join(f"- {k}: {c['shows']}" for k, c in rows.items()) + "\n" if rows else ""

    def craft(self):
        return "\n" + self.page + "\n"

    def ideas(self, platform, home=None):
        names, out = people(home), ""
        if names: out += "\nTHE PEOPLE OF THIS WORLD HAVE NAMES, and viewers may know them already. Bring one back when a new want fits them, never only to have them there:\n" + "\n".join(f"- {who}: {name}" for who, name in names.items()) + "\n"
        if self.series: out += "\nTHESE FILMS ARE A SERIES. They go on from this one: the same people in the same world, and in every film a NEW want, a new turn and a new end:\n" + json.dumps(self.series["idea"], ensure_ascii=False, indent=1) + "\n"
        return self.purpose() + self.shots(platform) + out + self.craft()

    def form(self, base):
        """The idea's lines with the new ones. Each may be answered with "none" or "not sure"."""
        return {**base, "comment": "what a viewer would really type under it, in their own words, letter for letter. nothing, when nobody would",
                "first_picture": "what a stranger sees at 0.0 seconds with the sound off: who or what, doing what, from how near. not sure is an answer",
                "lands_on": f"the id of the real shot that answers this story, or {NONE_FITS}", **({"only_here": "the id of the thing only this brand has that is seen in it, or none"} if self.only else {})}

    NAMES = ',"names":{"who in this world":"an everyday name, only when this story gives one of its people a name that should stay"}'

    PICK = """
Now read them once more as somebody who has made films for brands that millions sent on. For every idea also:
- "stop": 0 to 10. Only its "first_picture", the sound off, your thumb already moving: would you stop? What would you want to know?
- "write": what people would type under it, letter for letter. "nothing" is an honest answer.
- "rival": put the nearest rival in this brand's place. "same" when the story works just as well, else in a few words what would be lost.
Hold the ideas against each other on these three as well, and let them move the order. A line somebody left empty or "not sure" is no fault: judge the story, and say in "reason" what first picture you would give it.
"""
    PICKED = ',"stop":0,"write":"","rival":"same, or what would be lost"'
    TOGETHER = """- The same part of the brand in two ideas is no repeat by itself: many a product has only one or two parts. They repeat when that part also does the same job in the same way for the same problem.
- When one of the formats lives from an answer by the viewer (a choice, "which one are you?") and has a good idea of that kind, one film of the set is usually one. A habit, not a rule.
- Look at the first pictures side by side as well: two films that open on the same picture feel like one.
"""

    def picker(self):
        return self.purpose() + self.PICK

    def script(self, idea):
        only = next((o for o in self.only if o["id"] == str(idea.get("only_here") or "").strip()), None); lands = str(idea.get("lands_on") or "").strip()
        rows = ["- \"hook\" is one thought, and it stands in three places: the first words on the screen or in the voice, the title, and later the cover. Write it as the viewer's thought, not as a plan.",
                "- The idea's \"first_picture\" is a proposal for the first beat. A stronger one takes its place.",
                "- The brand is a thing in the story from where it does its job on: somebody wants it, uses it, reaches it, hides it. It stays part of what happens, and a stranger can say afterwards whose film it was. Its name sits on something people look at anyway."]
        if only: rows.append(f"- What only this brand has and this film carries: {only['what']}. It is best seen in what happens, and said only when the story needs it.")
        if lands and lands in {k for row in self.clips.values() for k in row}: rows.append(f"- The idea saw this real shot as the answer to the story: {lands}. Keep it unless your script found a better one.")
        rows.append('- A real picture, when some are listed, shows what is real about this brand: a place, a thing, a screen, a taste being made. Use one where the story is better for seeing the real thing.')
        rows.append(f'- "touches": which of these the film shows or is about, so that it can be found again: {", ".join(TOUCHES)}. An empty list when none.')
        return self.purpose() + self.craft() + "\n".join(rows) + "\n"

    TOUCHED = '"touches":[],'

    def refused(self):
        """The brand's own list, for the one who checks the truth."""
        rows = [str(x) for x in self.brief.get("no_go") or [] if str(x).strip()]
        return ("\n\nThis brand itself never shows the following. Say yes under \"banned\" also when a script really shows or promises one of them:\n" + "\n".join("- " + x for x in rows)) if rows else ""

    POSTS = """- "description" asks ONE question that a single word can answer. It keeps the moral of the story to itself.
- "cover": the picture that stands for the video in the profile. "second" is a second of the video, taken from its "beats", where one look makes curious. "words" are three to five words on it.
- The title, the first words in the video and the cover say the same ONE thought, "hook" in the row, each in other words.
- "first_comment": one line that is pinned under it: a side to take, or something small that only somebody who saw the video says. No link, no offer, nothing about the brand that is not true.
"""
    POSTED = ',"cover":{"second":0,"words":""},"first_comment":""'
    READ = "- The words on the cover (\"cover\") and the pinned line (\"first_comment\") count like the caption for every point above.\n"


def of(batch):
    """The batch's own Up, or nothing with the switch off."""
    core.check(batch.build["upstream"] or not batch.cfg.get("series_from"), 'batch.json: "series_from" is part of "build": {"upstream": true}. Switch that on or take the line out')
    return Up(batch.root, batch.brief, batch.clips, series=getattr(batch, "series", None)) if batch.build["upstream"] else None


# ---- a series on purpose
def people(home):
    """The names the people of a setting carry, from its folder."""
    try:
        said = core.read(home / "people.json") if home and (home / "people.json").is_file() else {}
    except ValueError:
        return {}
    return {str(k): str(v) for k, v in said.items() if str(v).strip()} if isinstance(said, dict) else {}


def series(home, cfg, brand):
    """The film a series goes on from: "series_from": "RUN/SLOT" in batch.json. Its setting becomes the setting of every film of this run."""
    said = str(cfg.get("series_from") or "").strip()
    if not said:
        return None
    import batch
    run, _, slot = said.partition("/"); root = home / "runs" / core.identifier(run); state = root / "batch/state.json"
    core.check(state.is_file() and (core.read(state)["films"].get(slot) or {}).get("idea"), f'batch.json: "series_from" says {said!r}, and no film like that was made on this computer. It is written RUN/SLOT')
    core.check(core.read(root / "brief.json")["brand"] == brand, f'batch.json: "series_from" names a film of another brand: {said}')
    idea = core.read(state)["films"][slot]["idea"]
    return dict(name=batch.cards(root)[slot]["name"], idea={k: idea[k] for k in ("title", "subject", "want", "turn", "ending", "names") if idea.get(k)})


def keep_names(batch, films):
    """Names a finished film gave to people of its setting stay with the setting. The first name stays."""
    if batch.up and not core.is_test(batch.cfg):
        for f in films:
            new, home = f["idea"].get("names"), batch.home(batch.cards[f["slot"]]) if f["slot"] in batch.cards else None
            if isinstance(new, dict) and home and home.is_dir():
                have = people(home); both = {**{str(k).strip()[:60]: str(v).strip()[:30] for k, v in new.items() if str(k).strip() and str(v).strip()}, **have}
                if both != have: core.write_json(home / "people.json", both, replace=True)


# ---- the script's strangers
def numbers(said, most):
    return sorted({int(x) for x in re.findall(r"\d+", str(said or ""))} & set(range(1, most + 1)))


GOES = ". Do: Take it out, or put what the story needs of it into the beat beside it. When the story, its joke or the brand's part in it would lose something, it stays: then say in \"answered\" what would be lost"


def spared(beats, answers):
    """The numbers of the beats that two of its strangers would not miss: {beat: how many said so}."""
    count = Counter(i for a in answers if isinstance(a, dict) for i in numbers(a.get("spare"), len(beats)))
    return {i: many for i, many in sorted(count.items()) if many > 1}


def unanswered(film, beats, answers):
    """Switch "pace": beats two strangers would not miss, which stand in the new script word for word while its writer says nothing about them. One note for the writer, or nothing.
    What stays is the writer's to decide: a beat the story lives from is never taken out by code."""
    plain = lambda t: " ".join(re.findall(r"\w+", str(t or "").lower())); have = {plain(b.get("say") or b.get("show")) for b in beats}
    stays = [x for x in film.get("spared") or [] if plain(x["say"] or x["show"]) in have]
    rows = [plain(" ".join(map(str, a.values())) if isinstance(a, dict) else a) for a in (answers if isinstance(answers, list) else [answers] if answers else [])]
    def told(x):  # it is named by its number, or five of its words in a row are said again
        words = plain(x["say"] or x["show"]).split(); row = [" ".join(words[i:i + 5]) for i in range(max(1, len(words) - 4))]
        return any(str(x["n"]) in " ".join(re.findall(r"\bbeats?((?: (?:\d+|and))+)", r)).split() or any(w in r for w in row) for r in rows)
    if len(rows) >= max(1, len(re.findall(r"^- ", str(film.get("note") or ""), re.M))): return ""  # every point was answered, this one too
    left = [x for x in stays if not told(x)]
    return ("Two people would not miss these beats, they stand in your new script as they were, and \"answered\" does not say why: " + " / ".join(f'"{(x["say"] or x["show"])[:120]}"' for x in left)
            + ". For each: take it out, or put what the story needs of it into the beat beside it, or keep it and say in \"answered\" what the story would lose without it. Never the beat the story lives from, never the one in which the brand does its job.") if left else ""


def length(beats, answers, pace=False):
    """Where the script was over for its strangers and what they would not miss: (remarks two of them share, what one alone said)."""
    n, at, shared, alone = len(beats), lambda i: f"{beats[i - 1]['start_s']:.0f} to {beats[i - 1]['end_s']:.0f} s", [], []
    over = sorted(x[-1] for a in answers if isinstance(a, dict) and (x := numbers(a.get("over"), n)) and x[-1] < n)
    if len(over) > 1:
        k = over[1]; shared.append((sum(x <= k for x in over), f"For {sum(x <= k for x in over)} of {len(answers)} people the story was already over after beat {k}: ask what the rest still gives them, and whether they get it sooner. The length itself is no fault. Where: beat {k + 1}, {at(k + 1)}"))
    elif over:
        alone.append(f"for one of {len(answers)} the story was over at {beats[over[0] - 1]['end_s']:.0f} s of {beats[-1]['end_s']:.0f}")
    count = Counter(i for a in answers if isinstance(a, dict) for i in numbers(a.get("spare"), n))
    for i, many in sorted(count.items()):
        if many > 1: shared.append((many, f"{many} of {len(answers)} people would not miss this beat: \"{str(beats[i - 1].get('say') or beats[i - 1]['show'])[:120]}\". Where: beat {i}, {at(i)}" + (GOES if pace else "")))
        else: alone.append(f"one of {len(answers)} would not miss {at(i)}")
    return shared, alone


def handed(film):
    """What the one who draws the film gets from here."""
    said = (film.get("muted") or {}).get("told")
    return dict(**({"why_somebody_stops_at_the_first_beat": film["hook"]} if film.get("hook") else {}), **({"told_by_somebody_who_saw_it_without_sound": said[:900]} if said else {}))


def opening(script):
    """The same for a prompt that is written out: a few lines, or nothing."""
    hook, told = script.get("why_somebody_stops_at_the_first_beat"), script.get("told_by_somebody_who_saw_it_without_sound")
    return (f"\nWHY SOMEBODY STOPS AT THE FIRST BEAT: {hook} The very first frame already shows it.\n" if hook else "") + \
           (f"\nSOMEBODY SAW THIS SCRIPT WITHOUT ITS SOUND and told it like this. What they missed is worth showing plainer where that is easy:\n{told}\n" if told else "")


# ---- posting
def posted(row, film):
    """The cover and the line to pin, cleaned. What cannot be used is left out."""
    from batch_post import clean
    cover, out = row.get("cover") if isinstance(row.get("cover"), dict) else {}, {}
    try:
        second = round(min(max(0.0, float(cover.get("second"))), max(0.0, float(film.get("seconds") or film["beats"][-1]["end_s"]) - .1)), 1)
    except (TypeError, ValueError):
        second = 0.0
    words = " ".join(clean(cover.get("words") or "").split()[:5])
    if words: out["cover"] = dict(second=second, words=words)
    if clean(row.get("first_comment") or ""): out["first_comment"] = clean(row["first_comment"])[:200]
    return out


def to_post(film):
    beats = film["beats"]; first = next((b.get("say") or b.get("written") for b in beats if b.get("say") or b.get("written")), "")
    return dict(hook=film.get("hook") or "", first_words=first, beats=[dict(second=round(b["start_s"], 1), seen=str(b["show"])[:160]) for b in beats])


# ---- what made the format work
ENGINE = ("seconds", "spoken_words", "first_picture", "sound_kind", "camera", "top_comment")


def spoken(doc):
    """How many words are spoken in a watched clip. None when nobody could tell."""
    if type(doc.get("spoken_words")) is int:
        return doc["spoken_words"]
    said = [str(s.get("spoken") or "") for s in doc.get("scenes") or [] if isinstance(s, dict)]
    said = [x for x in said if not re.match(r"\W*(none|no |nothing|unclear|silen|n/a|\W*$)", x.strip().lower())]
    return sum(len(x.split()) for x in said) if doc.get("scenes") else None


def seen(url):
    from links import video
    from scout import watched
    try:
        return watched(video(url)[1]) or {}
    except (ValueError, OSError, KeyError, TypeError):
        return {}


def engine(url):
    """What the watcher wrote down about how a clip is made, for the writers. Clips watched before these fields existed give what they have."""
    doc = seen(url)
    return {k: (str(doc[k])[:300] if isinstance(doc[k], str) else doc[k]) for k in ENGINE if doc.get(k) not in (None, "", "unclear")}


def enrich(root, cards):
    """The engine's fields beside each watched clip of a card. After the group's name was made from it, so a run that began before goes on."""
    studied = core.read(root / "binding.json").get("studied", {})
    for slot, card in cards.items():
        rows = [x for part in studied.get(slot, {}).values() for x in part][:2]; card["sources"] = [str(x.get("url") or "") for x in rows]
        for x, how in zip(rows, card["format"].get("how_it_works") or []): how.update(engine(x.get("url")))


def differs(film, card):
    """One line: how the finished film differs from the clip its format comes from. A hint for whoever reads the report."""
    doc = next((d for d in map(seen, card.get("sources") or []) if d), None)
    if not doc:
        return ""
    out, mine, theirs = [], sum(len(str(b.get("say") or "").split()) for b in film["beats"]), spoken(doc)
    a, z = float(film.get("seconds") or film["beats"][-1]["end_s"]), float(doc.get("seconds") or 0)
    if z and abs(a - z) > .2 * max(a, z): out.append(f"{a:.0f} s against {z:.0f}")
    if theirs is not None:
        if bool(mine) != bool(theirs): out.append("narrated against wordless" if mine else "wordless against narrated")
        elif mine and max(mine, theirs) > 1.5 * min(mine, theirs): out.append(f"{mine} spoken words against {theirs}")
    first = str(doc.get("first_picture") or next((s.get("picture") for s in doc.get("scenes") or [] if isinstance(s, dict)), "") or "")
    if first: out.append(f"first picture: \"{str(film['beats'][0]['show'])[:110]}\" against \"{first[:110]}\"")
    return "differs from its source in: " + ", ".join(out) if out else ""


# ---- the report and the record of made films
def record(batch, film):
    """Two fields for the record of made films: the only-here thing it shows, and what it touches should bad news come."""
    if not batch.up:
        return {}
    only = next((o["what"] for o in batch.up.only if o["id"] == str(film["idea"].get("only_here") or "").strip()), "")
    return dict(only_here=only, touches=film.get("touches") or [])


def report(batch, films):
    up, out = batch.up, []
    for f in films:
        rows = []
        if up:
            kept = record(batch, f)
            if up.only: rows.append("only here: " + (kept["only_here"] or "none of the list"))
            if kept["touches"]: rows.append("touches: " + ", ".join(kept["touches"]))
            if f["slot"] in batch.cards and (line := differs(f, batch.cards[f["slot"]])): rows.append(line)
            rows += [f"the script: {x}" for x in f.get("alone") or []]
        if f.get("muted"): rows.append(f"without its sound the script was told like this ({f['muted']['share']:.0%} of the story arrived): {f['muted']['told'][:500]}")
        out += [f"- {f['slot']}: {x}" for x in rows]
    head = [f"What the films are for: {batch.brief.get('campaign_goal') or 'not said'}. {batch.brief.get('takeaway') or ''}".rstrip(), ""] if up else []
    head += [f"- brief-more.json: {x}" for x in up.wrong] if up else []
    return ["", "## Settled before anything was drawn, as hints", "", *head, *out] if out or head else []
