"""The catalogue of looks: two sheets, and the user picks a look by its number.

The art style question has two steps. First the kind of look: drawn here with three.js, or bought as moving clips. Then the sheet of that kind, one picture, and the number.
  threejs: references/looks/threejs (23 looks; the same person, dog and table in each). A look is offered only when it is ready: it was seen moving on a finished film of ours.
           One that is not ready is greyed on the sheet the user sees, with the words NOT READY YET, and cannot be chosen.
  bought:  references/looks/bought (50 looks; the same woman, dog and punching bag in each, with the makers to try first). The pictures are stills: no look counts as tried
           until a clip of ours in it passed a blind viewer. An untried look carries a small mark on the sheet the user sees. Everything after the number goes as before: references/bought-looks.md.
Both sheets, their single pictures and their lists ship with the skill."""
import re
import sys
from pathlib import Path

import core

ROOT = Path(__file__).resolve().parents[1]
SHEETS = ROOT / "references/looks"
KINDS = {"threejs": "threejs-looks.json", "bought": "looks.json"}


def kind_of(word):
    """The sheet a word means: three.js is written in several ways."""
    low = str(word or "").strip().lower()
    return "threejs" if low in ("threejs", "three.js", "3js", "three") else low


def load(kind, root=None):
    """(the folder of a sheet, its list)."""
    core.check(kind in KINDS, f"There are two sheets of looks: {', '.join(KINDS)}")
    folder = Path(root or SHEETS) / kind
    return folder, core.read(folder / KINDS[kind])


def box(layout, n, count):
    """Where the tile of look number n + 1 sits on its sheet: left, top, width, height. A last row that is not full stands in the middle."""
    cols, (tw, th), gap, head = layout["cols"], layout["tile"], layout["gap"], layout["head"]
    in_row = min(cols, count - (n // cols) * cols)
    return gap + (n % cols) * (tw + gap) + (cols - in_row) * (tw + gap) // 2, head + (n // cols) * (th + gap), tw, th


def priced(best, films):
    """The makers a sheet names for a look that stand in our own table, each with what the order would cost there. A maker we have no price for is said so."""
    sys.path.insert(1, str(ROOT / "adapters"))
    import makers
    short = lambda name: re.sub(r"\s+(prime|preview|pro|max)$", "", name.lower()).strip()
    table, out, named = [r for r in makers.load() if r["kind"] == "clip"], [], set()
    for r in table:
        if short(r["name"]) in str(best).lower() and (r.get("usd_second") is not None or r.get("credits_10s")):
            out.append(f"{r['name']}: {makers.film_cost(r, films)}" + ("" if r.get("batch") else ", by hand-in only (the batch does not buy from this maker: its clips are made there and handed in as files)")); named.add(short(r["name"]))
    for word in (x.strip() for x in re.split(r",| or ", str(best)) if x.strip()):
        if not any(n in word.lower() for n in named) and "code" not in word.lower():
            out.append(f"{word}: no price in our table yet")
    return out


def offer(kind, out, films=1, root=None):
    """The sheet to show for one kind of look, and what stands on it by number. Marks what cannot be chosen (three.js) or was never tried (bought) on a copy in `out`; a sheet with nothing to mark is shown as it is."""
    core.check(Path(out).parent.is_dir(), f"There is no run folder {Path(out).parent.name}"); folder, doc = load(kind, root); rows = doc["looks"]; sheet = folder / doc["sheet"]
    core.check(sheet.is_file(), f"The sheet of looks is missing: {sheet}")
    marked = [r for r in rows if not (r.get("ready") if kind == "threejs" else r.get("tried"))]
    if marked:
        from PIL import Image, ImageDraw, ImageFont
        page = Image.open(sheet).convert("RGB"); draw = ImageDraw.Draw(page)
        def font(size):
            try: return ImageFont.truetype("arialbd.ttf", size)
            except OSError: return ImageFont.load_default()
        for r in marked:
            x, y, w, h = box(doc["layout"], r["number"] - 1, len(rows))
            if kind == "threejs":  # greyed out, with the reason in two words
                tile = page.crop((x, y, x + w, y + h)).convert("L").convert("RGB"); page.paste(Image.blend(tile, Image.new("RGB", (w, h), (17, 17, 19)), 0.62), (x, y))
                draw.rectangle((x + 40, y + h // 2 - 70, x + w - 40, y + h // 2 + 70), fill=(17, 17, 19), outline=(230, 230, 230), width=4)
                draw.text((x + w // 2, y + h // 2), "NOT READY YET", font=font(64), fill=(245, 245, 245), anchor="mm")
            else:  # a small mark, the picture stays
                draw.rectangle((x, y, x + 300, y + 54), fill=(17, 17, 19)); draw.text((x + 14, y + 27), "not tried yet", font=font(36), fill=(255, 205, 60), anchor="lm")
        Path(out).mkdir(parents=True, exist_ok=True); sheet = Path(out) / doc["sheet"]; page.save(sheet, quality=88)
    if kind == "threejs":
        listed = [dict(number=r["number"], name=r["name"], ready=bool(r.get("ready")), **({"know": r["know"]} if r.get("know") else {}), **({} if r.get("ready") else {"why_not": r.get("why_not") or "not yet seen moving on a finished film"})) for r in rows]
        say = ("Show this one picture and ask which look, by its number. " + (f"{len(marked)} of the {len(rows)} are greyed out: they are not ready and cannot be chosen (not_ready says why). " if marked else "All of them can be chosen. ")
               + "Tell the user what `know` says about the look they name. Then: look_sample.py RUN --pick threejs NUMBER --words \"their own words\". The grade (plain or high fidelity) is a question of its own and stays as it is")
    else:
        listed = [dict(number=r["number"], name=r["name"], trending=bool(r.get("trending")), what=r.get("note", ""), try_first=r.get("best", ""), cost=priced(r.get("best", ""), films), tried=bool(r.get("tried"))) for r in rows]
        say = ("Show this one picture and ask which look, by its number. TRENDING on a tile is a look that was working for small creators when the sheet was made. "
               + (f"{len(marked)} of the {len(rows)} carry the mark \"not tried yet\": no clip of ours in that look has passed a viewer, so it is a first try and may fail. " if marked else "")
               + "Say the makers and the cost with the look they name. Then: look_sample.py RUN --pick bought NUMBER, and go on as references/bought-looks.md says: a sample, the cost of the whole order, their yes")
    return dict(state="SHEET", kind=kind, picture=str(sheet), looks=listed, **({"not_ready": [dict(number=r["number"], name=r["name"], why=r.get("why_not") or "not yet seen moving on a finished film") for r in marked]} if kind == "threejs" and marked else {}), say=say)


def pick(folder, kind, number, words="", by="", films=1, root=None):
    """The user named a number. three.js: the look goes into the run's batch.json, so every film of the order is drawn in it. bought: says what the look is, who makes it and for how much; the choice itself is written as before."""
    core.check(Path(folder).is_dir(), f"There is no run folder {Path(folder).name}"); _, doc = load(kind, root); row = next((r for r in doc["looks"] if str(r["number"]) == str(number).strip()), None)
    core.check(row, f"The {kind} sheet has the numbers 1 to {len(doc['looks'])}")
    if kind == "bought":
        said = dict(number=row["number"], look=row["name"], what=row.get("note", ""), try_first=row.get("best", ""), cost=priced(row.get("best", ""), films), tried=bool(row.get("tried")), picture=str(Path(root or SHEETS) / kind / row["picture"]))
        if not row.get("tried"):  # the sheet is stills from a picture model: nothing on it is proven as a film
            return dict(state="NOT TRIED YET", **said, next="Nothing is written. No clip of ours in this look has passed a viewer, so it cannot be ordered yet: tell the user that, with the makers and costs above. "
                        "A first test clip of it costs money or credits and needs the owner's own word. What can be ordered today in a bought look are the five that are always offered (anime, hand-painted anime, realistic, ultra realistic, 3d glossy): "
                        "name the nearest one if the user wants to go on now, as references/bought-looks.md says")
        return dict(state="BOUGHT LOOK", **said, words_for_a_maker=row.get("style", ""),
                    next="Nothing is written yet. Go on as references/bought-looks.md says: runs/RUN/looks.json with this look for one sample picture (cost first), the cost of the whole order, the user's yes, then batch.json")
    core.check(row.get("ready"), f"Look {row['number']}, {row['name']}, is not ready: {row.get('why_not') or 'it was not yet seen moving on a finished film'}. It cannot be chosen. Tell the user, and ask for another number")
    core.check(str(words).strip(), 'Give the user\'s own words that chose it: --words "..."')
    card = Path(folder) / "batch.json"; have = core.read(card) if card.is_file() else {}; state = Path(folder) / "batch/state.json"
    made = sorted(k for k, f in ((core.read(state).get("films") or {}) if state.is_file() else {}).items() if f.get("seen") or f.get("state") == "done"); was = str((have.get("build") or {}).get("look3d") or "")
    core.check(not made or was == row["id"], f"Films of this run exist already ({', '.join(made[:6])}), drawn {('in the look ' + was) if was else 'as their setting was made'}. A run is drawn in one look. "
               "For another look start a new run whose order names this one under scout_from: nothing is searched or watched again")
    core.check(str(have.get("way") or "") != "clips", 'batch.json says "way": "clips", a bought look. A run is drawn in one look: take that out first if the user now wants three.js')
    before = str(have.get("art_style") or "").strip(); before = "" if before.startswith("three.js, look ") or before in str(words) else before  # what the user said at the first step (the grade, three.js) is theirs too: it stays behind the pick
    style = stamp(row) + str(words).strip() + (f" (said before: {before})" if before else "")
    doc_ = dict({k: v for k, v in have.items() if k != "art_style_by"}, art_style=style, build={**(have.get("build") or {}), "look3d": row["id"]}, **({"art_style_by": str(by).strip()} if str(by).strip() else {}))  # who chose is said anew with every pick
    core.switches(doc_); core.write_json(card, doc_, replace=True)
    return dict(state="CHOSEN", number=row["number"], look=row["name"], look3d=row["id"], wrote=str(card), **({"know": row["know"]} if row.get("know") else {}),
                next='Every film this run makes is drawn in it and the report names it. To take a look off again before any film exists, pick another number, or take "look3d" out of "build" and write "art_style" anew in the user\'s words. Ask the grade if it is not settled ("grade": "high" for high fidelity). Put the look into the brand\'s notes too: - batch: {..., "art_style": "...", "build": {"look3d": "' + row["id"] + '"}}')


def stamp(row):
    """How the art style of a run begins when a look of the three.js sheet was picked. The batch reads it back (scripts/batch_rules.py)."""
    return f"three.js, look {row['number']}: {row['name']}. "


def told(look3d):
    """One line for a report or a viewer: which look a film is drawn in. Empty for a film in the setting's own look."""
    row = core.DRAWN.get(str(look3d or ""))
    return f"look {row['number']} of the three.js sheet, {row['name']}" if row else str(look3d or "")
