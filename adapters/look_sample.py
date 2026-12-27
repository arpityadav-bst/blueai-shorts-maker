"""One small sample picture of each look this skill cannot draw, so the user can choose a look by eye and by cost.

  python -B -X utf8 adapters/look_sample.py RUN           says what it would make and what that costs. Makes nothing.
  python -B -X utf8 adapters/look_sample.py RUN --make    makes them. Run this only after the user said yes to the cost.
  python -B -X utf8 adapters/look_sample.py RUN --passed "anime::what the blind viewer said"   the viewer's verdict on a picture that passed.
  python -B -X utf8 adapters/look_sample.py RUN --sheet   one sheet of every look side by side, the bought looks that are always offered too (anime, hand-painted anime, realistic, ultra realistic,
                                                           3d glossy: with "no sample yet" until a picture passed): the two 3D grades this skill draws (one frame each, taken from this
                                                           brand's own films, or from another film made on this computer when it has none yet) and the pictures a blind
                                                           viewer passed, each with its maker and cost. Works without looks.json when only the drawn looks are shown.
  python -B -X utf8 adapters/look_sample.py RUN --catalogue threejs    the second step, after the user chose three.js: the sheet of the looks drawn here, one picture, to pick by number.
  python -B -X utf8 adapters/look_sample.py RUN --catalogue bought     the second step, after the user chose a bought look: the sheet of the bought looks with their makers and costs.
  python -B -X utf8 adapters/look_sample.py RUN --pick threejs 12 --words "their own words"    writes the look of that number into batch.json (--by "who chose, and the words that handed the choice over" when it was not the user). Refuses a look that is not ready.
  python -B -X utf8 adapters/look_sample.py RUN --pick bought 31       says what that look is, who makes it and for how much. Writes nothing: the rest goes as references/bought-looks.md says.
  python -B -X utf8 adapters/look_sample.py RUN --make --only anime    makes that one again after the blind viewer refused it.
                                                           A new try costs the same again: count it into the cost you tell the user.
                                                           Two tries a look, never more. Refused twice: delete it and tell the user it could not be shown.

You write runs/RUN/looks.json first: the same character and the same moment for every look, so only the look differs.

  {"character": "who is in the picture, in plain words: age, build, clothes, mood (adults only)",
   "scene": "where they are and what is happening, one moment of the recommended format",
   "looks": ["real footage", "anime"],
   "cost_yes": "the user's own words agreeing to the cost (needed for --make)"}

"looks" are the looks the scout saw working that this skill does not draw (looks_seen_working in .work/advice.json),
plus any look the user named themselves. 3D plain and 3D high fidelity are drawn by the skill and need no sample here.
Writes runs/RUN/looks/LOOK.jpg and runs/RUN/looks/index.json (what was asked, the model, the cost).
It needs a fal.ai key: FAL_KEY in the environment, or "fal_env" in settings.json naming a file that holds FAL_KEY=...
A picture goes to a blind viewer before the user sees it (SKILL.md, Looks).
"""
import json, os, re, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import core
# The cheapest model that gives clean faces and hands is the default. The very cheap one melts faces: it is only for looks without people.
MODELS = {"good": ("fal-ai/nano-banana", 0.0398, dict(aspect_ratio="9:16", output_format="jpeg")),          # US dollars a picture, read from fal.ai on 23 Dec 2026
          "cheap": ("fal-ai/flux/schnell", 0.003, dict(image_size=dict(width=576, height=1024), num_inference_steps=4, enable_safety_checker=True))}
# Studios, films and known characters: a maker is told a look in plain words, never by one of these. No list is whole, so the page says it too.
NAMED = re.compile(r"\b(ghibli|miyazaki|shinkai|kyoto animation|mappa|pixar|disney|dreamworks|illumination|aardman|marvel|wes anderson|spirited away|totoro|your name\.|spider-?man|batman|minions?|doraemon|pok[eé]mon|pikachu|naruto|dragon ?ball|one piece|frozen(?= style)|toy story|chhota bheem|motu patlu)\b", re.I)
STYLE = {
    "hand-painted anime": ("a frame from a hand-painted animated feature film: soft gouache and watercolour backgrounds full of leaves and clouds, warm gentle light, simple rounded faces drawn with a thin quiet line, "
                           "muted natural colours, small everyday details drawn with care"),
    "realistic": "a frame from a well shot film with real grown-up people, natural light, real skin and cloth, a real place, true colours, nothing polished",
    "ultra realistic": ("a frame from a high-end cinema film: real grown-up people, every pore, thread and drop of water sharp, a large camera sensor with a shallow depth of field, "
                        "carefully placed natural light, rich but true colours"),
    "real footage": "a frame from a phone video of real people, natural daylight, handheld, candid, slightly imperfect, true colours",
    "photos": "a real photograph, natural light, candid, true colours",
    "anime": ("a frame from a big-budget modern anime feature film: hand drawn cel animation, clean confident line art, rich cel shading with two shadow steps, dramatic cinematic light with rim light and glow, "
              "very expressive exaggerated anime faces with large lively eyes, anime hair drawn in sharp clumps with highlight shapes, a detailed painted background with depth, saturated colour"),
    "2d flat": "a flat 2D cartoon frame for grown-ups, thick clean outlines, flat bright colours, simple shapes, every figure a tall grown adult",
    "3d glossy": "a frame from a big-studio 3D animated family film, big expressive eyes, soft skin, detailed cloth and hair, warm cinematic light",
    "screen recording": "a phone screen recording, a clean app screen held in a hand",
}
NEVER = "Every person is a grown adult of adult height, nobody under 18. Simple relaxed hands. No text, no letters, no logos, no watermark, no brand names. Vertical picture."


def key():
    found = os.environ.get("FAL_KEY", "").strip()
    settings = ROOT / "settings.json"
    if not found and settings.is_file():
        env = json.loads(settings.read_text(encoding="utf-8-sig")).get("fal_env")
        env = (ROOT / env) if env and not Path(env).is_absolute() else env  # a relative path counts from this skill's folder
        if env and Path(env).is_file():
            for line in Path(env).read_text(encoding="utf-8-sig").splitlines():
                if line.strip().startswith("FAL_KEY="):
                    found = line.split("=", 1)[1].strip().strip('"').strip("'")
    return found


def plan(folder):
    card = folder / "looks.json"
    if not card.is_file():
        raise ValueError("Write runs/RUN/looks.json first: character, scene, looks (see the top of adapters/look_sample.py)")
    doc = json.loads(card.read_text(encoding="utf-8-sig"))
    for need in ("character", "scene"):
        if not str(doc.get(need, "")).strip():
            raise ValueError(f"looks.json needs {need}")
    named = NAMED.search(f"{doc['character']} {doc['scene']}")
    if named:
        raise ValueError(f"looks.json names {named[0]}. Say it in plain words: a maker is never told a studio, a film or a known character")
    looks = doc.get("looks") or []
    wrong = [x for x in looks if not isinstance(x, str) or x not in STYLE] if isinstance(looks, list) else [looks]
    if not looks or wrong:
        raise ValueError("looks.json: looks is a list from " + ", ".join(STYLE) + (". Not: " + ", ".join(map(str, wrong)) if wrong else ""))
    return doc, {look: f"{STYLE[look]}. {doc['character'].strip()} {doc['scene'].strip()} {NEVER}" for look in looks}


def picture(prompt, secret, model, more):
    body = json.dumps(dict(prompt=prompt, num_images=1, **more)).encode("utf-8")
    ask = urllib.request.Request("https://fal.run/" + model, data=body, headers={"Authorization": "Key " + secret, "Content-Type": "application/json"})
    with urllib.request.urlopen(ask, timeout=120) as answer:
        found = json.loads(answer.read().decode("utf-8"))
    if any(found.get("has_nsfw_concepts") or []):
        raise ValueError("the maker's own safety check refused this picture")
    with urllib.request.urlopen(found["images"][0]["url"], timeout=120) as data:
        return data.read()


def drawn(folder):
    """One frame of each grade this skill draws itself (plain 3D, high fidelity 3D), so the first step of the art style question is asked with pictures and not in words. The looks of three.js have a sheet of their own (scripts/look_pick.py).
    Taken from this brand's own films when it has some, else from any film made on this computer, and the sheet says which."""
    import subprocess
    def brand_of(run):
        for name in ("brief.json", "order.json"):
            if (run / name).is_file():
                return str(json.loads((run / name).read_text(encoding="utf-8")).get("brand") or "")
        return ""
    mine, found = brand_of(folder).strip().lower(), {}
    for state in sorted(ROOT.glob("runs/*/batch/state.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        run = state.parents[1]
        doc = json.loads(state.read_text(encoding="utf-8"))
        look = "3d high fidelity" if str(doc.get("grade") or "").lower() in ("high", "fine") else "3d plain"
        film = next((run / "films" / (k + ".mp4") for k, f in doc.get("films", {}).items() if f.get("state") == "done" and f.get("way") != "clips" and not (f.get("dress") or {}).get("look3d") and (run / "films" / (k + ".mp4")).is_file()), None)  # a film from bought clips, or one drawn in a look of the sheet, does not show a grade
        own = bool(mine) and brand_of(run).strip().lower() == mine
        if film and (look not in found or own and not found[look][1]):
            found[look] = (film, own, brand_of(run))
    (folder / "looks").mkdir(parents=True, exist_ok=True)
    out = {}
    for look, (film, own, whose) in found.items():
        target = folder / "looks" / (look.replace(" ", "-") + ".jpg")
        length = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(film)], capture_output=True, text=True).stdout.strip()
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{float(length or 10) * .4:.2f}", "-i", str(film), "-frames:v", "1", "-q:v", "3", str(target)], capture_output=True)
        if target.is_file():
            out[look + (" (this brand's own film)" if own else f" (a film for {whose}, to show the grade)")] = str(target)
    own = sorted((ROOT / "state/looks").glob("high-*.jpg"), key=lambda p: int(p.stem.rpartition("-")[2]))
    if own and not any(k.startswith("3d high fidelity") for k in out):  # no film was made here yet: the example scene the setup drew
        target = folder / "looks" / "3d-high-fidelity.jpg"; target.write_bytes(own[-1].read_bytes()); out["3d high fidelity (the example scene of the setup, to show the grade)"] = str(target)
    return out


def sheet(out, made, model, price, extra, standing=()):
    """One picture of all the looks side by side, each with its look, its maker and its cost underneath, so they are compared at a glance."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return None
    rows = [(name, Path(path), "made here in code, no extra cost") for name, path in (extra or {}).items() if Path(path).is_file()]
    rows += [(look, Path(path), f"{model.split('/', 1)[1]} on fal.ai, {price * 100:.1f} US cents a picture; a film in this look is about 11 moving clips, priced by adapters/fal_media.py") for look, path in made.items() if Path(path).is_file()]
    always = {r["look"]: r for r in standing}
    rows = [(look, path, f"{always[look]['seen']}. {always[look]['maker']}" if look in always and "no extra cost" not in line else line) for look, path, line in rows]
    rows += [(look, None, f"{r['seen']}. {r['maker']}") for look, r in always.items() if look not in made]
    if not rows:
        return None
    w, h, band = 432, 768, 96
    page = Image.new("RGB", (w * len(rows), h + band), "white")
    draw = ImageDraw.Draw(page)
    try:
        big, small = ImageFont.truetype("arial.ttf", 26), ImageFont.truetype("arial.ttf", 15)
    except OSError:
        big = small = ImageFont.load_default()
    for i, (name, path, line) in enumerate(rows):
        if " (" in name:  # the look is the heading, where the frame comes from goes into the small print
            name, _, note = name.partition(" ("); line = note.rstrip(")") + ". " + line[0].upper() + line[1:]
        if path:
            shot = Image.open(path).convert("RGB"); shot.thumbnail((w, h))
        else:
            shot = Image.new("RGB", (w - 24, h - 24), "#dfe3e6"); ImageDraw.Draw(shot).text((w // 2 - 100, h // 2 - 20), "no sample yet", fill="#5a6670", font=big)
        page.paste(shot, (i * w + (w - shot.width) // 2, (h - shot.height) // 2))
        draw.text((i * w + 12, h + 10), name, fill="black", font=big)
        words, line1 = line.split(), ""
        while words and len(line1) + len(words[0]) < 52:
            line1 += words.pop(0) + " "
        draw.text((i * w + 12, h + 46), line1.strip(), fill="black", font=small)
        draw.text((i * w + 12, h + 66), " ".join(words), fill="black", font=small)
    target = out / "sheet.jpg"
    page.save(target, quality=88)
    return str(target)


def main(args):
    make = "--make" in args
    grade = "cheap" if "--cheap" in args else "good"
    MODEL, PER_PICTURE, more = MODELS[grade]
    only = args[args.index("--only") + 1] if "--only" in args and args.index("--only") + 1 < len(args) else None
    if "--only" in args and not only:
        print(json.dumps(dict(status="HOLD", reason="--only needs the look to make again"), ensure_ascii=False))
        return 1
    passed = args[args.index("--passed") + 1] if "--passed" in args and args.index("--passed") + 1 < len(args) else None
    word = lambda flag, n=1: args[args.index(flag) + n] if flag in args and args.index(flag) + n < len(args) and not args[args.index(flag) + n].startswith("--") else None
    taken = {args.index(flag) + n for flag, most in (("--catalogue", 1), ("--pick", 2), ("--words", 1), ("--by", 1), ("--only", 1), ("--passed", 1)) if flag in args for n in range(1, most + 1)}  # the places of the words that belong to a flag
    names = [a for i, a in enumerate(args) if not a.startswith("--") and i not in taken]
    if len(names) != 1 or ("--catalogue" in args and "--pick" in args):
        print(__doc__)
        return 2
    folder = ROOT / "runs" / names[0]
    if "--catalogue" in args or "--pick" in args:  # the second step of the question: the sheet of one kind of look, and the number the user named
        import look_pick, look_ways
        try:
            films = look_ways.of_run(folder)[0]
            if "--catalogue" in args:
                got = look_pick.offer(look_pick.kind_of(word("--catalogue")), folder / "looks", films)
            else:
                got = look_pick.pick(folder, look_pick.kind_of(word("--pick")), word("--pick", 2), word("--words") or "", word("--by") or "", films)
        except ValueError as why:
            print(json.dumps(dict(status="HOLD", reason=str(why)), ensure_ascii=False))
            return 1
        print(json.dumps(got, ensure_ascii=False, indent=1))
        return 0
    try:
        doc, prompts = plan(folder)
    except ValueError as why:
        if "--sheet" not in args:
            print(json.dumps(dict(status="HOLD", reason=str(why)), ensure_ascii=False))
            return 1
        doc, prompts = {}, {}  # a sheet of the looks drawn here needs no looks.json: that file is only for the looks fal would make
    if "--passed" in args:  # the blind viewer's verdict on one picture, in the viewer's words
        look, _, words = (args[args.index("--passed") + 1] if args.index("--passed") + 1 < len(args) else "").partition("::")
        index = folder / "looks" / "index.json"
        done = json.loads(index.read_text(encoding="utf-8")) if index.is_file() else {}
        if look not in done.get("made", {}) or len(words.split()) < 3:
            print(json.dumps(dict(status="HOLD", reason='--passed "LOOK::what the blind viewer said", for a picture that was made'), ensure_ascii=False))
            return 1
        done.setdefault("viewer", {})[look] = words.strip()
        index.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps(dict(status="NOTED", look=look), ensure_ascii=False))
        return 0
    if "--sheet" in args:  # after the blind viewer: one sheet of the pictures that are still there, plus the frames made here that looks.json names under "frames"
        index = folder / "looks" / "index.json"
        done = json.loads(index.read_text(encoding="utf-8")) if index.is_file() else {}
        seen = done.get("viewer", {})
        kept = {look: path for look, path in done.get("made", {}).items() if Path(path).is_file() and str(seen.get(look, "")).strip()}  # only what a blind viewer passed
        own = {**drawn(folder), **(doc.get("frames") or {})}
        import look_ways
        films, formats, looks = look_ways.of_run(folder); always = look_ways.standing(films, formats, looks, kept)
        if not kept and not own and not always:
            print(json.dumps(dict(status="HOLD", reason='No film has been made on this computer yet, so the two 3D grades can only be told in words (SKILL.md, Looks). And no picture has a blind viewer\'s verdict yet. After the viewer looked: --passed "LOOK::what the viewer said" for each one that passed, and delete the others'), ensure_ascii=False))
            return 1
        where = sheet(folder / "looks", kept, next(iter(done.get("made_with", {}).values()), MODEL), MODELS["good"][1] if "nano" in str(done.get("made_with", {})) else PER_PICTURE, own, always)
        print(json.dumps(dict(status="SHEET" if where else "HOLD", sheet=where, shows=list(own) + list(kept), always_offered=always, say="Send this sheet with the first step of the art style question: three.js (drawn here, in the grade plain or high fidelity) or a bought look. Three.js is the default and always there. Then show the sheet of the kind they chose: --catalogue threejs or --catalogue bought. A look without a sample is offered in words, and so are the makers under by_hand"), ensure_ascii=False))
        return 0 if where else 1
    if only:
        if only not in prompts:
            print(json.dumps(dict(status="HOLD", reason=f"--only {only}: not one of the looks in looks.json ({', '.join(prompts)})"), ensure_ascii=False))
            return 1
        prompts = {only: prompts[only]}
    cost = round(PER_PICTURE * len(prompts), 3)
    said = dict(pictures=list(prompts), model=MODEL, cost_usd=cost, cost_words=f"{len(prompts)} picture{'s' if len(prompts) != 1 else ''} on {MODEL}, {PER_PICTURE * 100:.1f} US cents each, about {cost * 100:.0f} US cents in all on fal.ai")
    if not make:
        print(json.dumps(dict(status="PRICE", **said, next="Tell the user this cost. On their yes run it again with --make"), ensure_ascii=False, indent=1))
        return 0
    if not core.agrees(doc.get("cost_yes") or ""):
        print(json.dumps(dict(status="HOLD", reason='looks.json needs "cost_yes": the user\'s own words agreeing to the cost. Nothing was made and nothing was spent', **said), ensure_ascii=False))
        return 1
    out, index = folder / "looks", folder / "looks" / "index.json"
    before = json.loads(index.read_text(encoding="utf-8")) if index.is_file() else {}
    spent = [look for look in prompts if before.get("tries", {}).get(f"{look} @ {MODEL}", 0) >= 2]
    if spent:
        print(json.dumps(dict(status="HOLD", reason="Already tried twice: " + ", ".join(spent) + ". Tell the user this look could not be shown"), ensure_ascii=False))
        return 1
    secret = key()
    if not secret:
        print(json.dumps(dict(status="HOLD", reason='No fal.ai key on this computer. Put FAL_KEY in the environment, or "fal_env" in settings.json naming the file that holds it. Nothing was made and nothing was spent'), ensure_ascii=False))
        return 1
    out.mkdir(exist_ok=True)
    made, failed, tries = {}, {}, dict(before.get("tries", {}))
    for look, prompt in prompts.items():
        tries[f"{look} @ {MODEL}"] = tries.get(f"{look} @ {MODEL}", 0) + 1
        try:
            path = out / (look.replace(" ", "-") + ".jpg")
            path.write_bytes(picture(prompt, secret, MODEL, more))
            made[look] = str(path)
        except Exception as why:  # one refused or failed picture does not stop the others
            failed[look] = f"{type(why).__name__}: {str(why)[:200]}"
    total = round(before.get("spent_usd", 0) + PER_PICTURE * len(prompts), 4)  # a refused picture is counted as paid for: never understate what was spent
    index.write_text(json.dumps(dict(asked=dict(character=doc["character"], scene=doc["scene"]), cost_yes=doc["cost_yes"], model=MODEL, made={**before.get("made", {}), **made},
                                     made_with={**before.get("made_with", {}), **{look: MODEL for look in made}}, failed=failed, tries=tries, spent_usd=total), ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(dict(status="MADE" if made else "HOLD", made=made, failed=failed, model=MODEL, spent_usd_this_call=round(PER_PICTURE * len(prompts), 4), spent_usd_in_all=total,
                          next="Each picture goes to a blind viewer first (SKILL.md, Looks). Delete what it refuses, then run this again with --sheet and show the user that one sheet: every look side by side with its maker and cost"), ensure_ascii=False, indent=1))
    return 0 if made else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
