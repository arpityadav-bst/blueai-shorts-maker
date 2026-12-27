"""The film a setup ends with: ten seconds of the kit's own example scene with the free voice and real sounds, so the renderer, the voice, the sounds and the
encoder are proven in one go. Beside it two frames of the scene in the high fidelity grade, which the art style sheet of the first order shows (the looks of three.js have a sheet of their own: references/looks/threejs).

  python -B -X utf8 scripts/first_film.py      makes state/first-film/first-film.mp4 and the frames in state/looks. Downloads nothing"""
import json, os, shutil, sys, tempfile, time
from pathlib import Path
sys.dont_write_bytecode = True
import core, batch_film as F

LINES = (("This is the first film made on this computer.", "a clearing in a pine wood"), ("The voice, the sounds and the picture all work.", "the wood pile and the sign"), ("From here on it is your turn.", "the clearing once more"))
CUES = dict(bed="warm", cues=[["chirp", .6, .5], ["chirp", 2.2, .4], ["wind", 3.6, .4], ["chop", 7.4, .5]])
MOMENTS, KEY = (40, 250), "first-film"


def beats_of():
    return [dict(say=say, show=show, feel="plain", seconds=3) for say, show in LINES]


def make(out=None, looks=None):
    """The film and the frames. A look that already has frames on this computer keeps them."""
    began = time.time(); out, looks = Path(out or core.HOME / "state/first-film"), Path(looks or core.HOME / "state/looks"); out.mkdir(parents=True, exist_ok=True); looks.mkdir(parents=True, exist_ok=True)
    room, builds = Path(tempfile.mkdtemp(prefix="first-film-")), []
    try:
        core.write_json(room / "brief.json", dict(brand="Example"))
        said = beats_of(); takes = F.speak(said, None, 1.1, room / "voice"); beats = F.timed(said, takes); frames = round(beats[-1]["end_s"] * F.FPS)
        wav = F.voice(room, beats, takes, "kokoro " + F.TONGUES["en"]["voice"]); scene = (core.KIT / "studio-kit/fine-example.tsx").read_text(encoding="utf-8-sig")
        def staged(look):
            builds.append(f"{KEY}-{look or 'high'}-{os.getpid()}"); return F.stage(room / "brief.json", KEY, builds[-1], frames, scene, CUES, wav, look=look)
        folder = staged(""); video = F.film(folder, KEY, frames, out / f"{KEY}.mp4")
        for look in ("high",):  # the scene as it is, in the high fidelity grade. The looks of three.js have their own sheet (references/looks/threejs)
            if any(looks.glob(f"{look}-*.jpg")): continue
            if look != "high": folder = staged(look)
            F.bare(folder, KEY, MOMENTS, room)
            for n in MOMENTS: shutil.copyfile(folder / "out/bare" / f"f{n:04d}.jpg", looks / f"{look}-{n}.jpg")
        return dict(film=str(video), seconds=round(frames / F.FPS, 1), looks=sorted({p.name.rpartition("-")[0] for p in looks.glob("*-*.jpg")}), took=f"{time.time() - began:.0f} seconds")
    finally:
        shutil.rmtree(room, ignore_errors=True)
        for name in builds: F.studio.drop(F.studio.RUNTIME / "v3-local" / name)


if __name__ == "__main__":
    try:
        print(json.dumps(make(), ensure_ascii=False))
    except (F.Fault, OSError, ValueError, ImportError) as error:
        sys.exit("The first film could not be made: " + str(error)[-600:])
