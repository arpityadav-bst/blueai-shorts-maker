"""Does a stranger understand it? One place for the only test that counts for a story, used on every script and every finished film.

Added 24 Dec 2026. A film whose hero and enemy had meanings that only its script knew passed every reader: the script reader read those meanings in the script,
and the film viewer was asked "did you understand it?" and said yes. So nobody marks themself any more:
  1. the key: somebody who knows the whole story writes down the few questions a stranger must be able to answer, with the answers, and what a camera would see
  2. the stranger: gets only the pictures (and what is really said or written in them), tells what they saw, then answers the questions
  3. the marker: never saw the film, holds the answers against the key, and turns every other remark of the stranger into a finding too
Nothing here knows any brand, format or film."""
import json, re, shutil, subprocess, tempfile
from pathlib import Path
import batch_jobs as J

LOST = "Nobody can tell what is going on"  # breaks a film: it stands in batch_judge.BREAKS
AGAIN = "Said again by another viewer"
PARTLY = "Hard to follow"  # a remark: mended like any other
VITAL = PARTLY + ", and the film lives from it"  # a question the story cannot do without did not arrive whole: it earns one more mending (batch_judge.weighty)
MOST = 6  # questions for one film
# How much of a story has to arrive. Measured on 24 Dec 2026 on 14 films of four brands and of strangers: six clips that millions watched came to .83 to 1.0 (once each,
# two of them twice), a clip with no story to .67, films a person could not follow or had to watch twice to .58 to .80. Below BAR nobody can follow it. A script is
# cheap to write again, so its first version is held to SCRIPT_BAR. Every question that did not arrive is told to the maker, also above the bar.
BAR, SCRIPT_BAR = .7, .8


def key(rows):
    """rows: id, story (the idea) and script (said, shown). The only reader of the three who may know what everything means."""
    return f"""You know everything about these short videos. Strangers will soon see them once, on a phone, knowing nothing. Prepare their test.

{json.dumps(rows, ensure_ascii=False, indent=1)}

For each video:
- "questions": the {MOST} or fewer things a stranger MUST get, or the story means nothing to them. Begin with each main figure or thing: what or who is it, in this story? Then: what does the hero want and why does it matter, what stands in the way and why does that get worse, what turns it around and why, how does it end. Leave out what the story does not have, and never ask about small things.
  - "ask": the question in simple words. It points at a thing only by how it LOOKS ("the grey round thing with sleepy eyes") and gives nothing away: no name, no meaning, no feeling, no reason, no hint.
  - "answer": what the maker means by it, in one plain sentence, with the part that matters most first. When a figure stands for something (a promise, a fear, laziness), that meaning IS the answer.
  - "vital": "yes" when the story makes no sense without it, else "no".
- "camera": for each picture of the script, in order, what somebody without sound and without the script would SEE: shapes, colours, people, places, moves. Take out every name, meaning, feeling, aim and reason that the picture itself does not show, also in the middle of a sentence. A thing that is not something everybody knows at one look is described by its shape and colour only. Words that are really written in the picture (on a sign, in a chat bubble) stay, in quotation marks.

Shape: {{"scripts":{{"id":{{"questions":[{{"ask":"","answer":"","vital":"yes or no"}}],"camera":["one text for each picture"]}}}}}}"""


FIRST = """Imagine you are 12. You are lying on your bed and this short video comes up in your feed. You see it ONCE, at normal speed, you do not stop it and you do not go back.{speak}

{what}

Now tell a friend about it, the way you would talk: who is in it, what each of them is, what they want, what happens and why, how it ends. Say it straight where you did not get something, where you were bored, where something looked wrong, and at which second you would have swiped away, if you would. You are not in a test and there is nothing to work out: whatever did not come to you while it was playing, you did not get. At most eight sentences."""

ASK = """Now some questions about what you just saw. Answer from memory, in one short sentence each, what you really understood while it was playing. Do not look again and do not work it out now from the question. "No idea" is a good answer.

{questions}

Shape, with every question in it: {{"answers":{{"1":"..."{shape}}}}}"""


MORE = """
And with the same names as here:
- finished: yes or no. Did the end complete what the beginning opened? No when it just stops, or when you ask "and then?". An end that asks YOU to take a side is finished when you could answer it.
- send: the ONE person in your life you would send it to and what you would write with it, or "nobody".
- comment: what you would write under it, word for word, or "nothing"."""

ENDS = ("finished", "send", "comment")


def ask(k, over=""):
    """The questions about one story, and the three that go with every story. All of them stand in the answer's shape: on 24 Dec strangers left the last three out,
    that silence was read as "it does not finish", and a good story was thrown away for it.
    over: two more questions for a script (batch_upstream.OVER): where it was over, and what could go. Nobody is asked twice for them."""
    return ASK.format(questions=asked(k) + MORE + over, shape="".join(f',"{x}":"..."' for x in [*map(str, range(2, len(questions(k)) + 1)), *ENDS, *(("over", "spare") if over else ())]))


def silent(k, said):
    """The questions nobody answered. An answer that is not there is no verdict on a story."""
    return [x for x in [*map(str, range(1, len(questions(k)) + 1)), *ENDS] if not str(said.get(x) if isinstance(said, dict) and said.get(x) is not None else "").strip()]


PLAY = """It lies in this folder. Open these files in this order, each once: {files}. The pictures are what passes your eyes, one for every second, with the second on it. heard.md is what is spoken. Open nothing else."""


PLAY_TRUE = """It lies in this folder. Open these files in this order, each once: {files}. The pictures are what passes your eyes, with the true second on each. At the beginning and near the end they stand closer together: nothing is slower there. heard.md is what is spoken, with its seconds. Open nothing else."""


def mark(rows):
    """rows: id, key (ask, answer, vital), told (free words), answers, before (remarks an earlier viewer made)."""
    return f"""You are the marker. A stranger saw a short video once. You did not see it. You have the maker's key and everything the stranger said.

{json.dumps(rows, ensure_ascii=False, indent=1)}

For each video:
- "marks": for each question number, "got": "yes" when the stranger has the heart of the maker's answer, in whatever words. "partly" when they have a piece of it, had to guess, or say they are not sure. "no" when they say something else, only describe how it looks, or have no idea. Be strict about meaning and easy about words. Naming a thing by its shape is not knowing what it is. When it is not "yes", "instead" says in a few words what they took it for.
- "remarks": every other complaint, doubt, boredom or oddness anywhere in what the stranger said, also a small half sentence: one entry each, with "about" (what it is), "second" (when they named one, else empty), "kind": "unclear", "dull", "looks wrong", "sound", "leaves" (they would swipe away there) or "other", and "again": "yes" when one of the remarks in "before" was about the same thing. Never leave one out and never add one of your own. Praise is no remark.

Shape: {{"scripts":{{"id":{{"marks":{{"1":{{"got":"yes, partly or no","instead":""}}}},"remarks":[{{"about":"","second":"","kind":"","again":"yes or no"}}]}}}}}}"""


def questions(k):
    return [q for q in (k or {}).get("questions") or [] if isinstance(q, dict) and str(q.get("ask") or "").strip() and str(q.get("answer") or "").strip()][:MOST]


def asked(k):
    return "\n".join(f"{i}. {q['ask']}" for i, q in enumerate(questions(k), 1))


def really(k):
    """What truly happens in the film, for whoever writes its title."""
    return " ".join(str(q["answer"]) for q in questions(k))


def marked(k, m):
    """A mark for every question, or it was not marked."""
    marks = (m or {}).get("marks")
    return isinstance(marks, dict) and all(isinstance(marks.get(str(i)), dict) and marks[str(i)].get("got") for i in range(1, len(questions(k)) + 1))


def score(k, marks):
    """How much of the vital part arrived, 0 to 1, and the questions that did not arrive whole."""
    worth, missed, rows = 0.0, [], questions(k)
    vital = [i for i, q in enumerate(rows) if J.yes(q.get("vital"))] or list(range(len(rows)))
    for i, q in enumerate(rows):
        m = marks.get(str(i + 1)) or {}; got = str(m.get("got") or "no").strip().lower()
        if i in vital:
            worth += 1 if got.startswith("yes") else .5 if got.startswith("part") else 0
        if not got.startswith("yes"):
            missed.append((i in vital, got, q, str(m.get("instead") or "").strip()))
    return (worth / len(vital) if vital else 1.0), missed


def findings(k, given, bar=BAR):
    """How much arrived, and what the maker hears: what was not understood, then every remark the stranger made in passing."""
    part, missed = score(k, given.get("marks") or {})
    line = lambda m: f"{m[2]['ask']} It should be: {m[2]['answer']}" + (f" They took it for: {m[3]}" if m[3] else "")
    out = []
    if part < bar:
        out.append(f"{LOST}: " + " / ".join(line(m) for m in missed if m[0])[:900])
        missed = [m for m in missed if not m[0]]
    out += [(f"{VITAL}: {line(m)} Give that moment room: hold the picture on it, large and alone, let the voice say it in plain words after a pause, and write the one word it turns on over the picture"[:620] if m[0] else f"{PARTLY}: {line(m)}"[:400]) for m in missed]
    for r in given.get("remarks") or []:
        if isinstance(r, dict) and str(r.get("about") or "").strip():
            at = f" (at {str(r['second']).strip()} s)" if str(r.get("second") or "").strip() else ""
            out.append((AGAIN if J.yes(r.get("again")) else "The viewer") + f", {str(r.get('kind') or 'other').strip()}: {str(r['about']).strip()}"[:320] + at)
    return round(part, 2), out


def glimpses(video, out, beats=(), every=1.0, width=230, end=None):
    """What passes the eyes of somebody who sees a film once: one small picture for every second, and the words with their seconds.
    `end` (switch "eyes"): the second at which the drawn part ends. The pictures are then taken at their true times, from the first frame on (batch_eyes.py)."""
    import media_sheets
    if end is not None:
        import batch_eyes
        names = batch_eyes.sheet(video, out, "seen", end, every, width=width)
        (out / "heard.md").write_text("\n".join(f"{b.get('say_at', b['start_s']):.1f} s: {b['say']}" for b in beats if b.get("say")) or "Nobody speaks.", encoding="utf-8")
        return names + ["heard.md"]
    out.mkdir(parents=True, exist_ok=True); temp = Path(tempfile.mkdtemp(prefix="glimpse-"))
    try:
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"fps={1 / every}:round=down:start_time=0,scale={width}:-1", str(temp / "%03d.jpg")], check=True)
        media_sheets.grid([(f"{i * every:.0f}s", p) for i, p in enumerate(sorted(temp.glob("*.jpg")))], out, "seen", 5, 1, width=width)
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    said = [f"{b['start_s']:.0f} s: {b['say']}" for b in beats if b.get("say")]
    (out / "heard.md").write_text("\n".join(said) or "Nobody speaks.", encoding="utf-8")
    return sorted((p.name for p in out.glob("seen-*.jpg")), key=lambda n: int(re.findall(r"\d+", n)[0])) + ["heard.md"]
