"""A story is held against the world it will be shot in, before anything is spoken or drawn (the switch "cast_check").

26 Dec 2026: the slow films were the ones whose stories needed a cast their world did not have. Five of twelve stored first drawings built whole casts from
blocks (a man, a pup and a giant in a world that has a woman and a duck): 300 to 700 blocks, a first shot list of ten to twelve minutes where a light one
takes three and a half. The story writers are told to use the world's own figures and nobody checked it. This reader is the second net, behind the picker:
it is asked at every reading of a script, so the record always says what the world still lacks; its remark is advice like any other reader's and is made
once, at the story's first reading. It is about minutes, not about looks: a film built from blocks has won a blind pair. On no film yet, and not yet
counted on stored scripts (build/speed-work/plan-review-3.md, finding 4)."""
import json

import batch_jobs as J, batch_play as P

LACKS = "The world this film is shot in cannot play it as written"
ROLE = "world fit"  # not "cast": that job plans the cast of a stage that is not built yet (batch_cast.py)
ASK = """Short cartoon videos are shot in a 3D world that is already built. This is everything that world has:

{world}

Below are scripts that will be shot in it, each as the pictures it needs. For each script, name what its pictures need and this world cannot give.

Be generous, a world plays more than its list says: a figure of the world plays any person or animal of its kind, whatever the story calls them (a woman plays a guest, a mother, a boss), in the poses, moods and clothes listed for it; a thing of the world stands for a thing like it (a cup for a glass, a box for a parcel). Light, weather, the time of day, sounds, music, written words, the brand's name on a sign, and anything a real photo or real clip shows are never missing.

Missing is only: a KIND of figure the world has none of and the story cannot do without (a man where there are only women, a dog where there is only a duck, a crowd where there are two figures, a giant, a monster), and a thing with a shape of its own that the story turns on and nothing listed could stand for.

{rows}

Shape: {{"scripts":{{"id":{{"new_characters":["each figure the world cannot play, in a few words"],"new_things":["each thing it lacks and the story turns on, in a few words"]}}}}}}. Both lists are empty when the world can play all of it. Every script gets an answer."""


def due(batch, film):
    """Only a film that will be played in a world that is built: the first film of a format builds its world for its own story."""
    return bool(batch.build.get("cast_check")) and not batch.paint and P.ready(batch.home(batch.cards[film["slot"]]))


def asked(batch, films):
    """{slot: what its world lacks for this script}, asked once for the scripts of each world. When nobody answers there is no verdict: the script goes on as it did before this check."""
    out, by = {}, {}
    for f in films:
        if due(batch, f):
            by.setdefault(batch.world(batch.cards[f["slot"]]), []).append(f)
    for world, some in by.items():
        if not str(world or "").strip():
            continue
        rows = [dict(id=f["slot"], pictures=[str(b.get("show") or "") for b in f["beats"]]) for f in some]
        try:
            out.update(batch.jobs.every(ROLE, rows, lambda left: ASK.format(world=world, rows=json.dumps(left, ensure_ascii=False, indent=1)), kind="reader", blind=True))
        except (J.Limit, J.Stop):
            raise
        except Exception as error:  # a check that did not come is never worth a script
            batch.note("faults.jsonl", film=",".join(f["slot"] for f in some), fault=f"Nobody could say whether the world can play these stories, so they go on unchecked: {type(error).__name__} {str(error)[-300:]}", trace="")
    return out


def names(said, key):
    got = said.get(key) if isinstance(said, dict) else None
    return [" ".join(str(x).split())[:80] for x in (got if isinstance(got, list) else []) if str(x).strip()][:6]


def found(film, said):
    """The remark for the script's writer, or nothing. One new simple thing is allowed, as the writers are told; a new kind of figure is not.
    `lacks` on the film is what the last reader who answered said, at any reading: without an answer it stays. The remark is made at the first reading only."""
    if not isinstance(said, dict) or not all(isinstance(said.get(k), list) for k in ("new_characters", "new_things")):
        return []  # an answer nobody can read is no answer: what was known stays
    who, what = names(said, "new_characters"), names(said, "new_things")
    if not who and len(what) < 2:
        film.pop("lacks", None); return []
    film["lacks"] = who + what
    if film.get("fixes") or film.get("reads"):
        return []  # said once, at the story's very first reading: never into a script its owner changed afterwards (a change of words sets `fixes` back to 0), never a second time
    return [f"{LACKS}. It lacks: {'; '.join(who + what)}. Whatever it lacks has to be built from plain blocks inside this one film, which makes the film slow to stage. "
            "Where the idea lives without it, tell it with who and what the world has, as listed under THE WORLD THESE VIDEOS ARE SHOT IN, with one new simple thing at most. "
            "Never at the cost of what carries the film: where the story turns on the missing figure, keep it and say so."]
