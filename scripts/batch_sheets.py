"""What a reader or a viewer of a film looks at (frames, stills, sheets), and where the scene's own camera puts things. No AI, no judgment.
The drawing itself, the clock and the one graphics card belong to batch_film.py. It hands these names on, so they are called as F.draw, F.sheets, F.measure."""
import json, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parents[1]
sys.path.insert(1, str(HOME / "adapters"))
import core, layouts, studio
from batch_jobs import Fault


def real_beside(photo, folder):
    """Puts the brand's real picture beside the viewer's sheets, small, and returns what it shows. Nothing when there is none."""
    if not photo:
        return ""
    from PIL import Image, ImageOps
    with Image.open(photo["path"]) as image:
        small = ImageOps.exif_transpose(image).convert("RGB"); small.thumbnail((900, 900)); small.save(Path(folder) / "real-place.jpg", quality=85)
    return photo["shows"]


def blocked(platform):
    return layouts.published(platform, "organic")["blocked"]


# How the film is photographed: every set-up of the camera (a jump is a cut), its angle round the subject and its tilt. A film shot from the middle seat of a theatre is flat, whatever is in it.
CAMERA = """
{ const sets=[]; let last=null
  for(let f=0;f<N;f++){ const c=camAt(f), d=c.pos.map((v,i)=>v-c.at[i]), r=Math.hypot(...d), turn=Math.atan2(d[0],d[2])*57.3, tilt=Math.asin(d[1]/r)*57.3
    if(!last||Math.hypot(...c.pos.map((v,i)=>v-last.pos[i]))>r*.25||Math.hypot(...c.at.map((v,i)=>v-last.at[i]))>r*.25) sets.push({f,turn,tilt,fov:c.fov??34}); last=c }
  const front=sets.filter(s=>Math.abs(s.turn)<12&&Math.abs(s.tilt)<20)
  if(sets.length>=4&&front.length>sets.length/2) console.error(`CAMERA ${front.length} of ${sets.length} shots look straight from the front (they start at frames ${front.map(s=>s.f).slice(0,14).join(", ")}). Turn most of them: 25 to 60 degrees round, from low for the strong one, from high for the small one, over a shoulder, past something near.`)
  if(sets.length>=5&&new Set(sets.map(s=>Math.round(s.fov/8))).size<2) console.error(`CAMERA every shot uses the same lens (${Math.round(sets[0].fov)}). Wide (50 to 65) close to something big or scary, long (18 to 26) for a face.`) }
"""


def measure(folder, key, frames, platform, more=(), advice=None):
    """Where the scene's own camera puts its subjects: empty, or which ones sit under the app's buttons or leave the picture. `more` = other areas that must stay free.
    `advice` = a list that takes what the camera check says: how a film could be photographed better is never a fault, and no film or stage is refused for it."""
    import batch_film as F, scene_bounds
    text = (scene_bounds.MEASURE % (json.dumps((HOME / "scripts/projection.mjs").as_posix()), frames, json.dumps(blocked(platform) + list(more)))).replace('"./scene"', f'"./{key}"').replace("if(Object.keys(bad).length){", CAMERA + "if(Object.keys(bad).length){", 1)
    (folder / "src/measure.ts").write_text(text, encoding="utf-8")
    code, out = F.run(folder, "node", studio.RUNTIME / "node_modules/esbuild/bin/esbuild", "src/measure.ts", "--bundle", "--platform=node", "--format=esm",
                    "--outfile=measure.mjs", "--jsx=automatic", "--log-level=error", "--banner:js=import{createRequire}from'module';const require=createRequire(import.meta.url);")
    if code:
        return "The safe-area check could not read the scene. Export camAt(frame) and spots(frame) as RULES.md says.\n" + out[-600:]
    t0 = time.time()
    code, out = F.run(folder, "node", "measure.mjs", timeout=300)
    F.mark("safe area check", key, time.time() - t0)
    if advice is not None:
        advice[:] = [x[7:] for x in out.splitlines() if x.startswith("CAMERA ")]
    if code == 3:
        return "Under the app's buttons or out of the picture (pixels of 1080 by 1920):\n" + "\n".join(x for x in out.splitlines() if "frames" in x and not x.startswith("CAMERA "))[:1500]
    return ("The safe-area check failed: " + said(out)) if code else ""


def said(out, most=900):
    """What a program that broke said, short enough to hand on: the lines that name the error first, then the end. The end alone is the list of calls, which tells nobody what to mend."""
    lines = [x.strip() for x in str(out).splitlines() if x.strip()]
    named = [x for x in lines if re.search(r"(Error|Exception)\b|Cannot |is not (a |defined)|undefined|of null", x) and not x.startswith("at ")][:3]
    head = " | ".join(named)[:most // 2]
    return (head + " ... " if head else "") + str(out).strip()[-(most - len(head) - 5):]


def draw(folder, key, wanted, out, platform, most=36, plain=True):
    """Chosen frames as numbered sheets with the app's buttons shaded. plain: without a look that draws the frame itself (a sketch, cubes):
    whoever draws the film checks its staging on the setting as it was made. Only a tool that shows a finished film in its look turns that off."""
    import batch_film as F, media_sheets
    wanted = sorted({int(f) for f in wanted})[:most]
    shutil.rmtree(folder / "out/look", ignore_errors=True)
    with F.step("frames for the look", key, F.GL):
        code, text = F.run(folder, "node", "stills.mjs", key, ",".join(map(str, wanted)), "out/look", .35, *(["plain"] if plain else []))
    if code:
        raise Fault("The scene crashed while drawing:\n" + text[-1800:])
    for old in out.glob("look-*.jpg"):
        old.unlink()
    media_sheets.grid([(f"f{n} {n / F.FPS:.1f}s", folder / "out/look" / f"f{n:04d}.jpg") for n in wanted], out, "look", 6, 2, blocked(platform), 300)
    return sorted(p.name for p in out.glob("look-*.jpg"))


def bare(folder, key, wanted, out, plain=False):
    """The same frames without any words laid over them, larger and without the shading: what a stranger can tell from the picture alone.
    plain: without a look that draws the frame itself, for strangers who say what each thing is before the film is rendered."""
    import batch_film as F, media_sheets
    voice, words = folder / "src/voice.json", None
    wanted = sorted({int(f) for f in wanted})
    try:
        if voice.is_file():
            words = voice.read_bytes(); voice.write_text(json.dumps(dict(json.loads(words), caps=[]), ensure_ascii=False), encoding="utf-8")
        shutil.rmtree(folder / "out/bare", ignore_errors=True)
        with F.step("stills without words", key, F.GL):
            code, text = F.run(folder, "node", "stills.mjs", key, ",".join(map(str, wanted)), "out/bare", .5, *(["plain"] if plain else []))
    finally:
        if words is not None: voice.write_bytes(words)  # the film itself keeps its captions
    if code:
        raise Fault("The stills could not be drawn:\n" + text[-600:])
    media_sheets.grid([(f"{n / F.FPS:.1f}s", folder / "out/bare" / f"f{n:04d}.jpg") for n in wanted], out, "still", 4, 2, (), 480)
    return sorted((p.name for p in out.glob("still-*.jpg")), key=lambda x: int(re.findall(r"\d+", x)[0]))


def sheets(video, out, beats, cues, platform, end=None):
    """What a blind viewer gets: two frames a second, the words, and some frames again with the buttons shaded. `end` (switch "eyes"): the clip sheets hold true times (batch_eyes.py)."""
    import batch_film as F, media_sheets
    core.clear(out); out.mkdir(parents=True)
    temp, t0 = Path(tempfile.mkdtemp(prefix="sheets-")), time.time()
    try:
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", "fps=2:round=down:start_time=0,scale=540:-1", str(temp / "%03d.jpg")], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-ac", "1", "-ar", "24000", str(temp / "a.wav")], check=True)
        frames = [(f"{i / 2:.1f}s", p) for i, p in enumerate(sorted(temp.glob("*.jpg")))]
        media_sheets.grid(frames[::3], out, "buttons", 5, 2, blocked(platform))
        if end is None:
            media_sheets.grid(frames, out, "clip", 5, 2)
        else:
            import batch_eyes
            batch_eyes.sheet(video, out, "clip", end, .5, width=330)
        spoken = any(b["say"] for b in beats)
        (out / "words.md").write_text("Words in this clip, in order. They are heard and also shown as captions." + ("" if spoken else " None: nobody speaks in it." + (" A few words are written over the picture." if any(b.get("written") for b in beats) else " Nothing is written over it either, the pictures tell it alone.")) + "\n\n" +
                                      "\n".join(f"{b['start_s']} to {b['end_s']} s: {b['say']}" for b in beats if b["say"]) + "\n", encoding="utf-8")
        loud = media_sheets.loudness(temp / "a.wav")
    finally:
        shutil.rmtree(temp, ignore_errors=True)
        F.mark("sheets for the viewer", video.parent.parent.name, time.time() - t0)
    return dict(clip=sorted(p.name for p in out.glob("clip-*.jpg")) + ["words.md"], buttons=sorted(p.name for p in out.glob("buttons-*.jpg")),
                loudness=loud, effects=len(cues["cues"]))
