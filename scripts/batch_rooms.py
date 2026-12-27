"""The switch "starter": a brand that has no setting of its own starts in a room that is drawn and tested already.

A ready room lies in rooms/<name>/ and knows no brand: stage.tsx, board.tsx, board.json (its list), shots-example.json, example.tsx, cues.json. Every folder there is offered,
so another place is added by adding a folder, never by changing this file. One line of its stage.tsx, `export const OWN`, says whose room it is.
A room that is chosen is copied among the brand's own settings (<name>-fine) with that line filled in: the brand's name, two colours, and the shape of the one thing it sells.
From then on it is a setting of this brand like any other: its films are played on it, its remarks are kept, it is mended by itself. The room in the skill is never touched.
Without the switch, for the plain grade, and for a brand that has a setting or characters of its own, nothing here is used.

  python -B -X utf8 scripts/batch_rooms.py NAME      after a change in rooms/NAME: writes its list (board.json) anew from its code"""
import json, os, re, shutil, sys, tempfile
from datetime import date
from pathlib import Path
from types import SimpleNamespace
import core, face, batch_film as F, batch_play as P

ROOMS = Path(__file__).resolve().parents[1] / "rooms"
FILES = ("stage.tsx", "board.tsx", "example.tsx", "cues.json", "shots-example.json")
FORMS = ("box", "tube", "bottle", "jar", "pouch", "can", "none")
LINE = re.compile(r"^(export const OWN\b[^=]*= )\{.*\};\r?$", re.M)
OWNER = "room.json"  # lies in the copy: which room it came from, and what was filled in

ASK = """A little place for short 3D cartoon videos is drawn already. It gets the colours and the name of one brand, and the one thing the brand sells, when a hand can hold it.

WHAT IS IN IT: {room}

THE BRAND
{brief}

Give:
- "word": the one plain word that says what the brand is and stands behind its name on a sign, 12 letters at most, or "" when the name says it already. Never a place, a promise or a price.
- "main": the brand's own colour, as #RRGGBB, when the facts name one; else a friendly colour that suits what it sells. Neither near white nor near black: it is worn, painted on the sign and on things as big as a piece of furniture.
- "second": a second colour that is told apart from the first at a glance. Large surfaces such as walls are painted in a pale tone of it.
- "form": the shape of what it sells: box, tube, bottle, jar, pouch or can when it is one of these and fits in a hand. Everything else is "none": an app, a place, a service, a thing of another shape. A wrong shape is worse than none.

Shape: {{"word":"","main":"#RRGGBB","second":"#RRGGBB","form":"none"}}"""


def offered(batch, worlds):
    """The ready rooms this order may be played in: only for a brand whose settings, if it has any, all came from here. One it built itself counts in every grade and in every state, and so do characters drawn for it."""
    if not batch.build["starter"] or not batch.fine or not ROOMS.is_dir() or batch.stages.name == "stages":  # (a name without one Latin letter or digit has no folder of its own)
        return []
    its = [w for w in batch.stages.iterdir() if (w / "stage.tsx").is_file() and "@v" not in w.name and "-before-" not in w.name] if batch.stages.is_dir() else []
    if any(not (w / OWNER).is_file() for w in [*worlds, *its]) or any((core.KIT / "brands" / batch.stages.name / "src").glob("*.tsx")):
        return []
    return [r for r in sorted(ROOMS.iterdir()) if P.ready(r) and (r / "stage.tsx").is_file() and not (batch.stages / copied(r)).exists()]


def foreign(where, brand):
    """A room copied in another name. "A&B" and "A B" share a folder, and a sign never carries the other's name. A hyphen, a full stop or an apostrophe typed another way is the same brand."""
    same = lambda x: re.sub(r"[^\w&+]", "", str(x)).casefold()
    return (where / OWNER).is_file() and same(core.read(where / OWNER)["own"]["name"]) != same(brand)


def copied(room):
    return room.name + "-fine"


def spread(c):
    return [int(c[i:i + 2], 16) for i in (1, 3, 5)]


def own(batch, got):
    """What stands in the room's own line. A colour that cannot be read or cannot be told from the other is put right, never a reason to stop."""
    hexed = lambda x, usual: str(x).strip().upper() if re.fullmatch(r"#[0-9a-fA-F]{6}", str(x or "").strip()) else usual
    main, second = hexed(got.get("main"), "#2E9E8F"), hexed(got.get("second"), "#F2B84B")
    light = sum(spread(main)) / 3
    if light > 215 or light < 40: main = "#2E9E8F"
    if sum(abs(a - b) for a, b in zip(spread(main), spread(second))) < 110: second = "#F2B84B" if sum(abs(a - b) for a, b in zip(spread(main), spread("#F2B84B"))) >= 110 else "#4F8FC0"
    word = " ".join(str(got.get("word") or "").split()); form = str(got.get("form") or "none").strip().lower()
    return dict(name=batch.brief["brand"], word=word if re.fullmatch(r"[^\W\d_]{2,12}", word) and word.lower() not in batch.brief["brand"].lower() else "", main=main, second=second, form=form if form in FORMS else "none")


def signed(stage, mine):
    """The room's code with its own line filled in."""
    new, n = LINE.subn(lambda m: m.group(1) + json.dumps(mine, ensure_ascii=False) + ";", stage)
    core.check(n == 1, "The ready room has no line `export const OWN`, or more than one")
    return new


def lesson(shots, mine, carries="product"):
    """The room's example shot list, without the product for a brand that sells nothing a hand can hold. carries: what the product is called in this room."""
    if mine["form"] != "none": return shots
    gone = {k for k, t in shots["things"].items() if t.get("is") == carries}
    beats = [dict(b, cam=[dict(c, see=[x for x in c["see"] if str(x).partition(".")[0] not in gone]) for c in b["cam"]], do=[s for s in b["do"] if s.get("who") not in gone]) for b in shots["beats"]]
    return dict(shots, things={k: t for k, t in shots["things"].items() if k not in gone}, beats=[dict(b, cam=[c for c in b["cam"] if c["see"]]) for b in beats])


def furnish(batch, room):
    """Copy a room among the brand's settings, in its name. Whole or not there: it is written beside its place and moved there when its list is read from the finished code. Returns its folder."""
    there = batch.stages / copied(room)
    def mine_too():
        core.check(not foreign(there, batch.brief["brand"]), "This room was copied in another brand's name a moment ago")
        return there
    if P.ready(there): return mine_too()
    keep = ("brand", "product_kind", "kind_words", "product_action", "recognition_asset", "brand_devices", "scene_colour", "category", "facts", "no_go"); kinds = core.read(room / "board.json")["kinds"]
    brief = dict({k: batch.brief[k] for k in keep if batch.brief.get(k)}, **({"the_brands_own_colours": known} if (known := face.palette(batch.brief)) else {}))
    mine = own(batch, batch.jobs.ask("starter room", room.name, ASK.format(room=", ".join(k.replace("_", " ") for k in kinds), brief=json.dumps(dict(sorted(brief.items(), key=lambda x: x[0] == "facts")), ensure_ascii=False, indent=1)[:9000]), []))  # nothing is demanded: `own` puts right what is missing
    part = batch.stages / f".room-{batch.root.name}-{room.name}@v0.part"  # (no list of settings shows an "@v", and core.clear takes away a ".part". One name per run: what a killed start left is taken away by the next)
    if part.exists(): core.clear(part)
    part.mkdir(parents=True)
    try:
        for name in FILES: shutil.copyfile(room / name, part / name)
        (part / "stage.tsx").write_text(signed((room / "stage.tsx").read_text(encoding="utf-8-sig"), mine), encoding="utf-8", newline="\n")
        core.write_json(part / "shots-example.json", lesson(core.read(room / "shots-example.json"), mine, next((k for k, x in kinds.items() if x.get("brand")), "product")), replace=True)
        vocab = P.listed(batch, part, f"room-{batch.root.name}-{room.name}")
        core.write_json(part / OWNER, dict(room=room.name, copied=str(date.today()), own=mine), replace=True)
        core.write_json(part / "board.json", vocab, replace=True)  # last: this file says the room is ready
        try:
            if not there.exists(): os.replace(part, there)
        except OSError:  # another run of this brand was quicker: then its copy stands
            if not P.ready(there): raise
        core.check(P.ready(there), f"There is a folder {there.name} without a board")
        return mine_too()
    finally:
        core.clear(part); F.studio.drop(F.studio.RUNTIME / "v3-local" / f"room-{batch.root.name}-{room.name}")


def main(name):
    """The list of a room of the skill, read from its code again."""
    room = ROOMS / name; core.check((room / "board.tsx").is_file(), f"There is no room {name}")
    with tempfile.TemporaryDirectory() as folder:
        core.write_json(Path(folder) / "brief.json", dict(brand="Your brand")); desk = Path(folder) / "desk"; desk.mkdir()
        for x in ("stage.tsx", "board.tsx"): shutil.copyfile(room / x, desk / x)
        try: vocab = P.listed(SimpleNamespace(root=Path(folder)), desk, f"room-list-{name}")
        finally: F.studio.drop(F.studio.RUNTIME / "v3-local" / f"room-list-{name}")
    core.write_json(room / "board.json", vocab, replace=True)
    return dict(state="ROOM LISTED", room=name, people_and_things=len(vocab["kinds"]))


if __name__ == "__main__":
    core.check(len(sys.argv) == 2, "Name one room of rooms/"); print(json.dumps(main(sys.argv[1]), indent=2))
