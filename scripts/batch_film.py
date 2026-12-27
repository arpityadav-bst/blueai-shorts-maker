"""What the computer does for one film of a batch: time the lines, make the voice, build, draw frames, measure, render. No AI, no judgment."""
import hashlib, json, math, os, re, shutil, subprocess, sys, tempfile, threading, time, wave
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace as NS

sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parents[1]
sys.path.insert(1, str(HOME / "adapters"))
import core, production, studio
from batch_jobs import Fault, Limit
from batch_sheets import bare, draw, measure, real_beside, sheets  # what a reader looks at, and the camera check: called as F.draw and so on

FPS, RATE, LEAD, TAIL = 30, 48000, .08, .22
BREATH, BRISK = .3, (.04, 0.0)      # every take ends with that much breath (adapters/voice.py); switch "brisk": what is laid before and after it, so .34 s lie between two lines and not .6
PAUSE = dict(surprise=.5, turn=.3)  # silence before such a line, so it lands
SLOW = dict(surprise=.9)            # and it is read a little slower
VOICE_USD_PER_1000 = .1             # a bought voice through fal.ai, US dollars for 1,000 characters (fal's own price page, 23 Dec 2026)
LONG, HOLD = 60.0, 1.6               # a slip of the pen, not a rule (a silent beat lasts as long as its writer wants), and how long the last picture stays after the last word
FEELING = dict(surprise="[surprised] ", turn="[amused] ", plain="")  # what a paid voice that takes feeling marks is told before such a line
EFFECTS = "pop whoosh thud ding boing tick squeak chop knock chirp drum fire wind ice heart snap glass cloth".split()
BEDS = ("warm", "tense", "war", "night", "none")
PER_SECOND = 3                      # sound effects a second over the whole film: more is only noise. The rules ask for about one
GL = threading.BoundedSemaphore(3)  # drawings and renders at the same time on one graphics card
EARS = threading.BoundedSemaphore(1)  # one speech check at a time: measured on 24 Dec, four at once took longer than four in a row
LOAD, WRITE = threading.Lock(), threading.Lock()
HEARD = {}                          # the loaded speech models, by name
STEPS = None                        # the batch sets this: the file that gets the clock time of every step that is not an AI job


@contextmanager
def step(name, film="", gate=None):
    """One step that is not an AI job, timed: how long it waited for its turn (a gate shared with other films) and how long it worked."""
    t0 = time.time()
    if gate:
        gate.acquire()
    t1 = time.time()
    try:
        yield
    finally:
        if gate:
            gate.release()
        mark(name, film, time.time() - t1, t1 - t0)


def mark(name, film, seconds, waited=0.0):
    if STEPS:
        with WRITE:
            with open(STEPS, "a", encoding="utf-8") as log:
                log.write(json.dumps(dict(at=time.strftime("%Y-%m-%dT%H:%M:%S"), step=name, film=str(film), waited=round(waited, 1), seconds=round(seconds, 1))) + "\n")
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


def spoken(b, voice, lang="en"):
    """A line as it is sent to the voice: a bought voice that acts also gets its feeling marks, and they are paid for like letters."""
    acts = str(voice).startswith("fal:") and "eleven-v3" in voice  # the model that obeys feeling marks and small pauses
    return (acted(b, lang) if acts else "") or (FEELING.get(str(b.get("feel") or "").strip().lower(), "") if acts else "") + ((b.get("voice") if lang == "hi" else "") or b.get("say") or "").strip()


def price(beats, voice, lang="en"):
    """What these lines cost at most, in US dollars. Lines already bought cost nothing, so it is often less."""
    return sum(len(spoken(b, voice, lang)) for b in beats if (b.get("say") or "").strip()) / 1000 * VOICE_USD_PER_1000 if str(voice).startswith("fal:") else 0


def speak(beats, voice, speed, cache, lang="en"):
    """One sound per spoken line, each made once and kept by its words, voice and speed. A Hindi line is read from its "voice" words (Devanagari)."""
    import numpy as np
    import voice as V
    cache.mkdir(parents=True, exist_ok=True)
    voice = voice or TONGUES[lang]["voice"]
    bought = str(voice).startswith("fal:")  # a paid voice, bought line by line through fal.ai; the newest model acts a feeling mark at the head of a line
    said = lambda b: spoken(b, voice, lang)
    rows = [(said(b), round(speed, 3) if bought else round(speed * SLOW.get(str(b.get("feel") or "").strip().lower(), 1), 3)) for b in beats if (b.get("say") or "").strip()]
    name = lambda row: cache / (hashlib.sha256(json.dumps([row, voice, "breath"] + ([lang] if lang != "en" else [])).encode()).hexdigest()[:24] + ".npy")
    missing = [r for r in dict.fromkeys(rows) if not name(r).is_file()]
    if missing:
        temp, t0 = Path(tempfile.mkdtemp(prefix="voice-")), time.time()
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
            if bought:
                lost = sum(len(r[0]) for r in missing if not V.take(cache / "bought", r[0], kept).is_file())  # written down before it was bought: what never came is taken off again
                with (cache.parent / "spend.jsonl").open("a", encoding="utf-8") as out:
                    out.write(json.dumps(dict(what="voice, not bought after all", voice=voice, characters=-lost, usd=-round(lost / 1000 * VOICE_USD_PER_1000, 4))) + "\n")
                if re.search(r"HTTP Error 40[123]\b|getaddrinfo|refused|No fal\.ai key|API_KEY", str(error)):  # the account or the line, never the idea: no other film cures it
                    raise Limit(f"The voice could not be bought: {str(error)[:300]}. Mend that (money on the account, the key, the line), then start the same command again: no line is bought twice", "money")
            raise Fault(f"The voice failed: {error}")
        finally:
            shutil.rmtree(temp, ignore_errors=True)
            mark("voice, new lines", "", time.time() - t0)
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


def breaths(film):
    """Whether this film is told with the short breaths: it is once its speed was looked for (scripts/batch_talk.py)."""
    return {"brisk": True} if "told_at" in film else {}


def seconds(beat):
    """How long a silent beat is meant to last."""
    return min(LONG, max(.3, float(beat.get("seconds") or 1.2)))


def timed(beats, takes, read=False, brisk=False):
    """Start, end and the second the voice begins, from the real length of every line. Beats follow each other without a gap.
    read: written words stand long enough to be read, a third of a second for each (switch "upstream"). brisk: shorter breaths between the lines (switch "brisk", scripts/batch_talk.py)."""
    lead, tail, less, hold = (*BRISK, .7, 1.2) if brisk else (LEAD, TAIL, 1, HOLD); at, out = 0.0, []
    for i, (b, take) in enumerate(zip(beats, takes)):
        row = dict(n=i + 1, say=(b.get("say") or "").strip(), show=b["show"], feel=str(b.get("feel") or "plain").strip().lower(), start_s=round(at, 3), **({"voice": b["voice"].strip()} if (b.get("voice") or "").strip() else {}), **({"act": b["act"].strip()} if str(b.get("act") or "").strip() else {}),
                   **({"written": str(b["written"]).strip()} if str(b.get("written") or "").strip() and take is None else {}))  # words that stand on the picture while nobody speaks
        if take is None:
            end = at + seconds(b)  # a silent beat sets its own length
            if read and row.get("written"): end = max(end, at + len(row["written"].split()) / 3 + .2)
        else:
            pause = PAUSE.get(row["feel"], 0) * less if i else 0
            row["say_at"] = round(at + pause + lead, 3)
            end = row["say_at"] + len(take) / RATE + tail
        if i == len(beats) - 1:
            end = max(end + (hold if take is not None else 0), at + hold)  # the last picture is held: a film that stops on its last word feels cut in the middle
        at = frame(end)
        out.append(dict(row, end_s=round(at, 3)))
    return out


def written(beats, lang="en", sense=False):
    """The captions of the beats that are read and not heard."""
    import voice as V
    caps = []
    for b in beats:  # a written line, in the same place and look as a caption: a silent film may name what nobody could know
        if b.get("written") and not b["say"]:
            words = b["written"].split(); pace = (b["end_s"] - b["start_s"] - .2) / len(words) if sense else min(.22, (b["end_s"] - b["start_s"]) / (2 * len(words)))  # sense: the groups share the whole beat, each as long as it has words
            caps += V.captions([(w, b["start_s"], b["end_s"] - .1) for w in words], [b["start_s"] + .1 + i * pace for i in range(len(words))], lang if sense else "")
    return caps


def hear(wav, folder, ears, spoken):
    """The speech check itself: what was heard, as (the second of every script word, the share that was heard, the words that were not, all of it as text)."""
    import voice as V
    from faster_whisper import WhisperModel
    with LOAD:  # loaded once, kept for every film
        model = HEARD.get(ears["ears"]) or HEARD.setdefault(ears["ears"], WhisperModel(ears["ears"], device="cpu", compute_type="int8", local_files_only=True))
    with step("speech check", folder.parent.name if re.fullmatch(r"t\d+", folder.name) else folder.name, EARS):
        best = None
        # Three hearings, each only when the one before doubts: quick, full, and last the model's own way with its retries. Measured on the 24
        # finished Hindi tracks (24 Dec 2026): the quick one passes 22, the full one the other 2; a single pass can also mishear a whole track
        # (2% on one the quick hearing had right), so no film fails before all three were tried. Each stretch is heard on its own: linked to
        # the stretch before, one hearing ran away for 12 minutes on a 25 second track and held every other film in line.
        for beam, heat in ((1, 0.0), (5, 0.0), (5, (0.0, 0.2, 0.4, 0.6, 0.8, 1.0))):
            parts, _ = model.transcribe(str(wav), language=ears["lang"][:2], word_timestamps=True, beam_size=beam, temperature=heat, condition_on_previous_text=False)
            heard = [(w.word.strip(), w.start, w.end) for p in parts for w in p.words]
            times, share, missed = V.align(spoken, heard)
            if best is None or share > best[1]:
                best = (times, share, missed, heard)
            if share >= ears["heard"]:
                break
        times, share, missed, heard = best
    said = " ".join(w for w, *_ in heard)
    return times, share, missed, said


def voice(folder, beats, takes, by, lang="en", sense=False, once=False):
    """voice.wav and voice.json: the narration on one track, the frame of every word, and proof that it says the script.
    once (switch "heard_once"): a track whose words and recordings are the ones already heard in this folder is not heard again. On 26 Dec 2026 each voiced film
    was heard three times, once after only a silent beat had changed its length, a minute and a half each time, one film at a time."""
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
        memo, mark = folder / "heard.json", hashlib.sha256(json.dumps([lang, [w for w, *_ in spoken], [[len(x), int(abs(x).sum() * 1000)] for x in takes if x is not None]]).encode()).hexdigest()
        had = core.read(memo) if once and memo.is_file() else {}
        if had.get("of") == mark and len(had.get("rel") or []) == len(spoken):  # the same words in the same recording, only their places moved (a silent beat got another length): not heard again
            times, share, missed, said = [s[1] + r for s, r in zip(spoken, had["rel"])], had["share"], [], had["said"]
        else:
            times, share, missed, said = hear(wav, folder, ears, spoken)
            if once and share >= ears["heard"]: core.write_json(memo, dict(of=mark, rel=[round(t - s[1], 3) for t, s in zip(times, spoken)], share=share, said=said), replace=True)
        if share < ears["heard"] * .6:  # hardly a word of it: the track is broken. Less than that is a doubt of the hearing, and a doubt is a remark (doubt() below)
            raise Fault(f"The voice does not say the script: {share:.0%} of the words were heard, not {missed[:10]}")
        if shown != spoken:  # caption words are not the words that were heard: each gets its place in its line by its length
            times = [a + (b - a) * sum(len(w) for w, x, _ in shown[:i] if x == a) / max(1, sum(len(w) for w, x, _ in shown if x == a)) for i, (_, a, b) in enumerate(shown)]
        caps = V.captions(shown, times, lang if sense else "")
    caps += written(beats, lang, sense)
    caps.sort(key=lambda c: c["a"])
    core.write_json(folder / "voice.json", dict(wav=core.file_id(wav), lines=[[b["start_s"], b["end_s"], b["say"]] for b in beats if b["say"]], caps=caps,
                                               by=by, heard=[said], words_heard=round(share, 3), words_wanted=ears["heard"] if spoken else 0), replace=True)
    return wav


def doubt(folder):
    """A remark when the speech check recognised fewer words than usual."""
    row = core.read(folder / "voice.json") if (folder / "voice.json").is_file() else {}
    return [f"Listen to the voice yourself: the speech check recognised {row['words_heard']:.0%} of the words"] if row.get("words_heard", 1) < row.get("words_wanted", 0) else []


def allowed(brief, root, platform, types, suffixes):
    """The brand's own real files a film may show: checked, allowed for this platform, not run out, the very bytes the brief names, and it says what they show."""
    from datetime import date
    root = Path(root).resolve()
    for key, row in (brief.get("assets") or {}).items():
        path = (root / str(row.get("file", ""))).resolve()
        if row.get("type") not in types or row.get("cleared") is not True or platform not in (row.get("platforms") or []) or not str(row.get("shows", "")).strip():
            continue
        if row.get("verified") is not True or row.get("permitted") is not True or (row.get("expires") and str(row["expires"]) < date.today().isoformat()):
            continue  # the same rule as for a film steered by hand
        if root in path.parents and path.suffix.lower() in suffixes and path.is_file() and core.file_id(path) == row.get("sha256"):
            yield key, row, path


def clips(brief, root, platform):
    """Real clips of the brand a film may land on after its last drawn picture. Each says from which second and how long it is shown. ("speed" in an old row no longer slows anything: it says how much of the file was ever shown, endcard.land.)"""
    return {key: dict(row, file=str(path)) for key, row, path in allowed(brief, root, platform, ("clip",), (".mp4", ".mov", ".webm"))}


def photos(brief, root, platform):
    """Real pictures of the product that this film may show."""
    from PIL import Image, ImageOps
    out = {}
    for key, row, path in allowed(brief, root, platform, ("property", "photo"), (".jpg", ".jpeg", ".png", ".webp")):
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
    mine = {n: p for n, p in files.items() if {"brands", "library"} & set(Path(p).parts)}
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


def music(bed):
    """The music under a film, when it can be played: one kind, or a list of [kind, second] in order from 0. Nothing when it cannot."""
    if isinstance(bed, str):
        return bed if bed in BEDS else None
    try:
        rows = [[str(k), float(at)] for k, at in bed]
    except (TypeError, ValueError):
        return None
    return rows if rows and rows[0][1] == 0 and all(k in BEDS for k, _ in rows) and all(a[1] < b[1] for a, b in zip(rows, rows[1:])) else None


def cues_of(folder, seconds):
    """The effects as the film will play them: known sounds, inside the film, never more than the cap. The quietest go first."""
    try:
        cues = json.loads((folder / "cues.json").read_text(encoding="utf-8-sig"))
        rows = [[str(c[0]), float(c[1]), float(c[2]) if len(c) > 2 else .7] for c in cues["cues"]]
    except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
        raise Fault(f'cues.json must be {{"bed":"warm, tense, war, night or none","cues":[["pop",1.2,0.6]]}}: {error}')
    bad = sorted({c[0] for c in rows} - set(EFFECTS))
    if bad or not music(cues.get("bed", "warm")):
        raise Fault(f"cues.json: unknown sound {bad or cues.get('bed')}. Effects: {' '.join(EFFECTS)}. Bed: {', '.join(BEDS)}, or a list like [[\"war\", 0], [\"warm\", 18.5]] that changes it at a second")
    rows = [c for c in rows if 0 <= c[1] < seconds]
    most = int(seconds * PER_SECOND)
    if len(rows) > most:
        rows = sorted(sorted(rows, key=lambda c: -c[2])[:most], key=lambda c: c[1])
    return dict(bed=cues.get("bed", "warm"), cues=rows)


def own_pieces(brand):
    """What the brand's own files already draw (its characters and props), by name. A stage or a scene uses these as they are."""
    slug = re.sub("[^a-z0-9]+", "-", str(brand).lower()).strip("-")
    return sorted({name for path in (core.KIT / "brands" / slug / "src").glob("*.tsx") for name in re.findall(r"export\s+(?:const\s+([A-Z][a-z]\w*)\s*:\s*React\.FC|function\s+([A-Z][a-z]\w*)\s*\()", path.read_text(encoding="utf-8-sig")) for name in name if name})


def source(folder, first=False, brand=None):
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
    written = src + ((folder / "stage.tsx").read_text(encoding="utf-8-sig") if first and (folder / "stage.tsx").is_file() else "")
    again = [name for name in (own_pieces(brand) if brand else []) if re.search(rf"(?:function|const|class)\s+{name}\b", written)]
    if again:  # a character that exists is used as it is, in every grade: it is never drawn a second time (references/high-fidelity.md)
        raise Fault(f"{', '.join(again[:6])} already exist in this brand's own files. Import and use them exactly as they are. Do not draw them again, in any grade: better is the world around them, never another body")
    return src


def run(folder, *args, timeout=1500):
    got = subprocess.run(list(map(str, args)), cwd=folder, env=dict(os.environ, npm_config_offline="true"), capture_output=True, text=True,
                         encoding="utf-8", errors="replace", timeout=timeout)
    return got.returncode, (got.stdout + "\n" + got.stderr).strip()


def stage(brief, key, build, frames, src, cues, wav, more=None, assets=None, look="", light=False):
    """A build folder of its own for this film, with the kit, the brand's parts, the scene, the voice and the real pictures it may show. look: one of core.LOOKS, for a coded film (a shot list carries its own). light: with the shade and the shine of studio-kit/src/light.tsx, the same way."""
    folder = studio.RUNTIME / "v3-local" / build
    for old in (folder / "cues.json", folder / "out" / (key + ".wav")):
        old.unlink(missing_ok=True)
    files, _, _ = parts_of(core.read(brief)["brand"])
    files = {**files, **(more or {})}
    if (look == "thermal" or light) and "<Alive" not in src + "".join(Path(p).read_text(encoding="utf-8-sig") for n, p in files.items() if n == "stage.tsx"):
        raise Fault(('This film is drawn as a heat camera sees it, and that look has to know who is alive.' if not light else 'This film gets its shade and shine laid over it (switch "light"), and a face takes less of both than a thing.') + ' Wrap every living being (a person, an animal) in <Alive>...</Alive>, imported from "./core", '
                    "where it is drawn in stage.tsx or scene.tsx. It changes nothing else in the picture")
    folder, tsc = studio.stage(NS(brief=brief), key, dict(build=build, frames=frames), (files, src, cues, assets or {}, wav))
    if look or light:
        index = folder / "src/index.tsx"; text = index.read_text(encoding="utf-8"); core.check(text.count("{ Twos }") == 1, "index.tsx has changed: the look cannot be put on")
        index.write_text(text.replace("{ Twos }", "{ Twos, wear }").replace("registerRoot(Root);", f"wear({json.dumps(look)}{', true' if light else ''});\nregisterRoot(Root);"), encoding="utf-8")
    if not wav:  # a test film without a narrator
        (folder / "src/voice.json").write_text('{"caps": []}', encoding="utf-8")
    with step("type check", key):
        code, out = run(folder, "node", tsc, "--noEmit", "--jsx", "react-jsx", "--skipLibCheck", "--esModuleInterop", "--resolveJsonModule",
                        "--module", "esnext", "--moduleResolution", "bundler", "--target", "es2022", "src/index.tsx")
    if code:
        raise Fault("TypeScript errors:\n" + out.replace(f"src/{key}.tsx", "scene.tsx")[:2500])
    return folder


def film(folder, key, frames, video):
    """The finished file: sound mixed, every frame drawn, joined and checked."""
    with step("sound mix", key):
        code, text = run(folder, sys.executable, "-B", "sound.py", key, frames / FPS, "cues.json")
    if code:
        raise Fault("Sound failed: " + text[-600:])
    shutil.rmtree(folder / "out" / key, ignore_errors=True)
    with step("render", key, GL):
        code, text = run(folder, "node", "render.mjs", key, "angle", "4", timeout=3000)
    if code:
        raise Fault("Render failed: " + text[-1200:])
    video.unlink(missing_ok=True)
    with step("join and encode", key):
        studio.encode(folder / "out" / key / "video.mp4", folder / "out" / (key + ".wav"), video, frames)
    return video
