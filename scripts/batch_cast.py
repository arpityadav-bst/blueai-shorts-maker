"""What the one little world of a format must hold so that every story of an order can be shot in it (switch "cast_plan").

Before, a stage was built for its format's first story alone and every later story had to live with it: on 26 Dec 2026 a mother got her daughter's figure a
second time, parents looked no older than their son, and the other films' scripts could only be begun once that stage stood, two hours into the batch.
Now the list is written first, from all the stories of the format. Every script is written for it from the first minute, and the first film's writer builds
the stage for the whole list. A format with one film, or one whose stage is already kept, needs no list."""
import json, re
from concurrent.futures import ThreadPoolExecutor
import batch_jobs as J

GROWN = 20  # nobody in these films is a child: the youngest figure is a grown-up
PLAN = """These {n} short cartoon films are made for {brand} ({kind}). They are all shot in ONE little 3D world that is built once: the same figures, places and things serve every one of them. Their stories:

{stories}

The true things about {brand}:
{facts}

Write the list of what this world must hold so that every one of these stories can be shot in it.
- "people": everybody who appears in any story, one entry each, and as few figures as the stories allow: a kind of person that returns (a papa, a mummy, a grown daughter, a grown son, a friend) is ONE figure for all the stories it fits. Two people who meet in one story are never the same figure.
  For each: "id" (one short word in small letters, the name the figure is built under), "who" (what they are to the others), "age" in years, "look" (what tells them apart at one glance: hair and its colour, build, clothes and their colours).
  Everybody is a grown-up of at least {grown}. A parent is at least 22 years older than their child and looks a generation older: grey or white hair, an older face, other clothes. No two people look alike and no two wear the same colours.
- "animals": only those a story cannot be told without, with "id" and "what".
- "places": at most four, with "id" and "what": what is seen there and the time of day the stories need. A story that happens at {brand} happens in a real part of it, as the true things describe it.
- "things": only what a story cannot be told without, with "id" and "what".
- "serves": for each story's title, the ids of the people and animals it uses.

Shape: {{"people":[{{"id":"","who":"","age":0,"look":""}}],"animals":[{{"id":"","what":""}}],"places":[{{"id":"","what":""}}],"things":[{{"id":"","what":""}}],"serves":{{"a story's title":["ids"]}}}}"""
TOLD = """THE WORLD THESE VIDEOS WILL BE SHOT IN
One little 3D world is built once for the {n} films of this format, from this list:
{rows}
Tell your story with these people, under these names or as what they are to each other, in these places. Whoever is on the list looks as the list says in every film: their age, their hair, their clothes. The list was made from this format's stories; a story that came later is told with these people too. It may add small things made of a few shapes (a sign, a box, a cup, a bag). No other person and no other kind of creature, and never a human child."""
BRIEF = """
THE WORLD'S LIST. This stage is built once for {n} films of this format, and this is everything they need of it:
{rows}
Build ALL of it into stage.tsx, also what your own story never uses: every person as a figure of their own, exported under a name that begins with their id, at their age and as unlike the others as the list says (nobody may be taken for a child or a teenager, and a parent looks a generation older than their grown child), every animal, every place with its own light, every thing.
These are the other stories that will be shot here, so that you know what their people and places must be able to do:
{others}
"""


def slug(x):
    return re.sub("[^a-z0-9]+", "-", str(x or "").strip().lower()).strip("-")[:24]


def clean(got):
    """The list as it is kept: every row has an id, nobody is a child, nothing comes twice."""
    out, seen = {}, set()
    for part, keys in (("people", ("who", "look")), ("animals", ("what",)), ("places", ("what",)), ("things", ("what",))):
        rows = []
        for r in got.get(part) or []:
            key = slug(r.get("id")) if isinstance(r, dict) else ""
            if not key or key in seen:
                continue
            row = dict(id=key, **{k: str(r.get(k) or "").strip()[:300] for k in keys})
            if part == "people":
                try: age = int(float(r.get("age") or 0))
                except (TypeError, ValueError): age = 0
                row["age"] = max(GROWN, age)  # a list that names a child gets a grown-up in its place: the script writer is told the age
            seen.add(key); rows.append(row)
        out[part] = rows[:4] if part == "places" else rows[:12]
    serves = got.get("serves") if isinstance(got.get("serves"), dict) else {}
    out["serves"] = {str(t)[:120]: [slug(i) for i in ids if slug(i) in seen] for t, ids in serves.items() if isinstance(ids, list)}
    return out


def rows_of(cast):
    lines = [f"- {p['id']}: {p['who']}, {p['age']} years old. {p['look']}" for p in cast["people"]]
    lines += [f"- {a['id']} (animal): {a['what']}" for a in cast["animals"]]
    lines += [f"- place {p['id']}: {p['what']}" for p in cast["places"]] + [f"- thing {t['id']}: {t['what']}" for t in cast["things"]]
    return "\n".join(lines)


def of(batch, group):
    """The list of this format in this run, when the switch is on and one was written."""
    return (batch.s.get("casts") or {}).get(group) if batch.build["cast_plan"] else None


def plan(batch):
    """One list for each format that has several stories and no kept stage yet. A list that cannot be written costs nothing: that format is made as before."""
    groups = {}
    for film in batch.mine:
        if film["state"] == "script" and film.get("idea") and not batch.paint and not (batch.home(batch.cards[film["slot"]]) / "stage.tsx").is_file():
            groups.setdefault(film["group"], []).append(film)
    todo = [(g, films) for g, films in groups.items() if len(films) > 1 and g not in (batch.s.get("casts") or {})]
    if not batch.build["cast_plan"] or not todo or batch.stop:
        return
    def one(row):
        group, films = row
        try:
            stories = [{k: f["idea"][k] for k in ("title", "subject", "want", "known", "turn", "ending", "brand_job") if f["idea"].get(k)} for f in films]
            got = batch.jobs.ask("cast", group, PLAN.format(n=len(films), brand=batch.brief["brand"], kind=batch.brief.get("product_kind") or "product", grown=GROWN,
                                 stories=json.dumps(stories, ensure_ascii=False, indent=1), facts=json.dumps(J.facts_of(batch.brief), ensure_ascii=False, indent=1)), ["people", "places"])
            cast = clean(got)
            if not cast["people"] and not cast["animals"]:
                raise J.Fault("the list names nobody")
            with batch.lock:
                batch.s.setdefault("casts", {})[group] = cast; batch.save()
            batch.note("decisions.jsonl", film=group, about="the world of a format", decision=f"{len(cast['people'])} people, {len(cast['animals'])} animals, {len(cast['places'])} places for {len(films)} stories",
                       reason="Written from all the stories before any script: every script is written for this list at once, and the stage is built for all of it")
        except (J.Limit, J.Stop) as error:
            batch.fault(None, error)
        except Exception as error:
            batch.note("faults.jsonl", film=group, fault=f"The list of this format's world could not be written, so its stage is built from its first story as before: {type(error).__name__} {str(error)[-300:]}", trace="")
    with ThreadPoolExecutor(batch.lanes) as pool:
        list(pool.map(one, todo))


def told(batch, card):
    """What a script writer is told while the stage is not built yet. The same words for every story of the format, so the service keeps them between jobs."""
    cast = of(batch, card["group"])
    return TOLD.format(n=sum(c["group"] == card["group"] for c in batch.cards.values()), rows=rows_of(cast)) if cast else ""


def brief(batch, film):
    """What the writer of a format's first film is told: the stage is for everybody on the list, and what the other stories will do on it."""
    cast = of(batch, film["group"])
    if not cast:
        return ""
    others = []
    for f in batch.s["films"].values():
        if f["group"] == film["group"] and f is not film and f.get("idea"):
            shows = " / ".join(str(b.get("show") or "")[:160] for b in f.get("beats") or [])[:1400]
            others.append(f"- {f.get('title') or f['idea'].get('title')}: " + (shows or str(f["idea"].get("subject") or "")[:300]))
    return BRIEF.format(n=len(others) + 1, rows=rows_of(cast), others="\n".join(others) or "- (none yet)")


def missing(batch, film, desk):
    """The people and animals of the list that the first film's stage does not hold, by their ids. Written down: the other stories were written for them."""
    cast = of(batch, film["group"]); stage = desk / "stage.tsx"
    if not cast or not stage.is_file():
        return []
    code = re.sub("[^a-z0-9]+", "", stage.read_text(encoding="utf-8-sig").lower())
    gone = [r["id"] for r in cast["people"] + cast["animals"] if r["id"].replace("-", "") not in code]
    if gone:
        batch.note("faults.jsonl", film=film["slot"], fault=f"The stage was built without {len(gone)} of the world's list: {', '.join(gone)}. Stories written for them must make do, and the report says so", trace="")
    return gone
