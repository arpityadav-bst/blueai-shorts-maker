"""The brand's own face, kept from order to order: one machine line in its standing notes (private, state/brand-notes/BRAND.md):
  - face: {"look": "high toon", "style": "the user's words", "palette": ["#1FA86B"], "people": "BRAND/SETTING/people.json", "voice": "am_puck", "closing_sound": "harp"}
The first finished order that was no test writes it. Later orders read it and say when a request goes against it. The user may change it at any time.

  python -B -X utf8 scripts/shorts.py sheet RUN      one page about the brand from what is already decided, runs/RUN/sheet.html"""
import base64, html, json, re
from datetime import date
from pathlib import Path
import core, first_set

HEX = re.compile(r"#[0-9a-fA-F]{6}")


def of(brand):
    import order
    return order.noted(brand, "face")


def palette(brief):
    """Up to four colours of the brand: what its face says, else the colours of its brief."""
    said = of(brief.get("brand", "")).get("palette") or [c.get("hex") for c in ((brief.get("identity") or {}).get("colours") or []) if isinstance(c, dict)]
    return [str(c).upper() for c in said if HEX.fullmatch(str(c or ""))][:4]


def handed(brief):
    """What whoever draws is told about the brand's colours."""
    colours = palette(brief)
    return dict(brand_colours=dict(hex=colours, use="For what the people of the story hold and wear, and for the brand's own things. Everything else keeps the colours of the setting. Never the whole picture in them")) if colours else {}


def notes_file(brand):
    slug = re.sub("[^a-z0-9]+", "-", str(brand).lower()).strip("-"); folder = core.HOME / "state/brand-notes"
    mine = [p for p in folder.glob("*.md") if p.stem != "_all" and (slug == p.stem or slug.startswith(p.stem + "-"))] if folder.is_dir() else []
    return max(mine, key=lambda p: len(p.stem)) if mine else folder / f"{slug}.md"


def worn(cfg, brief, home=None):
    """The face as this run's films have it."""
    people = Path(home) / "people.json" if home else None
    return dict(look=first_set.look_of(cfg), **({"style": str(cfg["art_style"])} if cfg.get("art_style") else {}), palette=palette(brief), **({"people": "/".join(people.parts[-3:])} if people and people.is_file() else {}),
                voice=str(cfg.get("voice") or "the free one"), closing_sound="harp")


def keep(batch, done):
    """Written once, by the first order with finished films. A test never sets a brand's face."""
    brand = batch.brief["brand"]
    if not done or core.is_test(batch.cfg) or batch.brief.get("made_up") or of(brand): return
    path = notes_file(brand); path.parent.mkdir(parents=True, exist_ok=True)
    old = path.read_text(encoding="utf-8-sig") if path.is_file() else f"# {brand}: what holds for every video\n"
    line = "- face: " + json.dumps(worn(batch.cfg, batch.brief, batch.home(batch.cards[done[0]["slot"]])), ensure_ascii=False)
    path.write_text(old.rstrip() + "\n" + line + "\n", encoding="utf-8", newline="")


def against(brand, cfg):
    """Where this run leaves the brand's face, in words for the user."""
    face, out = of(brand), []
    if not face: return []
    if face.get("look") and ("art_style" in cfg or "grade" in cfg or "way" in cfg) and first_set.look_of(cfg) != face["look"]: out.append(f"the look: so far {face['look']}, now {first_set.look_of(cfg)}")
    if face.get("voice") and "voice" in cfg and str(cfg["voice"] or "the free one") != face["voice"]: out.append(f"the voice: so far {face['voice']}, now {cfg['voice'] or 'the free one'}")
    return out


def told(brand, cfg, out):
    """The order's answer with the brand's face beside it."""
    face = of(brand)
    if not face: return out
    other = against(brand, cfg)
    return dict(out, face=dict(face, mind="This is how the brand's films look and sound so far. Recommend the same when you ask for the look and the voice"), **({"against_the_face": "Tell the user in one line: " + "; ".join(other)} if other else {}))


# ---- the sheet
def seen_by_the_brand(brand):
    import order
    got = re.search(r"^\s*-?\s*seen by the brand:\s*(yes|no|not known)", order.brand_notes(brand), re.I | re.M)
    return got[1].lower() if got else "not known"


def picture(path, wide=300):
    import io
    from PIL import Image
    shot = Image.open(path).convert("RGB"); shot.thumbnail((wide, wide * 2)); out = io.BytesIO(); shot.save(out, "JPEG", quality=85)
    return f'<img src="data:image/jpeg;base64,{base64.b64encode(out.getvalue()).decode()}" alt="">'


def still(video, second):
    import subprocess, tempfile
    with tempfile.TemporaryDirectory() as room:
        target = Path(room) / "f.jpg"; subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{second:.2f}", "-i", str(video), "-frames:v", "1", str(target)], capture_output=True)
        return picture(target) if target.is_file() else ""


def sheet(name):
    """One page about the brand from what is already decided. It stays in the run: whoever speaks with the brand may send it, the skill sends it to nobody."""
    root = core.HOME / "runs" / core.identifier(name); core.check((root / "brief.json").is_file(), f"runs/{name} has no brief yet")
    brief = core.read(root / "brief.json"); cfg = core.read(root / "batch.json") if (root / "batch.json").is_file() else {}; brand = brief["brand"]
    state = core.read(root / "batch/state.json") if (root / "batch/state.json").is_file() else {"films": {}}
    done = [f for k, f in sorted(state["films"].items()) if f.get("state") == "done" and (root / "films" / f"{k}.mp4").is_file()]
    face = of(brand) or worn(cfg, brief); used = [str((f.get("idea") or {}).get("fact") or "") for f in done]
    more = core.read(root / "brief-more.json") if (root / "brief-more.json").is_file() else {}
    e, items = lambda x: html.escape(str(x)), lambda rows: "<ul>" + "".join(f"<li>{html.escape(str(r))}</li>" for r in rows) + "</ul>" if rows else "<p>None written down yet.</p>"
    facts = brief.get("facts") or {}; told_ = [r["statement"] for k, r in facts.items() if any(k in u for u in used)] or [r["statement"] for r in facts.values() if r.get("distinctive")]
    people = core.HOME / "state/stages" / str(face.get("people") or "-"); who = core.read(people) if people.is_file() else {}
    voice = next((p for f in done for p in sorted((root / "batch" / f["slot"]).glob("t*/voice.wav"), reverse=True)), None)
    films = "".join(f'<figure>{still(root / "films" / (f["slot"] + ".mp4"), float(f.get("seconds") or 10) * .45)}<figcaption>{e((f.get("post") or {}).get("title") or f.get("title"))}<br><small>films/{e(f["slot"])}.mp4</small></figcaption></figure>' for f in done[:2])
    chips = "".join(f'<span style="background:{c}"></span>' for c in face.get("palette") or [])
    parts = [("The look", f"<p>{e(face.get('style') or face.get('look'))}</p><p class=chips>{chips}</p>"), ("Two finished films", films or "<p>None yet.</p>"),
             ("The people", items([f"{v} ({k})" for k, v in who.items()])),
             ("The voice", f"<p>{e(face.get('voice'))}. {'Hear it: batch/' + e('/'.join(voice.parts[-3:])) if voice else ''}</p>"), ("Facts the films rest on", items(told_)),
             ("What only this brand has", items([o.get("what") for o in more.get("only_here") or [] if isinstance(o, dict)])), ("Never shown or said", items(brief.get("no_go")))]
    page = ("<!doctype html><meta charset=utf-8><title>" + e(brand) + "</title><style>body{font:17px/1.5 system-ui,sans-serif;max-width:820px;margin:40px auto;padding:0 20px;color:#222}h1{margin-bottom:0}h2{font-size:20px;margin:28px 0 6px}"
            "figure{display:inline-block;margin:0 16px 0 0;width:300px;vertical-align:top}img{width:100%;border-radius:8px}.chips span{display:inline-block;width:44px;height:44px;border-radius:8px;margin-right:8px;border:1px solid #ccc}</style>"
            f"<h1>{e(brand)}</h1><p>{e(brief.get('product_kind'))}. Written {date.today().isoformat()} from the run {e(name)}. Seen by the brand: {seen_by_the_brand(brand)}.</p>" + ("<p><b>An invented brand, for a test.</b></p>" if brief.get("made_up") else "")
            + "".join(f"<h2>{h}</h2>{b}" for h, b in parts))
    target = root / "sheet.html"; target.write_text(page, encoding="utf-8", newline="")
    return dict(state="SHEET", file=str(target), say='Nobody is sent this page. Whoever speaks with the brand may show it. Afterwards write one line into the brand\'s notes: "- seen by the brand: yes" (or no)')
