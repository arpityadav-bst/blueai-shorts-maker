"""What the computer does for one film of a batch: time the lines, make the voice, build, draw frames, measure, render. No AI, no judgment."""
import hashlib, json, math, os, re, shutil, subprocess, sys, tempfile, threading, wave
from pathlib import Path
from types import SimpleNamespace as NS

sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parents[1]
sys.path.insert(1, str(HOME / "adapters"))
import core, layouts, production, studio
from batch_jobs import Fault

FPS, RATE, LEAD, TAIL = 30, 48000, .08, .22
PAUSE = dict(surprise=.5, turn=.3)  # silence before such a line, so it lands
SLOW = dict(surprise=.9)            # and it is read a little slower
VOICE_USD_PER_1000 = .1             # a bought voice through fal.ai, US dollars for 1,000 characters (fal's own price page, 23 Dec 2026)
QUIET = 1.2                         # the longest a beat without narration may last, in seconds
FEELING = dict(surprise="[surprised] ", turn="[amused] ", plain="")  # what a paid voice that takes feeling marks is told before such a line
EFFECTS = "pop whoosh thud ding boing tick squeak chop knock chirp".split()
PER_SECOND = 1.2                    # sound effects a second at most, over the whole film
GL = threading.BoundedSemaphore(3)  # drawings and renders at the same time on one graphics card
EARS = threading.Lock()             # one speech-to-text model at a time
HEARD = {}                          # the loaded speech models, by name
TONGUES = dict(en=dict(lang="en-us", voice="am_puck", ears="small.en", heard=.85), hi=dict(lang="hi", voice="hm_omega", ears="medium", heard=.6))  # free voice, the model that listens, the share of words it must hear


def tongue(brief):
    """The language the narrator speaks: Hindi for a brief whose language begins with Hindi or Hinglish, else English."""
    return "hi" if re.match(r"\W*(hindi|hinglish)\b", str(brief.get("language", "")), re.I) else "en"


def ears(lang):
    """The speech model that checks a voice, which must already be on this computer: fetching one is a download the user allows, never a batch."""
    name = TONGUES[lang]["ears"]
    try:
        from faster_whisper.utils import download_model
        download_model(name, local_files_only=True)
    except Exception as error:
        raise ValueError(f'The speech check for this language needs the model "{name}", which is not on this computer ({type(error).__name__}). Ask the user, then fetch it once: '
                         f'python -c "from faster_whisper import WhisperModel; WhisperModel(\'{name}\', device=\'cpu\', compute_type=\'int8\')"')
    return name


def frame(seconds):
    return math.ceil(round(seconds * FPS, 3)) / FPS


def speak(beats, voice, speed, cache, lang="en"):
    """One sound per spoken line, each made once and kept by its words, voice and speed. A Hindi line is read from its "voice" words (Devanagari)."""
    import numpy as np
    import voice as V
    cache.mkdir(parents=True, exist_ok=True)
    voice = voice or TONGUES[lang]["voice"]
    bought = str(voice).startswith("fal:")  # a paid voice, bought line by line through fal.ai; the newest model acts a feeling mark at the head of a line
    acts = bought and "eleven-v3" in voice  # the model that obeys feeling marks and small pauses
    mark = lambda b: FEELING.get(str(b.get("feel") or "").strip().lower(), "") if acts else ""
    said = lambda b: (acted(b, lang) if acts else "") or mark(b) + ((b.get("voice") if lang == "hi" else "") or b["say"]).strip()
    rows = [(said(b), round(speed, 3) if bought else round(speed * SLOW.get(str(b.get("feel") or "").strip().lower(), 1), 3)) for b in beats if (b.get("say") or "").strip()]
    name = lambda row: cache / (hashlib.sha256(json.dumps([row, voice] + ([lang] if lang != "en" else [])).encode()).hexdigest()[:24] + ".npy")
    missing = [r for r in dict.fromkeys(rows) if not name(r).is_file()]
    if missing:
        temp = Path(tempfile.mkdtemp(prefix="voice-"))
        try:
            if bought:
                (cache / "bought").mkdir(exist_ok=True)
                kept = NS(elevenlabs=voice, **(dict(speed=speed) if "multilingual-v2" in voice else dict(speed=1)))
                letters = sum(len(r[0]) for r in missing if not V.take(cache / "bought", r[0], kept).is_file())  # only what is really bought: a line whose sound is already there costs nothing
                with (cache.parent / "spend.jsonl").open("a", encoding="utf-8") as out:
                    out.write(json.dumps(dict(what="voice", voice=voice, characters=letters, usd=round(letters / 1000 * VOICE_USD_PER_1000, 4))) + "\n")
                takes = V.speak([r[0] for r in missing], temp, NS(elevenlabs=voice, voice=voice, **(dict(speed=speed, tempo=1) if "multilingual-v2" in voice else dict(speed=1, tempo=speed)), lang=TONGUES[lang]["lang"]), keep=cache / "bought")
            else:
                takes = V.speak([r[0] for r in missing], temp, NS(elevenlabs=None, voice=voice, speed=speed, lang=TONGUES[lang]["lang"]), speeds=[r[1] for r in missing])
            for row, take in zip(missing, takes):
                np.save(name(row), take)
        except SystemExit as error:  # the voice tool ends the program when it cannot speak
            raise Fault(f"The voice failed: {error}")
        finally:
            shutil.rmtree(temp, ignore_errors=True)
    takes = iter([np.load(name(r)) for r in rows])
    return [next(takes) if (b.get("say") or "").strip() else None for b in beats]


MARKS = ("curious intrigued excited nervous impressed warm thoughtful serious matter-of-fact teasing deadpan sarcastic cheerfully amused surprised playfully proudly "
         "whispers slowly laughs chuckles gasps scoffs sighs exhales pauses hesitates").split()  # what a line may be told, from the team's own voice direction notes


def acted(beat, lang="en"):
    """The line as the voice is to perform it ("act"): the same words with feeling marks in square brackets and a "…" for a small pause.
    Empty when it changes a word or uses a mark that is not on the list: the plain line is spoken then."""
    act, plain = str(beat.get("act") or "").strip(), ((beat.get("voice") if lang == "hi" else "") or beat.get("say") or "").strip()
    if not act or not plain:
        return ""
    act = act.replace("...", "…")
    words = lambda t: re.sub(r"[\s…!?,.;:()\"'“”‘’।॥\-]+", " ", re.sub(r"\[[^\]]*\]", " ", t).lower()).split()  # whole words with every letter and vowel sign: "दादी" is not "दादा"
    tags = [t.strip().lower() for t in re.findall(r"\[([^\]]*)\]", act)]
    if words(act) != words(plain) or any(t not in MARKS for t in tags) or len(tags) > 2:
        return ""
    if str(beat.get("feel") or "").strip().lower() in ("surprise", "turn"):  # a breath belongs before the line that lands, once
        head, _, tail = act.partition("…")
        return (head + ("…" + tail.replace("…", " ") if _ else "")).strip()
    return re.sub(r"\s*…\s*", " ", act).strip()  # everywhere else a sentence is said in one go: a pause in its middle chops it into two-word bursts


def timed(beats, takes):
    """Start, end and the second the voice begins, from the real length of every line. Beats follow each other without a gap."""
    at, out = 0.0, []
    for i, (b, take) in enumerate(zip(beats, takes)):
        row = dict(n=i + 1, say=(b.get("say") or "").strip(), show=b["show"], feel=str(b.get("feel") or "plain").strip().lower(), start_s=round(at, 3), **({"voice": b["voice"].strip()} if (b.get("voice") or "").strip() else {}), **({"act": b["act"].strip()} if str(b.get("act") or "").strip() else {}))
        if take is None:
            end = at + min(QUIET, max(.8, float(b.get("seconds") or 1.2)))  # a beat without words is short: a long hole in the telling feels like a mistake
        else:
            pause = PAUSE.get(row["feel"], 0) if i else 0
            row["say_at"] = round(at + pause + LEAD, 3)
            end = row["say_at"] + len(take) / RATE + TAIL
        at = frame(end)
        out.append(dict(row, end_s=round(at, 3)))
    return out


def fits(beats, seconds):
    """Empty when the length is right for the format, else what the writer has to do."""
    total, words = beats[-1]["end_s"], sum(len(b["say"].split()) for b in beats)
    if total > seconds * 1.25:
        return f"The script runs {total:.1f} s when read aloud, the format runs about {seconds} s. Cut about {max(3, round(words * (1 - seconds / total)))} of its {words} spoken words."
    if total < seconds * .6:
        return f"The script runs only {total:.1f} s when read aloud, the format runs about {seconds} s. Add a round, not filler words."
    return ""


def voice(folder, beats, takes, by, lang="en"):
    """voice.wav and voice.json: the narration on one track, the frame of every word, and proof that it says the script."""
    import numpy as np
    import voice as V
    total, ears = beats[-1]["end_s"], TONGUES[lang]
    track, spoken, shown = np.zeros(round(total * RATE)), [], []
    for b, take in zip(beats, takes):
        if take is None:
            continue
        first = round(b["say_at"] * RATE); take = take[:len(track) - first]; track[first:first + len(take)] += take
        spoken += [(w, b["say_at"], b["say_at"] + len(take) / RATE) for w in ((b.get("voice") if lang == "hi" else "") or b["say"]).split()]
        shown += [(w, b["say_at"], b["say_at"] + len(take) / RATE) for w in b["say"].split()]  # the caption: the line as people type it
    wav = folder / "voice.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes((track.clip(-1, 1) * 32767).astype("<i2").tobytes())
    caps, share, said = [], 1.0, ""
    if spoken:
        from faster_whisper import WhisperModel
        with EARS:
            model = HEARD.get(ears["ears"]) or HEARD.setdefault(ears["ears"], WhisperModel(ears["ears"], device="cpu", compute_type="int8", local_files_only=True))  # loaded once, kept for every film
            parts, _ = model.transcribe(str(wav), language=ears["lang"][:2], word_timestamps=True)
            heard = [(w.word.strip(), w.start, w.end) for p in parts for w in p.words]
        times, share, missed = V.align(spoken, heard)
        said = " ".join(w for w, *_ in heard)
        if share < ears["heard"]:
            raise Fault(f"The voice does not say the script: {share:.0%} of the words were heard, not {missed[:10]}")
        if shown != spoken:  # caption words are not the words that were heard: each gets its place in its line by its length
            times = [a + (b - a) * sum(len(w) for w, x, _ in shown[:i] if x == a) / max(1, sum(len(w) for w, x, _ in shown if x == a)) for i, (_, a, b) in enumerate(shown)]
        caps = V.captions(shown, times)
    core.write_json(folder / "voice.json", dict(wav=core.file_id(wav), lines=[[b["start_s"], b["end_s"], b["say"]] for b in beats if b["say"]], caps=caps,
                                               by=by, heard=[said], words_heard=round(share, 3)), replace=True)
    return wav


def photos(brief, root, platform):
    """Real pictures of the product that this film may show: cleared for the platform, the very bytes the brief names, and said what they show."""
    from datetime import date
    from PIL import Image, ImageOps
    out, root = {}, Path(root).resolve()
    for key, row in (brief.get("assets") or {}).items():
        path = (root / str(row.get("file", ""))).resolve()
        if row.get("type") not in ("property", "photo") or row.get("cleared") is not True or platform not in (row.get("platforms") or []) or not str(row.get("shows", "")).strip():
            continue
        if row.get("verified") is not True or row.get("permitted") is not True or (row.get("expires") and str(row["expires"]) < date.today().isoformat()):
            continue  # the same rule as for a film steered by hand: checked, allowed, not run out
        if root not in path.parents or path.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp") or not path.is_file() or core.file_id(path) != row.get("sha256"):
            continue
        core.check(re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,40}", str(key)), f'brief.json: the picture "{key}" needs a plain name: lower case letters, digits, - and _')
        with Image.open(path) as image:
            w, h = ImageOps.exif_transpose(image).size  # as it will be shown, a phone photo may be stored on its side
        out[key] = dict(file=core.identifier(key) + path.suffix, path=str(path), shows=str(row["shows"]).strip(), ratio=round(w / h, 3), row=row)
    return out


def parts_of(brand):
    files, pieces, templates = production.catalog(brand)
    return files, pieces, templates


def keep(home, build, key):
    """The first film of a format passed: its stage and its timeline are kept for every later film of that format. Taken from the build that was rendered, never from the desk."""
    if (home / "stage.tsx").is_file():  # another run kept one in the meantime: the first one stays
        return
    home.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(build / "src" / (key + ".tsx"), home / "example.tsx")
    shutil.copyfile(build / "cues.json", home / "cues.json")
    shutil.copyfile(build / "src/stage.tsx", home / "stage.tmp")
    (home / "stage.tmp").replace(home / "stage.tsx")  # last: this file says the stage is ready


def restore(home, desk):
    """A later film may not change the stage it was given."""
    shutil.copyfile(home / "stage.tsx", desk / "stage.tsx")


def listing(files):
    """Every ready part by file: its name, how it is called and what it is."""
    lines = []
    for name, path in sorted(files.items()):
        rows = re.findall(r"^(?:/\*\*(.*?)\*/\s*\n)?export\s+(?:const|function|type|class)\s+(\w+)([^=\n{]*)", Path(path).read_text(encoding="utf-8-sig"), re.M)
        lines += [f"## {name}", *[f"- `{n}`{(' ' + sig.strip()[:150]) if sig.strip() else ''}{(': ' + note.strip()) if note else ''}" for note, n, sig in rows], ""]
    return lines


def world(brand, home):
    """What a story of this format can be shot with: the kept stage and the brand's own cast and props, by name and note."""
    if not (home / "stage.tsx").is_file():
        return ""
    files, _, _ = parts_of(brand)
    mine = {n: p for n, p in files.items() if "brands" in Path(p).parts}
    rows = [x for x in listing({"stage.tsx": home / "stage.tsx"}) + listing(mine) if x.startswith("## ") or ": " in x]  # the stage first, and only what is explained
    return "\n".join(rows)[:9000]


def desk(folder, brand, script, home=None, fine=False):
    """The folder the scene writer works in: the script, every ready part, one finished scene to learn from, the rules. `home` is the ready stage of this format. `fine`: the high fidelity grade, with its rules and its example."""
    folder.mkdir(parents=True, exist_ok=True)
    files, pieces, templates = parts_of(brand)
    for name, path in files.items():
        shutil.copyfile(path, folder / name)
    if home:
        restore(home, folder)
        files = {**files, "stage.tsx": home / "stage.tsx"}
    lines = ["# Ready parts. Import them from the file named, as in `import { Part, G } from \"./core\"`.", "", *listing(files)]
    (folder / "PARTS.md").write_text("\n".join(lines), encoding="utf-8")
    example = ""
    voiced = [t for t in templates.values() if t[1].get("words") == "voice"]
    if home:
        shutil.copyfile(home / "example.tsx", folder / "EXAMPLE.tsx")
        shutil.copyfile(home / "cues.json", folder / "EXAMPLE-cues.json")
        example = ", stage.tsx and EXAMPLE.tsx with EXAMPLE-cues.json (the ready stage and a finished film of this same format, see below)"
    elif voiced:
        path, spec = sorted(voiced, key=lambda t: (t[0] / "scene.tsx").stat().st_mtime)[-1]
        (folder / "EXAMPLE.tsx").write_text((path / "scene.tsx").read_text(encoding="utf-8-sig").replace("__CONFIG__", "{}") + f"\nexport default {spec['symbol']}\n", encoding="utf-8")
        shutil.copyfile(path / "cues.json", folder / "EXAMPLE-cues.json")
        example = ", EXAMPLE.tsx with EXAMPLE-cues.json (a finished film of this brand: copy how it is built, not what happens in it)"
    shutil.copyfile(HOME / "references/scene-rules.md", folder / "RULES.md")
    if fine:
        shutil.copyfile(HOME / "references/high-fidelity.md", folder / "FINE.md"); shutil.copyfile(HOME / "studio-kit/fine-example.tsx", folder / "FINE-EXAMPLE.tsx")
    for p in script.get("photos") or []:  # the real pictures lie beside the script, to be looked at and to be shown
        shutil.copyfile(p["path"], folder / p["file"])
    core.write_json(folder / "script.json", script, replace=True)
    shutil.copyfile(folder.parent / "voice.json", folder / "voice.json")
    return example


def cues_of(folder, seconds):
    """The effects as the film will play them: known sounds, inside the film, never more than the cap. The quietest go first."""
    try:
        cues = json.loads((folder / "cues.json").read_text(encoding="utf-8-sig"))
        rows = [[str(c[0]), float(c[1]), float(c[2]) if len(c) > 2 else .7] for c in cues["cues"]]
    except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
        raise Fault(f'cues.json must be {{"bed":"warm, tense or none","cues":[["pop",1.2,0.6]]}}: {error}')
    bad = sorted({c[0] for c in rows} - set(EFFECTS))
    if bad or cues.get("bed", "warm") not in ("warm", "tense", "none"):
        raise Fault(f"cues.json: unknown sound {bad or cues.get('bed')}. Effects: {' '.join(EFFECTS)}. Bed: warm, tense or none")
    rows = [c for c in rows if 0 <= c[1] < seconds]
    most = int(seconds * PER_SECOND)
    if len(rows) > most:
        rows = sorted(sorted(rows, key=lambda c: -c[2])[:most], key=lambda c: c[1])
    return dict(bed=cues.get("bed", "warm"), cues=rows)


def source(folder, first=False):
    path = folder / "scene.tsx"
    if not path.is_file():
        raise Fault("scene.tsx was not written")
    if first and not ((folder / "stage.tsx").is_file() and "export" in (folder / "stage.tsx").read_text(encoding="utf-8-sig")):
        raise Fault("stage.tsx was not written. Move the cast, the props, the set and the moves out of scene.tsx into stage.tsx as commented exports, and import them from \"./stage\"")
    src = path.read_text(encoding="utf-8-sig")
    if "export default" not in src:
        raise Fault("scene.tsx needs a default export, the scene component")
    if re.search(r"<(?:TopText|ProductEnding)\b|https?://", src):
        raise Fault("scene.tsx: no end card, no product ending and no web address")
    return src


def run(folder, *args, timeout=1500):
    got = subprocess.run(list(map(str, args)), cwd=folder, env=dict(os.environ, npm_config_offline="true"), capture_output=True, text=True,
                         encoding="utf-8", errors="replace", timeout=timeout)
    return got.returncode, (got.stdout + "\n" + got.stderr).strip()


def stage(brief, key, build, frames, src, cues, wav, more=None, assets=None):
    """A build folder of its own for this film, with the kit, the brand's parts, the scene, the voice and the real pictures it may show."""
    folder = studio.RUNTIME / "v3-local" / build
    for old in (folder / "cues.json", folder / "out" / (key + ".wav")):
        old.unlink(missing_ok=True)
    files, _, _ = parts_of(core.read(brief)["brand"])
    files = {**files, **(more or {})}
    folder, tsc = studio.stage(NS(brief=brief), key, dict(build=build, frames=frames), (files, src, cues, assets or {}, wav))
    if not wav:  # a test film without a narrator
        (folder / "src/voice.json").write_text('{"caps": []}', encoding="utf-8")
    code, out = run(folder, "node", tsc, "--noEmit", "--jsx", "react-jsx", "--skipLibCheck", "--esModuleInterop", "--resolveJsonModule",
                    "--module", "esnext", "--moduleResolution", "bundler", "--target", "es2022", "src/index.tsx")
    if code:
        raise Fault("TypeScript errors:\n" + out.replace(f"src/{key}.tsx", "scene.tsx")[:2500])
    return folder


def blocked(platform):
    return layouts.published(platform, "organic")["blocked"]


def measure(folder, key, frames, platform, more=()):
    """Where the scene's own camera puts its subjects: empty, or which ones sit under the app's buttons or leave the picture. `more` = other areas that must stay free."""
    import scene_bounds
    text = (scene_bounds.MEASURE % (json.dumps((HOME / "scripts/projection.mjs").as_posix()), frames, json.dumps(blocked(platform) + list(more)))).replace('"./scene"', f'"./{key}"')
    (folder / "src/measure.ts").write_text(text, encoding="utf-8")
    code, out = run(folder, "node", studio.RUNTIME / "node_modules/esbuild/bin/esbuild", "src/measure.ts", "--bundle", "--platform=node", "--format=esm",
                    "--outfile=measure.mjs", "--jsx=automatic", "--log-level=error", "--banner:js=import{createRequire}from'module';const require=createRequire(import.meta.url);")
    if code:
        return "The safe-area check could not read the scene. Export camAt(frame) and spots(frame) as RULES.md says.\n" + out[-600:]
    code, out = run(folder, "node", "measure.mjs", timeout=300)
    if code == 3:
        return "Under the app's buttons or out of the picture (pixels of 1080 by 1920):\n" + "\n".join(x for x in out.splitlines() if "frames" in x)[:1500]
    return ("The safe-area check failed: " + out[-500:]) if code else ""


def draw(folder, key, wanted, out, platform, most=36):
    """Chosen frames as numbered sheets with the app's buttons shaded."""
    import media_sheets
    wanted = sorted({int(f) for f in wanted})[:most]
    shutil.rmtree(folder / "out/look", ignore_errors=True)
    with GL:
        code, text = run(folder, "node", "stills.mjs", key, ",".join(map(str, wanted)), "out/look", .35)
    if code:
        raise Fault("The scene crashed while drawing:\n" + text[-1800:])
    for old in out.glob("look-*.jpg"):
        old.unlink()
    media_sheets.grid([(f"f{n} {n / FPS:.1f}s", folder / "out/look" / f"f{n:04d}.jpg") for n in wanted], out, "look", 6, 2, blocked(platform), 300)
    return sorted(p.name for p in out.glob("look-*.jpg"))


def film(folder, key, frames, video):
    """The finished file: sound mixed, every frame drawn, joined and checked."""
    code, text = run(folder, sys.executable, "-B", "sound.py", key, frames / FPS, "cues.json")
    if code:
        raise Fault("Sound failed: " + text[-600:])
    shutil.rmtree(folder / "out" / key, ignore_errors=True)
    with GL:
        code, text = run(folder, "node", "render.mjs", key, "angle", "4", timeout=3000)
    if code:
        raise Fault("Render failed: " + text[-1200:])
    video.unlink(missing_ok=True)
    studio.encode(folder / "out" / key / "video.mp4", folder / "out" / (key + ".wav"), video, frames)
    return video


def sheets(video, out, beats, cues, platform):
    """What a blind viewer gets: two frames a second, the words, and some frames again with the buttons shaded."""
    import media_sheets
    shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
    temp = Path(tempfile.mkdtemp(prefix="sheets-"))
    try:
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", "fps=2:round=down:start_time=0,scale=540:-1", str(temp / "%03d.jpg")], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-ac", "1", "-ar", "24000", str(temp / "a.wav")], check=True)
        frames = [(f"{i / 2:.1f}s", p) for i, p in enumerate(sorted(temp.glob("*.jpg")))]
        media_sheets.grid(frames, out, "clip", 5, 2); media_sheets.grid(frames[::3], out, "buttons", 5, 2, blocked(platform))
        spoken = any(b["say"] for b in beats)
        (out / "words.md").write_text("Words in this clip, in order. They are heard and also shown as captions." + ("" if spoken else " Nobody speaks.") + "\n\n" +
                                      "\n".join(f"{b['start_s']} to {b['end_s']} s: {b['say']}" for b in beats if b["say"]) + "\n", encoding="utf-8")
        loud = media_sheets.loudness(temp / "a.wav")
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    return dict(clip=sorted(p.name for p in out.glob("clip-*.jpg")) + ["words.md"], buttons=sorted(p.name for p in out.glob("buttons-*.jpg")),
                loudness=loud, effects=len(cues["cues"]))
