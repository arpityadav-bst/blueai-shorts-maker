"""Everything that was already made for a brand, as a short map the idea writers can really read (reader `digest`).

The team's list of one brand runs to hundreds of lines, and a writer was shown only the last forty. One reading job groups them by kind and subject,
in sixty lines at most. It is kept in state/digests/BRAND.md with a mark of the rows it was made from, and written again only when those rows change.
The picker keeps its own word match over every single row: this map helps the writer, it is no proof that something is new."""
import hashlib, re, threading
import core, batch_jobs as J, batch_past

LINES, FEW = 60, 40  # as long as the map may be; up to this many rows a writer reads them all, as before
LOCK = threading.Lock()

ASK = """Below is every short video that was already made for one brand, {count} of them, one in each line. People who invent the next ones need to see at a glance what exists, so that nobody writes it a second time.

{rows}

Write a map of them:
- Group them by what the viewer gets: the kind of video and its subject ("a friend who always cancels", "a price compared", "one animal that wants something"). Not by when they were made or by their ids.
- One line for each group: what it is, how many there are, then the subjects, turns and endings that were used, in a few words each. Name every subject that stands in the rows above: a subject you leave out will be made again.
- The largest groups first. At most {lines} lines, each no longer than 40 words. A single video that fits nowhere shares a line with others like it at the end.
- Only what stands in the rows. No advice, no judgment.

Shape: {{"lines":["one line for each group"]}}"""


def home(brand):
    return core.HOME / "state/digests" / (batch_past.mark(brand) + ".md")


def marked(rows):
    return hashlib.sha256("\n".join(rows).encode("utf-8")).hexdigest()


def kept(brand, rows):
    """The map on disk, when it was made from exactly these rows."""
    path = home(brand)
    if not path.is_file(): return None
    first, _, rest = path.read_text(encoding="utf-8").partition("\n")
    return [x[2:] for x in rest.splitlines() if x.startswith("- ")] or None if marked(rows) in first else None


def lines(brand, past, jobs, tell=lambda why: None):
    """What the idea writers are shown in place of the tail of the list, or None when there is so little that the list itself is better.
    What the other parts of the same order chose, and the run's own list of used ideas, stand beside the map word for word."""
    made = batch_past.team(brand) + batch_past.own(brand)
    if len(made) <= FEW: return None
    have = set(made); beside = [x for x in past if x not in have][-FEW:]
    with LOCK:  # several formats ask at the same moment: one job is enough
        found = kept(brand, made)
        if not found:
            try: got = jobs.ask("digest", brand, ASK.format(count=len(made), rows="\n".join("- " + x[:330] for x in made), lines=LINES), ["lines"])
            except (J.Limit, J.Stop): raise
            except J.Fault as error: tell(f"the map of what exists could not be made, the writers see the newest {FEW} rows: {str(error)[-160:]}"); return None
            found = [re.sub(r"\s+", " ", str(x)).strip(" -")[:400] for x in got["lines"] if str(x).strip()][:LINES] if isinstance(got["lines"], list) else []
            if not found: tell("the map of what exists came back empty, the writers see the newest rows"); return None
            path = home(brand); path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"<!-- {len(made)} videos, rows {marked(made)} -->\n# What was already made for {brand}\n\n" + "\n".join("- " + x for x in found) + "\n", encoding="utf-8", newline="")
    return [f"Already made, a group of videos: {x}" for x in found] + beside
