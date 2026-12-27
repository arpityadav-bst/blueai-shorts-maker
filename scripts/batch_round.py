"""One big round, then one quick check.

Added 25 Dec 2026. "Batakh vs Boss" went through ten reviews and seven mendings. Its log says why: every version had one stranger, and each stranger noticed
something else; the same part was explained again instead of replaced (its evening memory confused five of six script readers); and every redraw brought faults
of its own that nobody saw before the whole film was rendered. A reader costs seconds, a redraw minutes. So now:
  1. the first look at a script or a film is taken by several strangers at once, and one list is made of what they said, by cause
  2. what two of them stumble over, or what comes back after a mending, is taken out or told another way, not explained once more
  3. strangers look at still pictures without a word on them before anything is rendered: what is that thing, and does something look wrong?
  4. after a mending the computer says which seconds look different, so what worked stays
  5. what strangers stumble over again and again is told to the next writers, as advice
After the mending one stranger checks. When that one finds the story broken, a second is asked before it is believed. Nothing here knows any brand, format or film."""
import json, re, shutil, statistics, subprocess, tempfile, threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
import core, batch_clear as C, batch_film as F, batch_guard, batch_jobs as J, batch_lean, batch_remarks as M

FIRST, CHECK = 3, 1  # strangers at the first look, and after a mending
LONG = 1800  # letters of what strangers told that go to the maker
WRITE = threading.Lock()


def many(ask, n):
    """n strangers at the same time. One that fails is no verdict; when all fail the fault is told."""
    def safe(_):
        try:
            return ask()
        except (J.Limit, J.Stop):
            raise
        except J.Fault as error:
            return error
    with ThreadPoolExecutor(n) as pool:
        got = list(pool.map(safe, range(n)))
    good = [x for x in got if x and not isinstance(x, J.Fault)]
    if not good and any(isinstance(x, J.Fault) for x in got):
        raise next(x for x in got if isinstance(x, J.Fault))
    return good


def most(answers):
    """More than half of those who said anything at all."""
    known = [x for x in answers if x is not None]
    return bool(known) and sum(map(bool, known)) * 2 > len(known)


LIST = """Several people who knew nothing saw the same short video, each once and alone. You make ONE work list for the person who mends it, so that one mending is enough.

THE STORY AS IT IS MEANT
{story}

THE VIDEO, beat by beat (the one who drew it may have moved the seconds a little, the order holds)
{beats}

WHAT THEY SAID, numbered, with who said it
{remarks}

Put remarks together that come from the same cause, also when they sound different: "who is that?", "I was lost there" and "that part was slow" can be one picture that never showed who somebody is. For each cause:
- "remarks": the numbers of all remarks behind it. Every number stands under exactly one cause.
- "where": the beats and seconds.
- "cause": one plain sentence: what in the video makes people stumble. Not what they said, but why.
- "do": one plain sentence: the smallest change that removes the cause for good. When several people stumbled there, or a remark says "Said again", one more explaining line rarely helps: usually that part goes, or is told with another picture, and the video gets no longer.
- "habit": the same mistake said so that it helps somebody who makes a completely different video: no name, no thing and no place of this one. One of these, word for word, when it fits:
{known}
  Else one new short sentence. Empty when it is a slip that only this video could have.

The most harmful cause first. Shape: {{"causes":[{{"remarks":[1],"where":"","cause":"","do":"","habit":""}}]}}"""


def one_list(self, film, by_reader, kind):
    """The remarks of several strangers as one list by cause. by_reader: for each stranger the lines they gave. A list that cannot be made never costs a remark: then the maker gets them as they were said."""
    rows = [(n, x) for n, lines in enumerate(by_reader, 1) for x in lines]
    if len(by_reader) < 2 or not rows:
        return [x for _, x in rows]
    known = habits(self, kind, 40, 1)
    try:
        got = self.jobs.ask("one list", film["slot"], batch_lean.listing(self, LIST).format(story=str(C.really(film.get("key")) or film["idea"].get("turn")) + batch_guard.keep(self, film), known="\n".join("  - " + x for x in known) or "  (none yet)",
                            beats="\n".join(f"{i}. {b['start_s']:.0f} to {b['end_s']:.0f} s. Seen: {b['show']}" + (f' Said: "{b["say"]}"' if b.get("say") else "") for i, b in enumerate(film["beats"], 1)),
                            remarks="\n".join(f"{i}. (person {n}) {x}" for i, (n, x) in enumerate(rows, 1))), ["causes"], kind="reader", blind=True)["causes"]
    except (J.Limit, J.Stop):
        raise
    except J.Fault:
        got = []
    out, taken, learned = [], set(), []
    for c in got if isinstance(got, list) else []:
        if not isinstance(c, dict) or not str(c.get("cause") or "").strip():
            continue
        ids = sorted({int(x) for x in re.findall(r"\d+", str(c.get("remarks")))} & set(range(1, len(rows) + 1)) - taken)
        if not ids:
            continue
        taken |= set(ids); mine = [rows[i - 1] for i in ids]; people = {n for n, _ in mine}
        spot = next((m[0] for _, x in mine if (m := re.match(r"Picture fault at [^:]{1,20} s", x))), "")
        twice = len(people) > 1 or any(x.startswith(C.AGAIN) for _, x in mine)
        head = f"{C.AGAIN} ({len(people)} of {len(by_reader)} saw it)" if twice else spot or "The viewer"
        clean = lambda k: " ".join(str(c.get(k) or "").split()).rstrip(".")
        out.append((twice, bool(spot), batch_lean.cause(self, c, mine, f"{head}: {clean('cause')}"[:420] + (f". Where: {clean('where')}"[:90] if clean("where") else "") + (f". Do: {clean('do')}"[:320] if clean("do") else ""))))
        if twice and clean("habit"): learned.append(clean("habit"))
    learn(self, film, learned, kind)
    return [x for *_, x in sorted(out, key=lambda x: (not x[0], not x[1]))] + [x for i, (_, x) in enumerate(rows, 1) if i not in taken]


def verdict(self, film, given, bar, kind, never=()):
    """What several strangers found together. given: for each one the marks and remarks, whether it stopped for them, whether they would send it, and lines about what they saw.
    Returns how much of the story arrived, one list for the maker, and whether somebody would send it."""
    key, beats = film["key"], film.get("beats"); shares, lines = [], []
    line = lambda words, ask: M.record(words, beats, said_by=sum(bool(ask(g)) for g in given))  # how many of them it was
    for g in given:
        share, told = C.findings(key, g["marks"], 0); shares.append(share); lines.append([*g.get("saw", []), *batch_lean.alone(self, given, g, told)])
    share = round(statistics.median_high(shares), 2)  # of two, the one who understood more: one alone who is lost never outvotes one who got it
    found = M.records(dict.fromkeys(never), beats)
    if share < bar:  # the questions that most of them missed
        missed = [q for i, q in enumerate(C.questions(key), 1) if sum(not str((g["marks"]["marks"].get(str(i)) or {}).get("got")).strip().lower().startswith("yes") for g in given) * 2 >= len(given)]
        vital = [q for q in missed if J.yes(q.get("vital"))] or missed or C.questions(key)
        found.append(line(f"{C.LOST}: " + " / ".join(f"{q['ask']} It should be: {q['answer']}" for q in vital)[:900], lambda g: C.score(key, g["marks"]["marks"])[0] < bar))
    if most([g["stopped"] for g in given]):
        found.append(line("The story does not finish: the last picture must answer the first one" if kind == "script" else "The story felt stopped in the middle: the last picture must answer the first one and be held", lambda g: g["stopped"]))
    for said in dict.fromkeys(x for g in given for x in g.get("whole", [])):  # what is said about the whole film counts when most of them say it
        if most([said in g.get("whole", []) for g in given]): found.append(line(said, lambda g: said in g.get("whole", [])))
    sent = [g["sent"] for g in given if g["sent"] is not None]
    return share, found + M.records(one_list(self, film, lines, kind), beats), (sum(sent) * 2 >= len(sent)) if sent else None


# ---- what strangers stumble over again and again
def habits(self, kind, count=8, films=2):
    """The mistakes that cost the most in earlier films, the most frequent first. Those from the skill's own list count from the start, a new one once it happened in two films.
    Half of the places are kept for what was really met: the list to start with never crowds it out."""
    seen, start = {}, set()
    try:
        for row in json.loads((J.HOME / "references/stumbles.json").read_text(encoding="utf-8"))[kind]:
            seen[row] = {"a", "b"}; start.add(row)
    except (OSError, ValueError, KeyError, TypeError):
        pass
    path = self.root.parents[1] / "state/stumbles.jsonl"
    for line in path.read_text(encoding="utf-8").splitlines() if path.is_file() else []:
        try:
            row = json.loads(line)
            if row["kind"] == kind: seen.setdefault(str(row["habit"]), set()).add(row["film"])
        except (ValueError, KeyError, TypeError):
            continue
    rows = [k for k, v in sorted(seen.items(), key=lambda x: -len(x[1])) if len(v) >= films]; met = [k for k in rows if k not in start]
    first = met[:(count + 1) // 2]; return first + [k for k in rows if k not in first][:count - len(first)]


def learn(self, film, rows, kind):
    if rows and not F.core.is_test(getattr(self, "cfg", None)):  # a test of the skill teaches the next real writers nothing: its habits would stand in the shared list
        known = {x.rstrip(". ").lower(): x for x in habits(self, kind, 99, 1)}; rows = [known.get(x.rstrip(". ").lower(), x) for x in rows]  # one mistake, one wording
        path = self.root.parents[1] / "state/stumbles.jsonl"; path.parent.mkdir(exist_ok=True)
        with WRITE, path.open("a", encoding="utf-8") as out:
            for x in dict.fromkeys(rows):
                out.write(json.dumps(dict(when=datetime.now().isoformat(timespec="seconds"), kind=kind, habit=x[:200], film=f"{self.root.name}/{film['slot']}/{film['tries']}"), ensure_ascii=False) + "\n")


def often(self, kind):
    rows = habits(self, kind)
    return ("\nWHERE STRANGERS STUMBLED MOST IN EARLIER FILMS. Advice, not law: look at your own once with these in mind, and leave any of them behind when your film is better for it.\n" + "\n".join("- " + x for x in rows) + "\n") if rows else ""


# ---- still pictures before anything is rendered
EYES = """These are still pictures from a cartoon video, in order, each with its second. Nobody gives you the story and all words over the pictures were taken away. Open every one of these files: {files}.

Go through them one by one, at the speed of somebody who looks at each for a second. For each picture:
- "see": who and what is in it and what is going on, in a few words, exactly as you take it. Call each thing by the name that comes to you first.
- "unsure": every thing you cannot name or had to think about, said by how it looks. Empty when there is none.
- "wrong": what looks wrong, broken or odd: a limb through a body or at a wrong place, something floating, a face covered, a shape that looks rude or like something it is surely not meant to be, a thing that is suddenly another or gone. Empty when nothing does.
Do not be polite and do not explain things away. It is a cartoon: simple shapes and big heads are fine.

Shape, with every picture in it: {{"opened":"yes or no","pictures":{{"the second as it stands on the picture, for example 4.2s":{{"see":"","unsure":"","wrong":""}}}}}}"""

EYES_MARK = """Strangers looked at still pictures of a cartoon video without its words. You know what each picture is meant to show. Find where they took something for something else.

WHAT IT IS MEANT TO SHOW, beat by beat, with its seconds
{beats}

WHAT EACH STRANGER SAW
{seen}

Make one list of what must be made plainer or mended in the picture:
- a person, thing or action that matters for the story and that they could not name or took for something else. The narrator's words do not excuse it: the picture has to show it.
- anything that looked wrong, broken or rude to one of them.
Leave out what does not matter for the story, what is only described in other words, and what a single still cannot show (a feeling that the next picture shows, a move).

Go through the whole film to its last picture, one entry for one thing even when it is wrong in several pictures (name their seconds in "meant"). What harms the story or the look most comes first.

Shape: {{"faults":[{{"second":0.0,"meant":"what it should be","taken_for":"what they saw, or what looks wrong","people":1}}]}}"""


def moved(beats, frames):
    """The one who draws may change the length: then the seconds of the script no longer hold, only its order."""
    return abs(beats[-1]["end_s"] - frames / F.FPS) > .5


def moments(beats, frames, most_=32, whole=None):
    """Two pictures of every beat, in its middle and just before it ends. A film that was drawn longer or shorter than its script gets them spread over its real length.
    whole: every beat of the film, when `beats` are only some of them. Until 27 Dec 2026 a check whose last beat was not changed took the film for one of another length, and showed the
    strangers pictures from all over it (10 of 30 stored checks)."""
    out = set()
    if moved(whole or beats, frames):
        n = min(most_, max(2 * len(beats), 8)); return sorted({round((i + .5) * frames / n) for i in range(n)})
    for b in beats:
        a, z = b["start_s"] * F.FPS, b["end_s"] * F.FPS
        out |= {round(a + (z - a) * .5), round(z - min(8, (z - a) * .15))}
    out = sorted(x for x in out if 0 <= x < frames)
    return out if len(out) <= most_ else [out[round(i * (len(out) - 1) / (most_ - 1))] for i in range(most_)]


def eyes(self, film, folder, frames, beats, only=None, passed=None, drawn=None):
    """What two strangers do not recognise, or find wrong, in still pictures without words. Lines for whoever draws the film. It never costs a film: when nobody could look, the film goes on to its viewers.
    only: the numbers of the beats whose pictures are shown. passed: takes what is about the drawn people or the place itself, which no shot list can change.
    drawn: called once the pictures are drawn and the build is free again (the film may be rendered while the strangers look)."""
    key, room = film["slot"], Path(tempfile.mkdtemp(prefix="stills-"))
    try:
        some = [b for i, b in enumerate(beats, 1) if only is None or b.get("n", i) in only]
        import batch_sight; before = batch_sight.remarks(self, film, only)  # "cure_check": the remarks the mending was made for. Nothing without the switch
        wanted = moments(beats, frames) if only is None else moments(some, frames, whole=beats)
        files = F.bare(folder, key, (wanted := batch_sight.shown(before, beats, frames, wanted, old=batch_sight.before_it(self, film))) if before else wanted, room, plain=True)
        if drawn: drawn()
        if getattr(self.jobs, "keep", None):  # switch "keep_turns": the pictures the strangers were shown stay beside their turns
            kept = self.jobs.keep / f"stills-{key}-{datetime.now():%H%M%S}"; kept.mkdir(parents=True, exist_ok=True)
            for x in files: shutil.copyfile(room / x, kept / x)
        def look():
            got = self.jobs.ask("eyes", key, EYES.format(files=", ".join(files)), ["pictures"], kind="reader", folder=room, tools="Read", blind=True)
            return got["pictures"] if J.yes(got.get("opened")) and isinstance(got["pictures"], dict) and got["pictures"] else None
        seen = many(look, 2)
        if not seen:
            return []
        if before: some = [b for b in beats if b in some or any(b["start_s"] <= f / F.FPS < b["end_s"] for f in wanted)]  # every beat that has a still is described
        rows = "\n".join(f"{b['start_s']:.1f} to {b['end_s']:.1f} s: {b['show']}" + (f' (words over it, taken away here: "{b["written"]}")' if b.get("written") else "") for b in some)
        if moved(beats, frames): rows = f"(The film was drawn {frames / F.FPS:.0f} s long, so these seconds are only roughly right: go by the order of the beats, and never call a picture wrong because of its second.)\n" + rows
        got = self.jobs.ask("eyes marker", key, EYES_MARK.format(beats=rows, seen="\n".join(f"STRANGER {i}: {json.dumps(x, ensure_ascii=False)}" for i, x in enumerate(seen, 1))) + (DRAWING if passed else "") + batch_sight.cures(before), ["faults"], kind="reader", blind=True); back = batch_sight.still(self, film, before, got); got = got["faults"]
        if passed and isinstance(got, list):
            passed([f"at {x.get('second')} s: {str(x.get('taken_for')).strip()[:200]}" for x in got if isinstance(x, dict) and str(x.get("about") or "").strip().lower().startswith("draw") and str(x.get("taken_for") or "").strip()])
            got = [x for x in got if not (isinstance(x, dict) and str(x.get("about") or "").strip().lower().startswith("draw"))]
        lines = [f"at {x.get('second')} s: {str(x.get('taken_for')).strip()[:200]}" + (f" (it should be: {str(x['meant']).strip()[:160]})" if str(x.get("meant") or "").strip() else "") + (" Both of them." if str(x.get("people")).strip() == "2" else "")
                 for x in (got if isinstance(got, list) else []) if isinstance(x, dict) and str(x.get("taken_for") or "").strip()][:30]
        lines = [*back, *lines]
        if lines:
            self.note("decisions.jsonl", film=key, title=film.get("title"), about="still pictures", found=lines, decision="told to whoever draws it", reason="Seen as pictures alone, without their words")
        return lines
    except (J.Limit, J.Stop):
        raise
    except Exception as error:
        self.note("faults.jsonl", film=key, fault="Nobody could look at the still pictures, the film goes on: " + str(error)[-300:]); return []
    finally:
        shutil.rmtree(room, ignore_errors=True)


DRAWING = """

Add to each fault "about": "placing" when it is about who stands or moves where, what hides what, how large something is in the picture, or a thing that was made for this one story; "drawing" when it is about how a person, an animal, the place or the product itself is drawn, wherever it stands."""


def stood_out(lines):
    return ("\nSTRANGERS looked at still pictures of your film without its words. The words do not excuse a picture nobody can read. Mend each of these in the picture itself (a plainer shape, bigger, another side, its everyday surroundings, out of the way), or leave it only when it is surely wrong:\n- " + "\n- ".join(lines) + "\n") if lines else ""


# ---- what worked stays
def differs(old, folder, wanted, limit=7.0, was=None):
    """The seconds that look different from the version strangers saw, measured on the frames that were drawn. Empty when they cannot be compared.
    was: for each frame the one of the old version that shows the same moment, when the lengths of beats changed."""
    from PIL import Image, ImageChops, ImageStat
    temp = Path(tempfile.mkdtemp(prefix="same-")); out = []
    try:
        wanted = [n for n in sorted(set(wanted)) if (folder / "out/look" / f"f{n:04d}.jpg").is_file()]  # only as many as were drawn
        old_of = lambda n: (was or {}).get(n, n)
        if was: wanted = [n for n in {old_of(n): n for n in wanted}.values() if n in was]  # one picture for each old frame, or the two rows would not lie side by side
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(old), "-vf", "select='" + "+".join(f"eq(n\\,{old_of(n)})" for n in wanted) + "',scale=54:96", "-fps_mode", "passthrough", str(temp / "%03d.png")], check=True)
        for n, was in zip(wanted, sorted(temp.glob("*.png"))):
            now = Image.open(folder / "out/look" / f"f{n:04d}.jpg").convert("L").resize((54, 96), Image.BILINEAR)
            if ImageStat.Stat(ImageChops.difference(Image.open(was).convert("L"), now)).mean[0] > limit: out.append(round(n / F.FPS, 1))
    except Exception:
        return []
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    return out


def same_moment(old, new, wanted):
    """{frame of the new film: the frame of the old one at the same place of the same beat}. Beats that only one of them has are left out."""
    was, out = {b.get("n", i): b for i, b in enumerate(old, 1)}, {}
    for i, b in enumerate(new, 1):
        o = was.get(b.get("n", i)); a, z = round(b["start_s"] * F.FPS), round(b["end_s"] * F.FPS)
        if not o: continue
        x, y = round(o["start_s"] * F.FPS), round(o["end_s"] * F.FPS)
        out.update({n: min(y - 1, x + (n - a if y - x == z - a else round((n - a) * (y - x) / max(1, z - a)))) for n in wanted if a <= n < z})
    return out


def changed(self, film, folder, wanted):
    """The seconds of the drawn frames that look different from the last version that was watched, beat by beat, also when beats have another length. The film before its landing is compared."""
    import batch_versions as VS
    att, old = self.folder(film), (film.get("seen") or [None])[-1]
    if not old or (core.look_of(film) or {}).get("id") in core.OWN_FRAME: return []  # the version that was watched is in the film's look, the frames drawn now are plain: every second would count as changed
    bare = att / old["video"].replace("video-", "plain-"); file = bare if bare.is_file() else att / old["video"]; beats = (VS.whole(att, VS.number(old["video"]))[1] or {}).get("beats") or film["beats"]
    return differs(file, folder, wanted, was=same_moment(beats, film["beats"], sorted(set(wanted)))) if file.is_file() else []


def kept(self, film, folder, wanted, frames):
    """After a mending: which seconds changed, so that the maker puts back what nobody had asked to change."""
    old = (film.get("seen") or [None])[-1]
    if (core.look_of(film) or {}).get("id") in core.OWN_FRAME: return ""  # see changed(): nothing can be measured between a film in its look and plain frames
    if old and (getattr(self, "build", None) or {}).get("short_check"):
        rows = changed(self, film, folder, wanted)
        return ("\nMEASURED: these pictures look different from the version that was watched, at second " + ", ".join(map(str, rows)) + ". Is each of these changes there because of a remark? What had worked and changed by accident goes back to how it was.\n") if rows else ""
    if not old or old.get("frames") != frames or not (self.folder(film) / old["video"]).is_file():
        return ""  # another length: every second moved, nothing can be compared
    rows = differs(self.folder(film) / old["video"], folder, wanted)
    return ("\nMEASURED: these pictures look different from the version that was watched, at second " + ", ".join(map(str, rows)) + ". Is each of these changes there because of a remark? What had worked and changed by accident goes back to how it was.\n") if rows else ""


def look(self, film, desk, key, frames, rounds):
    """Draw the frames the scene writer chose and let it fix what it sees, together with what strangers see in the pictures alone. Returns the build that goes to render."""
    import batch_judge as V
    card, folder, flat = self.cards[film["slot"]], None, []
    tools = "Read,Write,Edit,Glob,Grep"
    for n in range(rounds + 1):
        frames = V.length(desk, frames, film["beats"], F.FPS)
        folder = self.built(film, desk, key, frames)
        if n == rounds:
            F.measure(folder, key, frames, card["platform"], advice=flat)
            break
        try:
            wanted = [f for f in json.loads((desk / "frames.json").read_text(encoding="utf-8-sig"))["look"] if 0 <= int(f) < frames]
        except (OSError, ValueError, KeyError, TypeError):
            wanted = []
        wanted = wanted or sorted({*range(0, frames, max(1, frames // 26)), *[round(b["start_s"] * F.FPS) + 4 for b in film["beats"]]})
        try:
            faults = "\n".join(x for x in (F.measure(folder, key, frames, card["platform"], advice=flat), *flat) if x)
            names = F.draw(folder, key, wanted, desk, card["platform"])
        except J.Fault as error:  # it builds but breaks while drawing: back to its writer, the round is used
            self.jobs.run("scene repair", film["slot"], J.BROKEN.format(error=error), folder=desk, tools=tools, resume=film.get("session")); continue
        odd = eyes(self, film, folder, frames, film["beats"]) if n < 2 else []  # the first drawing, and the one after its mending
        words, _ = self.jobs.run("scene look", film["slot"], J.LOOK.format(names=", ".join(names), faults=(("\nMEASURED: " + faults + "\n") if faults else "") + (kept(self, film, folder, wanted, frames) if not n else "") + stood_out(odd)),
                                 folder=desk, tools=tools, resume=film.get("session"))
        if words.strip().upper().startswith("DONE"):
            break
    if flat:  # advice is never a reason to lose a film, but the report says it
        self.note("decisions.jsonl", film=key, about="camera", decision="kept", reason=" ".join(flat)[:600])
    return folder
