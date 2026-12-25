"""The narrator: a voice for the plan's spoken lines, the second of every word, and a check that it says the script.

  python -B -X utf8 adapters/voice.py measure LINES.txt            seconds each line takes, one line per row. Do this before timing the beats
  python -B -X utf8 adapters/voice.py make RUN SLOT                free local voice (Kokoro)
  python -B -X utf8 adapters/voice.py make RUN SLOT --elevenlabs VOICE_ID [--spend --yes "their words"]    paid. Without both it only says how many characters

Options: --voice NAME (Kokoro, default am_puck), --speed 1.1
Writes SLOT/voice.wav and SLOT/voice.json. A scene imports "./voice.json" and gives its caps to <Caps list={voice.caps} />.
Needs faster-whisper, and Kokoro as renderer/README.md says. The ElevenLabs key is read from ELEVENLABS_API_KEY and never printed.
"""
import time
import argparse, base64, difflib, hashlib, json, os, re, shutil, subprocess, sys, tempfile, urllib.request, wave
from pathlib import Path

sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HOME / "scripts"))
RATE, FPS, LEAD = 48000, 30, .08


def tokens(text):
    """Words for comparing what was written with what was heard. Hindi is compared without the marks that speech-to-text spells differently."""
    text = re.sub("[\u0901\u0902\u093c]", "", text.lower().replace("\u2019", "'")).replace("\u0948", "\u0947").replace("\u094c", "\u094b")
    text = re.sub("[\u0964\u0965]", " ", text)  # the Hindi full stop is not part of a word
    return re.findall(r"[a-z0-9']+|[\u0900-\u097f]+", text)


def kokoro(job):
    """Runs inside the Python that has kokoro-onnx, see settings.json voice_python."""
    from kokoro_onnx import Kokoro
    job = json.loads(Path(job).read_text(encoding="utf-8")); models = Path(job["models"])
    engine = Kokoro(str(models / "kokoro-v1.0.onnx"), str(models / "voices-v1.0.bin"))
    for text, out, *own in job["lines"]:  # a line may bring its own speed, a surprise is read slower
        samples, rate = engine.create(text, voice=job["voice"], speed=own[0] if own else job["speed"], lang=job.get("lang", "en-us"))
        with wave.open(out, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
            w.writeframes((samples.clip(-1, 1) * 32767).astype("<i2").tobytes())


def paid(text, voice, speed, before, after, out):
    key = os.environ.get("ELEVENLABS_API_KEY") or sys.exit("Set ELEVENLABS_API_KEY first")
    body = dict(text=text, model_id="eleven_multilingual_v2", previous_text=before, next_text=after,
                voice_settings=dict(stability=.4, similarity_boost=.8, style=.35, use_speaker_boost=True, speed=speed))
    ask = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{voice}/with-timestamps?output_format=mp3_44100_192",
                                 headers={"xi-api-key": key.strip(), "Content-Type": "application/json"}, data=json.dumps(body).encode())
    Path(out).write_bytes(base64.b64decode(json.loads(urllib.request.urlopen(ask, timeout=120).read())["audio_base64"]))


def fal_voice(text, spec, lang, out, before="", after="", speed=1):
    """A paid voice through fal.ai, the way the team's kit buys it. spec: "fal:eleven-v3:Brian" (newest, takes feeling marks such as [surprised]) or "fal:multilingual-v2:Brian"."""
    import look_sample
    _, model, name = (str(spec).split(":") + ["", ""])[:3]
    key = look_sample.key() or sys.exit('No fal.ai key: put FAL_KEY in the environment or "fal_env" in settings.json')
    args = dict(text=text, voice=name or "Brian", stability=.5, **({"language_code": lang[:2]} if lang and not lang.startswith("en") else {}))
    if model == "multilingual-v2":  # the team kit's model: it has its own speed, and reads a line as part of what comes before and after it
        args.update(similarity_boost=.8, style=.3, speed=min(1.2, max(.7, float(speed or 1))), **({"previous_text": before} if before else {}), **({"next_text": after} if after else {}))
    ask = urllib.request.Request("https://fal.run/fal-ai/elevenlabs/tts/" + (model or "eleven-v3"), data=json.dumps(args).encode("utf-8"), headers={"Authorization": "Key " + key, "Content-Type": "application/json"})
    tries = 0
    while True:  # a busy moment at the maker is tried again, never the whole film
        tries += 1
        try:
            found = json.loads(urllib.request.urlopen(ask, timeout=180).read().decode("utf-8"))
            for last in (False, False, True):  # the line is bought now: a fetch that fails is tried again, never the purchase
                try:
                    Path(out).write_bytes(urllib.request.urlopen(found["audio"]["url"], timeout=180).read())
                    return
                except Exception as error:
                    if last:
                        sys.exit(f"The paid voice was made but could not be fetched for the line {text!r}: {type(error).__name__} {str(error)[:120]}")
                    time.sleep(3)
        except Exception as error:
            said = error.read().decode("utf-8", "replace")[:300] if hasattr(error, "read") else ""
            if "content_policy_violation" in said and "enable_safety_checker" not in args:
                # The maker's own word filter misreads ordinary Hindi family lines ("Bhabhi said, heat it yourself"). The line is asked for once more
                # without that filter and the fact is printed. The skill's own two readers still read every script before a film is built.
                args["enable_safety_checker"] = False
                ask = urllib.request.Request(ask.full_url, data=json.dumps(args).encode("utf-8"), headers={"Authorization": "Key " + key, "Content-Type": "application/json"})
                print(f"voice: the maker's filter flagged an ordinary line, asked again without it: {text!r}", file=sys.stderr)
                with (Path(out).parent / "filter-set-aside.txt").open("a", encoding="utf-8") as kept:
                    kept.write(text + "\n")  # the report lists every such line, so a person can read it
                tries -= 1
                continue
            if tries >= 3 or getattr(error, "code", 0) == 422:  # a line the maker will not take is not asked for three times
                sys.exit(f"The paid voice failed on the line {text!r}: {type(error).__name__} {str(error)[:120]} {said}")
            time.sleep(4)


def speak(lines, folder, a, keep=None, speeds=None):
    """One trimmed 48 kHz array per line. A paid take is kept in the slot, so nothing is bought twice. speeds: one per line, free voice only."""
    import numpy as np
    import paths
    if a.elevenlabs:
        raw = [str(take(keep, text, a)) for text in lines]
        if str(a.elevenlabs).startswith("fal:"):  # bought through fal.ai, several lines at a time
            from concurrent.futures import ThreadPoolExecutor
            todo = [(text, raw[i]) for i, text in enumerate(lines) if not Path(raw[i]).is_file()]
            with ThreadPoolExecutor(6) as pool:
                near = lambda t, d: " ".join(lines[max(0, lines.index(t) - 2):lines.index(t)]) if d < 0 else " ".join(lines[lines.index(t) + 1:lines.index(t) + 2])
                list(pool.map(lambda row: fal_voice(row[0], a.elevenlabs, getattr(a, "lang", ""), row[1], near(row[0], -1), near(row[0], 1), a.speed), todo))
        for i, text in enumerate(lines):
            if str(a.elevenlabs).startswith("fal:"):
                continue
            if not Path(raw[i]).is_file():
                paid(text, a.elevenlabs, a.speed, " ".join(lines[max(0, i - 2):i]), " ".join(lines[i + 1:i + 2]), raw[i])
    else:
        raw = [str(folder / f"{i}.raw.wav") for i in range(len(lines))]
        if not (paths.VOICE_MODELS / "kokoro-v1.0.onnx").is_file():
            sys.exit(f"No Kokoro voice in {paths.VOICE_MODELS}. See renderer/README.md")
        (folder / "job.json").write_text(json.dumps(dict(lines=[[t, r, *([speeds[i]] if speeds else [])] for i, (t, r) in enumerate(zip(lines, raw))], voice=a.voice, speed=a.speed, lang=getattr(a, "lang", "en-us"), models=str(paths.VOICE_MODELS))), encoding="utf-8")
        subprocess.run([str(paths.VOICE_PYTHON), "-B", str(Path(__file__).resolve()), "kokoro", str(folder / "job.json")], check=True)
    out = []
    for i, source in enumerate(raw):
        ready = folder / f"{i}.wav"
        tempo = float(getattr(a, "tempo", 1) or 1)  # a bought voice has no speed of its own: it is played a little faster, at the same pitch
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", source, *(["-filter:a", f"atempo={tempo:.3f}"] if abs(tempo - 1) > .005 else []), "-ac", "1", "-ar", str(RATE), str(ready)], check=True)
        with wave.open(str(ready)) as w:
            sound = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768
        loud = np.flatnonzero(np.abs(sound) > .006)
        if not len(loud):
            sys.exit(f"Line {i + 1} came out silent: {lines[i]}")
        rest, last = len(sound) - loud[-1], loud[-1] - max(0, loud[0] - RATE // 50)
        sound = np.concatenate([sound[max(0, loud[0] - RATE // 50):loud[-1] + RATE * 3 // 10], np.zeros(max(0, loud[-1] + RATE * 3 // 10 - len(sound)))])  # the breath after the last word stays: a line cut on its last letter sounds broken off
        hard = rest < RATE * 6 // 100  # half of the bought lines end right on the last letter, with no breath recorded
        if hard:
            sound = room(sound, last)
        soft = RATE // 5; sound[-soft:] *= np.linspace(1, 0, soft) ** .7
        out.append(sound / np.abs(sound).max() * .8)
    return out


def room(sound, last):
    """The last fifth of a second rings on softly, as in a room, so a recording that stops dead still ends like a spoken word."""
    import numpy as np
    end = sound[max(0, last - RATE // 5):last].copy(); fall = min(RATE // 50, len(end)); sound = sound.copy(); sound[last - fall:last] *= np.linspace(1, .1, fall)
    for ms in (11, 23, 37, 53, 71, 97, 127, 163, 197):
        at = last - len(end) + RATE * ms // 1000; echo = np.convolve(end, np.ones(9) / 9, "same") * .32 * np.exp(-ms / 70) * np.linspace(0, 1, len(end)); n = min(len(echo), len(sound) - at); sound[at:at + n] += echo[:n]
    return sound


def take(keep, text, a):
    return keep / (hashlib.sha256(json.dumps([text, a.elevenlabs, a.speed]).encode()).hexdigest()[:20] + ".mp3")


def listen(path):
    """What two speech-to-text models hear. The larger one also gives the second of every word."""
    from faster_whisper import WhisperModel
    heard = []
    for name in ("base.en", "small.en"):
        parts, _ = WhisperModel(name, device="cpu", compute_type="int8").transcribe(str(path), language="en", word_timestamps=True)
        heard.append([(w.word.strip(), w.start, w.end) for p in parts for w in p.words])
    return heard


SAME_SOUND = str.maketrans("\u0936\u0937\u0923\u0919\u091e\u0908\u090a\u0910\u0914\u090b", "\u0938\u0938\u0928\u0928\u0928\u0907\u0909\u090f\u0913\u0930")


def ear(word):
    """A Hindi word as it sounds, for comparing a script with what speech-to-text wrote: the two spell the same word in different ways
    (long and short vowels, dots and nasal marks, sh and s), so vowel signs and marks are dropped and letters that sound alike are made one."""
    if not re.search("[\u0900-\u097f]", word):
        return word
    return re.sub(r"(.)\1+", r"\1", re.sub("[\u0900-\u0903\u093a-\u094f\u0955-\u0957\u0962\u0963]", "", word).translate(SAME_SOUND))  # a doubled letter is heard as one


def align(spoken, heard):
    """spoken: (word, line start, line end). Gives each script word its heard second, spreads the few that were misheard."""
    want, got = ["".join(ear(t) for t in tokens(w)) for w, *_ in spoken], ["".join(ear(t) for t in tokens(w)) for w, *_ in heard]
    times, hits = [None] * len(want), 0
    for a, b, n in difflib.SequenceMatcher(None, want, got, autojunk=False).get_matching_blocks():
        for i in range(n):
            times[a + i] = heard[b + i][1]; hits += 1
    for i, at in enumerate(times):
        if at is None:
            before = max(times[i - 1], spoken[i][1]) if i else spoken[i][1]
            later = next((j for j in range(i + 1, len(times)) if times[j] is not None and spoken[j][1] == spoken[i][1]), None)
            end, gap = (times[later], later - i + 1) if later else (spoken[i][2], sum(s[1] == spoken[i][1] for s in spoken[i:]) + 1)
            times[i] = before + max(0, end - before) / gap
    return [max(t, spoken[i][1]) for i, t in enumerate(times)], hits / max(1, len(want)), [w for w, g in zip(want, times) if w and w not in got]


def captions(spoken, times, sense=""):
    """A few words at a time, never across two lines. sense: the language of the words, to break where the meaning allows it (scripts/batch_captions.py); empty breaks by length alone."""
    if sense:
        from batch_captions import groups
        caps, i = [], 0
        while i < len(spoken):
            n = next((k for k in range(i, len(spoken)) if spoken[k][1] != spoken[i][1]), len(spoken)); line = groups([w for w, *_ in spoken[i:n]], sense)
            for g in line:
                w = [[spoken[i + k][0], round(times[i + k] * FPS)] for k in g]; last = i + g[-1] + 1 == n
                caps.append(dict(a=w[0][1], b=max(round((spoken[n - 1][2] + .1) * FPS) if last else round(times[i + g[-1] + 1] * FPS), w[-1][1] + 2), w=w, who="N"))
            i = n
        for one, two in zip(caps, caps[1:]): one["b"] = min(one["b"], two["a"])
        return caps
    caps, group = [], []
    for i, (word, start, end) in enumerate(spoken):
        group.append([word, round(times[i] * FPS)])
        last = i + 1 == len(spoken) or spoken[i + 1][1] != start
        if last or word[-1] in ".,?!" or len(group) == 4 or sum(len(g[0]) for g in group) > 15:
            stop = round((end + .1) * FPS) if last else round(times[i + 1] * FPS)
            old = caps[-1] if caps and len(group) == 1 and spoken[i - 1][1] == start and caps[-1]["w"][-1][0][-1] not in ".,?!" else None  # the last word of a line never stands on the screen alone
            if old and sum(len(w) for w, _ in old["w"]) + len(word) <= 20:
                old["w"].append(group[0]); old["b"] = max(stop, group[0][1] + 2); group = []; continue
            if old and len(old["w"]) > 2:
                group.insert(0, old["w"].pop()); old["b"] = group[0][1]
            caps.append(dict(a=group[0][1], b=max(stop, group[-1][1] + 2), w=group, who="N")); group = []
    for one, two in zip(caps, caps[1:]):
        one["b"] = min(one["b"], two["a"])
    return caps


def make(run, slot, a):
    import numpy as np
    import studio
    from core import Run, agrees, file_id, read, write_json
    folder = Run(run, snapshot=True).folder(slot); plan = read(folder / "plan.json"); brief = read(folder.parent / "brief.json")
    beats = [b for b in plan["beats"] if (b.get("spoken") or "").strip()]
    lines = [b["spoken"].strip() for b in beats]
    if not lines:
        sys.exit("No spoken lines in plan.json")
    keep = folder / ".voice"
    cost = sum(len(x) for x in dict.fromkeys(lines) if not take(keep, x, a).is_file()) if a.elevenlabs else 0
    if cost and not (a.spend and agrees(a.yes)):
        return dict(characters=cost, spent=False, **({"needs": '--yes "the user\'s own words agreeing to these characters"'} if a.spend else {}))
    keep.mkdir(exist_ok=True)
    temp = Path(tempfile.mkdtemp(prefix="voice-"))
    try:
        with studio.heavy(f"blueai-shorts/{run}/{slot} voice"):
            takes = speak(lines, temp, a, keep)
            late = [f"{b['start_s']} s: the line takes {len(t) / RATE + LEAD:.1f} s, the beat has {b['end_s'] - b['start_s']:.1f} s" for b, t in zip(beats, takes)
                    if len(t) / RATE + LEAD > b["end_s"] - b["start_s"] + .05]
            if late:
                sys.exit("Lines longer than their beats. " + " | ".join(late))
            track, spoken = np.zeros(round(plan["duration_s"] * RATE)), []
            for b, t in zip(beats, takes):
                at = b["start_s"] + LEAD; first = round(at * RATE); t = t[:len(track) - first]; track[first:first + len(t)] += t
                spoken += [(w, at, at + len(t) / RATE) for w in b["spoken"].split()]
            with wave.open(str(temp / "voice.wav"), "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes((track * 32767).astype("<i2").tobytes())
            heard = listen(temp / "voice.wav")
        times, share, missed = align(spoken, heard[1])
        names = [" ".join(tokens(n)) for n in [brief["brand"], *brief.get("heard_as", [])]]
        said = [" ".join(tokens(" ".join(w for w, *_ in h))) for h in heard]
        named = " ".join(tokens(brief["brand"])) in " ".join(tokens(" ".join(lines)))
        if share < .85 or named and not any(n in s for s in said for n in names):
            sys.exit(f"The voice does not say the script: {share:.0%} of the words were heard, not {missed[:12]}. Respell the line or use another voice")
        shutil.move(temp / "voice.wav", folder / "voice.wav")
        write_json(folder / "voice.json", dict(wav=file_id(folder / "voice.wav"), lines=[[b["start_s"], b["end_s"], b["spoken"]] for b in beats], caps=captions(spoken, times),
                   by=f"elevenlabs {a.elevenlabs}" if a.elevenlabs else f"kokoro {a.voice}", speed=a.speed, heard=said, words_heard=round(share, 3)), replace=True)
        return dict(voice=str(folder / "voice.wav"), words_heard=f"{share:.0%}", not_heard=missed, characters=cost)
    finally:
        shutil.rmtree(temp, ignore_errors=True)


def measure(file, a):
    import studio
    lines = [x.strip() for x in Path(file).read_text(encoding="utf-8").splitlines() if x.strip()]
    temp = Path(tempfile.mkdtemp(prefix="voice-"))
    try:
        with studio.heavy("blueai-shorts/voice timing"):
            long = [round(len(t) / RATE + LEAD, 2) for t in speak(lines, temp, a)]
        return dict(seconds=list(zip(long, lines)), total=round(sum(long), 1))
    finally:
        shutil.rmtree(temp, ignore_errors=True)


if __name__ == "__main__":
    if sys.argv[1:2] == ["kokoro"]:
        kokoro(sys.argv[2]); sys.exit()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("task", choices=("measure", "make")); parser.add_argument("what"); parser.add_argument("slot", nargs="?")
    parser.add_argument("--voice", default="am_puck"); parser.add_argument("--speed", type=float, default=1.1)
    parser.add_argument("--elevenlabs", metavar="VOICE_ID"); parser.add_argument("--spend", action="store_true"); parser.add_argument("--yes", default="", metavar="WORDS")
    a = parser.parse_args()
    if a.task == "make" and not a.slot or a.task == "measure" and a.elevenlabs:
        parser.error("make needs RUN SLOT, measure is free only")
    try:
        print(json.dumps(make(a.what, a.slot, a) if a.task == "make" else measure(a.what, a), ensure_ascii=False, indent=1))
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as error:
        sys.exit(f"HOLD {type(error).__name__} {error}")
