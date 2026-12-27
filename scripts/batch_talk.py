"""How fast a story is told (switch "brisk"): 200 to 225 words a minute over the whole told story, its waits counted, with short breaths between the lines.

The owner, 27 Dec 2026, about a film told at 150 words a minute: "it was still slow to me ... we should keep 200-225 and dial down on pauses". Its lines were spoken fast enough
(about 240 a minute with short breaths); the waiting between them made it slow. A reel he had brought as an example runs at 212 with no pause over 0.76 s. So waits go first, and the voice
is only hurried when that is not enough. It is a target, not a gate: nothing is sent back for it, a speed a person asked for stands, and a wait the story lives from stays."""
import batch_film as F

SLOWEST, FASTEST, AIM = 200, 225, 210     # words a minute from the first picture to the last word
FULL, BARE = 240, 260                     # and while somebody talks, with the breaths and without them: never hurried beyond either
USUAL, LEAST, MOST = 1.1, .9, 1.35                    # how far a voice is ever slowed or hurried
WAIT, REST = 3.0, 1.5                     # seconds: the one wait a told film lives from, and every other moment without words

TELL = (f"- The narrator tells it briskly: {SLOWEST} to {FASTEST} words a minute over the whole story, one line right after the other. So the story moves on with every line, and a line that only prepares the next one goes.\n"
        "- A moment without words is short, about a second. ONE wait in the film may be longer, two to three seconds: the one its joke or its feeling lives from. Choose it, and say in its \"show\" what happens in it.\n"
        "- After a step of the story the next one follows at once. What has to be understood is made plainer or shown sooner, not told slower. Only the ONE thing the film cannot be understood without still gets its pause and its room, as said above or below.\n"
        "- What the person this film is for asked for stands over these three points.\n")


def quiet(film):
    """A film with none or a handful of words lives from its pictures: its waits and its voice stay as they are."""
    return str((film.get("idea") or {}).get("words") or "").strip().lower() in ("none", "few")


def rates(beats, takes, read=False):
    """Words a minute over the told story (first picture to last word, waits counted) and while somebody talks. (0, 0) when nobody speaks."""
    said = [(len(b["say"].split()), t) for b, t in zip(beats, takes) if t is not None]
    if not said: return 0, 0
    words, sound = sum(w for w, _ in said), sum(len(t) for _, t in said) / F.RATE
    return 60 * words / story(beats, takes, read), 60 * words / (sound + len(said) * sum(F.BRISK))


def story(beats, takes, read=False):
    """Seconds from the first picture to the last word. read: written words get their time to be read, as in F.timed."""
    return max(b["say_at"] + len(t) / F.RATE - F.BREATH for b, t in zip(F.timed(beats, takes, read=read, brisk=True), takes) if t is not None)


def waits(film, beats):
    """The moments without words of a told film, shortened: the longest may take WAIT seconds, the others REST. Written words keep their time to be read.
    A script that was sent back may need a longer look at something: there every moment may take WAIT. One a person asked to change is left as it is, also when its readers send it back afterwards ("own_waits")."""
    if film.get("wish"): film["own_waits"] = 1
    if quiet(film) or film.get("own_waits") or not any((b.get("say") or "").strip() for b in beats): return
    rows = [b for b in beats if not (b.get("say") or "").strip() and not (b.get("written") or "").strip() and F.seconds(b) > REST]
    longest = max(rows, key=F.seconds, default=None)
    for b in rows: b["seconds"] = min(F.seconds(b), WAIT if b is longest or film.get("fixes") else REST)


def said_so(batch, film):
    """A person said how fast this film, or its run, is told. 1.1 is what every run starts with, so any other number in batch.json is somebody's choice; "speed_said" makes 1.1 itself one."""
    return bool(film.get("speed") or batch.cfg.get("speed_said") or batch.cfg.get("speed", USUAL) != USUAL)


def brief(batch, film):
    """What the script writer hears: the target (True), or neither the target nor the advice to go slower ("own"), because a person said how fast it is told."""
    return "own" if said_so(batch, film) else True


def told(batch, film, beats, takes, speak, draft=False):
    """The takes at the speed this film is told at. speak: speaks the same lines at another speed (a bought line is played faster, never bought again). draft: these takes are the free voice's, whatever voice was chosen.
    film["told_at"] is that speed. It is found once for a script and its voice and then kept, so a mended line never moves all the others."""
    if not batch.build.get("brisk"): return takes
    now = batch.speed(dict(film, told_at=None)); film["told_at"] = now
    if quiet(film) or said_so(batch, film) or "multilingual-v2" in str(batch.cfg.get("voice") or "") and not draft: return takes  # its words are few; a person said how fast; or a voice that would be bought a second time
    read = bool(getattr(batch, "up", None)); long = story(beats, takes, read) if any(t is not None for t in takes) else 0
    if not long: return takes
    if film.get("own_waits"): long -= sum(max(0, F.seconds(b) - REST) for b, t in list(zip(beats, takes))[:max(i for i, t in enumerate(takes) if t is not None)] if t is None)  # a longer look a person asked for never hurries the narrator
    said = [(len(b["say"].split()), t) for b, t in zip(beats, takes) if t is not None]; words = sum(w for w, _ in said); whole = 60 * words / long
    if SLOWEST <= whole <= FASTEST: return takes
    sound = sum(len(t) / F.RATE - F.BREATH for _, t in said)  # the breath after a line stays as long as it is, however fast the line is played
    at = lambda rate, rest: now * sound / room if (room := 60 * words / rate - rest) > 0 else MOST
    need = at(AIM, long - sound)
    if whole < SLOWEST: need = max(now, min(need, at(FULL, len(said) * (F.BREATH + sum(F.BRISK))), at(BARE, 0)))
    film["told_at"] = round(min(MOST, max(LEAST, need)), 2)
    return takes if film["told_at"] == now else speak(film["told_at"])
