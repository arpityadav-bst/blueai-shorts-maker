"""One thing a stranger said about a script or a film, as a record:

  text     the words, exactly as every maker and every report gets them
  said_by  how many strangers said it, None when nobody counted
  from_s, to_s  the seconds of the film it is about, None when it names none ("at start" is 0, "at end" the film's last second when its length is known)
  beat     the beat it names, else the one its first second lies in, None when neither is known
  sits_in  where the cause sits (figures, staging, caption, length, join): empty until something fills it

Runs made before 25 Dec 2026 hold plain strings: `record` reads one as a record. Whatever compares or prints a remark asks `text`, `starts` or `has`,
so an old string and a record are the same to it. Nothing here knows any brand, format or film."""
import re
import batch_clear as C

STAYED = " WHY IT STAYED: "
N = r"(?<![\d.:])(\d{1,3}(?:\.\d+)?)"
SPAN = re.compile(N + r"\s*s?\s*(?:to|or|and|-|\u2013)\s*(\d{1,3}(?:\.\d+)?)\s*s(?:ec|ecs|econds?)?\b", re.I)
POINT = re.compile(N + r"\s*s(?:ec|ecs|econds?)?\b", re.I)
ALONE = re.compile(r"(The viewer[,:]|Picture fault|The drawn place|" + C.PARTLY + ")")


def text(x):
    """The words of a remark, whether it is a record or an old plain string."""
    return str(x.get("text") or "") if isinstance(x, dict) else str(x)


def texts(rows):
    return [text(x) for x in rows or []]


def starts(x, heads):
    """Whether the remark begins like this. heads: one text or a tuple of them."""
    return text(x).startswith(heads)


def has(rows, line):
    """Whether exactly this line is among the remarks."""
    return line in texts(rows)


def seconds(said):
    """The first seconds a text names, as (from, to), or None."""
    span, point = SPAN.search(said), POINT.search(said)
    if span and span.start() <= point.start():
        a, z = sorted(map(float, span.groups()))
    elif point:
        a = z = float(point[1])
    else:
        return None
    first = re.search(r"\bfirst\s+$", said[:min(m.start() for m in (span, point) if m)], re.I)
    return (0.0 if first else a, z)


def place(said, long=None):
    """(from, to, beat) as the remark itself says it. What another reader advised ("Do: ...") and why it stayed are not about the place."""
    said = re.sub(r"(?<![\d:])([0-2]):([0-5]\d)\b(?!:\d|\s*[ap]\.?m)(\s*s(ec\w*)?\b)?", lambda m: f"{int(m[1]) * 60 + int(m[2])} s", said.split(STAYED)[0].split(". Do: ")[0])  # "0:06" is six seconds
    said, _, where = said.partition(". Where: ")
    named = re.search(r"\bbeats?\s+(\d{1,2})\b", where, re.I)
    at = re.search(r"\(at ((?:[^()]|\([^()]*\))*) s\)\s*$", said)
    span = seconds(where)
    if not span and at:
        span = seconds(at[1] + " s")
        if not span and re.search(r"\b(start|beginning)\b", at[1], re.I): span = (0.0, 0.0)
        elif not span and long and re.search(r"\bend\b", at[1], re.I): span = (float(long), float(long))
    if not span and not said.startswith((C.LOST, C.PARTLY)):  # those two quote the story's questions, never a second
        span = seconds(said)
    return (*(span or (None, None)), int(named[1]) if named else None)


def counted(said):
    """How many strangers stand behind the words, as far as the words tell."""
    many = re.match(re.escape(C.AGAIN) + r" \((\d+) of \d+ saw it\)", said)
    return int(many[1]) if many else 2 if said.startswith(C.AGAIN) else 1 if ALONE.match(said) else None


def record(x, beats=None, long=None, said_by=None):
    """A remark as a record. beats: the film's beats, to find the one its seconds lie in. What a record holds already is never read anew."""
    said, had = text(x), x if isinstance(x, dict) else {}
    a, z, beat = place(said, long)
    if beat is None and a is not None:
        beat = next((i for i, b in enumerate(beats or [], 1) if isinstance(b, dict) and b.get("start_s", 0) <= a < b.get("end_s", 0)), None)
    read = dict(text=said, said_by=said_by or counted(said), from_s=a, to_s=z, beat=beat, sits_in="")
    return {**read, **{k: v for k, v in had.items() if v is not None and v != ""}}


def records(rows, beats=None, long=None):
    return [record(x, beats, long) for x in rows or []]


def more(x, words):
    """The same remark with words added behind it. Its place, its count and its cause stay."""
    one = record(x)
    return {**one, "text": one["text"] + words}
