"""What can be measured of a finished film, with no AI job: films/SLOT.facts.json. A fact is a hint for whoever reads it. It never stops a film.

Three kinds, each only where its source is there:
  film    from the file alone: cuts, loudness (as made and as a phone plays it), the join to the real clip, how many frames stand still
  script  from the beats and the recorded voice: when the first word is heard, how long written words stand, how much is silent
  play    from the shot list, for played films only: how long nobody moves, when a face and the brand are first seen, how the camera is used
`play_facts` needs a build folder and no picture, so it can be asked before anything is rendered."""
import json, math, re, shutil, subprocess, wave
from pathlib import Path
import core, batch_eyes, batch_film as F

STILL, SMALL, BELOW = .15, (90, 160), .3  # a frame stands still when its picture changes by less than this of 255, measured this small, below the captions
CUT, STEP = .25, .5  # ffmpeg's scene score of a cut, and the seconds of one loudness value
JUMP, ALIKE = 8.0, .7  # a cut the scene score did not see: two frames that differ by more than this of 255 and are less alike than this (1 is the same picture). Every pair of ten films below it was a cut, every one above it a light or a pose
LOUD, PAUSE = -42.0, .3  # the voice is heard above this many dB, and a shorter gap than this is part of the speech

PLAY = """import { play } from "./player"
import { BOARD } from "./board"
import data from "./play.json"
import voice from "./voice.json"
const d: any = data, film: any = play(BOARD as any, d, voice as any), kinds: any = (BOARD as any).kinds
const ids = Object.keys(d.things), kind = (id: string) => kinds[d.things[id]?.kind], actors = ids.filter((id) => kind(id)?.poses && kind(id)?.face), brands = ids.filter((id) => kind(id)?.brand)
const flat = (v: any): number[] => (typeof v === "number" ? [v] : v && typeof v === "object" ? Object.keys(v).sort().flatMap((k) => flat(v[k])) : [])
const same = (a: number[], b: number[]) => a.length === b.length && a.every((x, i) => Math.abs(x - b[i]) < 1e-4)
const before: Record<string, number[]> = {}, stretches = (list: boolean[]) => list.reduce((n, x, i) => n + (x && !list[i - 1] ? 1 : 0), 0)
let still = 0, peopled = 0, face = -1; const big = d.cams.map(() => 0), brand: boolean[] = []
for (let f = 0; f < d.frames; f++) {
  const cam = film.camAt(f), shot = Math.max(0, d.cams.findLastIndex((c: any) => c.a <= f)); let here = 0, moved = 0
  for (const id of actors) { const pose = flat(film.poseAt(id, f)), was = before[id]; before[id] = pose; const box = film.boxAt({ id }, f);
    if (!box || !film.onScreen(cam, box)) continue; here++; if (!was || !same(was, pose)) moved++;
    const q = film.boxAt({ id, part: "face" }, f), h = q && film.onScreen(cam, q) ? film.tall(cam, q) : 0, o = film.who(id, f), to = [cam.pos[0] - o.p[0], cam.pos[2] - o.p[2]];
    const turned = Math.sin(o.ry) * to[0] + Math.cos(o.ry) * to[1] > 0; if (!turned) continue;
    big[shot] = Math.max(big[shot], h); if (face < 0 && id === actors[0] && h >= 0.1) face = f }
  if (here) { peopled++; if (!moved) still++ }
  brand.push(brands.some((id) => { const box = film.boxAt({ id }, f); return !!box && film.onScreen(cam, box) }))
}
// who really acts: the same film as one long photo, so that breath, blinks and idle drift stand still and only poses that change, moves and walks are left
const bare: any = play(BOARD as any, { ...d, life: 1, still: [[0, d.frames]] }, voice as any), LAG = 6, acts: number[] = [], first: Record<string, number> = {}, holds: number[][] = d.holds ?? []
for (let f = 0; f < d.frames; f++) { const cam = film.camAt(f), here = actors.filter((id) => { const box = film.boxAt({ id }, f); return !!box && film.onScreen(cam, box) }); let act = here.length ? 0 : -1
  const at = (id: string, g: number) => { const o = bare.who(id, g); return [...flat(o.pose), ...flat(o.mood), ...o.p, o.ry, ...o.r, o.s] };
  for (const id of here) { const rows = d.tracks[id].pose.filter((r: any) => r.a <= f), now = rows[rows.length - 1]?.name, a = at(id, f), b = at(id, Math.max(0, f - LAG)); if (now === Object.keys(kind(id).poses)[0]) first[id] = (first[id] ?? 0) + 1;
    if (a.length !== b.length || a.some((x, i) => Math.abs(x - b[i]) > 0.02)) act = 1 }
  acts.push(holds.some(([x, w]) => f >= x && f < w) ? -1 : act) }
const idle: number[][] = []; acts.forEach((x, f) => { if (x !== 0) return; const l = idle[idle.length - 1]; if (l && l[1] === f) l[1] = f + 1; else idle.push([f, f + 1]) })
const n = d.cams.length, turn = (c: any) => Math.abs((Math.atan2(c.dir[0], c.dir[2]) * 180) / Math.PI)
console.log("FACTS " + JSON.stringify({ frames: d.frames, shots: n, actors, still, peopled, face, idle: idle.filter(([a, b]) => b - a >= 45), first, brand: brand.indexOf(true), showings: stretches(brand), close: big.filter((h: number) => h >= 1 / 3).length,
  hold: d.cams.filter((c: any) => !c.move || c.move === "hold").length, front: d.cams.filter((c: any) => turn(c) <= 12).length }))
"""


def db(x):
    return round(20 * math.log10(max(1e-5, float(x))), 1)


def samples(source, more=()):
    """The sound of a film or a recording as numbers between -1 and 1, 24,000 a second. None when it has no sound."""
    import numpy as np
    got = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(source), "-vn", *(["-af", ",".join(more)] if more else []), "-ac", "1", "-ar", "24000", "-f", "s16le", "-"], capture_output=True).stdout
    data = np.frombuffer(got, "<i2").astype(float) / 32768
    return data if len(data) else None


def levels(data, step=STEP):
    n = int(24000 * step)
    return [db((data[i:i + n] ** 2).mean() ** .5) for i in range(0, len(data), n)]


def level(data, second, long=STEP):
    part = data[max(0, int(second * 24000)):int((second + long) * 24000)]
    return db((part ** 2).mean() ** .5) if len(part) else None


def speech(wav):
    """The stretches in which somebody speaks, in seconds, from the recorded voice alone."""
    data = samples(wav)
    if data is None: return []
    n, out = 480, []  # 20 ms
    for i in range(0, len(data) - n + 1, n):
        if db((data[i:i + n] ** 2).mean() ** .5) > LOUD:
            a, b = i / 24000, (i + n) / 24000
            if out and a - out[-1][1] < PAUSE: out[-1][1] = b
            else: out.append([a, b])
    return [(round(a, 2), round(b, 2)) for a, b in out if b - a >= .06]


def small(video):
    """Every frame, small and grey, without the part the captions stand in."""
    import numpy as np
    w, h = SMALL
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(video), "-vf", f"scale={w}:{h},format=gray", "-f", "rawvideo", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, "u1").reshape(-1, h, w)[:, int(h * BELOW):].astype("int16")


def moving(video, frames=None):
    """How much each frame differs from the one before it, 0 to 255, below the captions."""
    import numpy as np
    return np.abs(np.diff(small(video) if frames is None else frames, axis=0)).mean((1, 2))


def cuts(video, frames=None):
    """The seconds at which a new picture begins. ffmpeg's scene score does not see a cut between two dark pictures (27 Dec 2026: 3 found in a night film that has about 20), so a frame
    counts as well that is suddenly far from the one before it and shows another picture. A lamp that goes off and a pose that changes at once show the same one. frames: from `small`, when they were read already."""
    import numpy as np
    got = subprocess.run(["ffmpeg", "-nostdin", "-v", "info", "-i", str(video), "-an", "-vf", f"select='gt(scene,{CUT})',showinfo", "-f", "null", "-"], check=True, capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    at = [float(x) for x in re.findall(r"pts_time:\s*([\d.]+)", got)]; frames = small(video) if frames is None else frames; jump = moving(video, frames); fps = batch_eyes.facts(video)[0]
    still = jump < STILL; held = len(jump) > 2 and (still[1:-1] & ~still[:-2] & ~still[2:]).mean() > .15; w = 6 if held else 3  # still, moved, still, moved: a look that holds each picture for two frames (.26 to .45 of the frames of seven such films, .04 at most in 32 others). Only its own changes are held against each other
    for i in np.flatnonzero(jump > JUMP):
        near, a, b = np.r_[jump[max(0, i - w):i], jump[i + 1:i + 1 + w]], frames[i].ravel(), frames[i + 1].ravel(); near = near[near >= STILL] if held else near
        if len(near) and jump[i] <= 4 * np.median(near) or any(abs((i + 1) / fps - x) < 2.5 / fps for x in at): continue
        if not a.std() or not b.std() or np.corrcoef(a, b)[0, 1] < ALIKE: at.append((i + 1) / fps)
    return [round(float(x), 2) for x in sorted(at)]


def of_file(video, end=None, spoken=None, held=1):
    """`end`: the second at which the real clip begins, when there is one. `spoken`: the second at which the last word has ended. `held`: a look that holds each picture for so many frames: only the steps between two pictures are counted."""
    fps, _, long = batch_eyes.facts(video); seen = small(video); jump = moving(video, seen); drawn = jump[:max(1, round(end * fps) - 1)] if end else jump; drawn = drawn[held - 1::held] if held > 1 and len(drawn) > held else drawn; at = cuts(video, seen); sound = samples(video); phone = samples(video, ("highpass=f=200", "highpass=f=200"))
    out = dict(seconds=round(long, 2), cuts=at, first_cut_s=at[0] if at else None, still_share=round(float((drawn < STILL).mean()), 3), middle_change=round(float(sorted(drawn)[len(drawn) // 2]), 2),
               loudness=levels(sound) if sound is not None else [], phone_loudness=levels(phone) if phone is not None else [])
    if end and end < long - .2 and sound is not None:
        last = min(spoken, end) if spoken else max(0, end - 1.5)
        between = [(level(sound, last + i * .05), round(last + i * .05, 2)) for i in range(int(max(0, end - last) / .05) + 1) if last + i * .05 + STEP <= end + .26]
        quiet = min(between) if between else (level(sound, max(0, end - STEP)), round(max(0, end - STEP), 2))
        out["join"] = dict(clip_from_s=round(end, 2), last_word_ends_s=spoken, after_last_word_db=level(sound, last), clip_starts_db=level(sound, end), quietest_db=quiet[0], quietest_at_s=quiet[1])
    return out


def of_script(beats, voice, wav, long):
    """From the written story and its recording. `voice`: voice.json, whose captions hold the frames of every word."""
    said = speech(wav) if wav and Path(wav).is_file() else []; heard = sum(b - a for a, b in said); caps = (voice or {}).get("caps") or []; written, lines = [], []
    for b in beats:
        inside = [c for c in caps if b["start_s"] - .02 <= c["a"] / F.FPS < b["end_s"] - .02]
        if b.get("written") and not b.get("say"):
            written += [dict(words=" ".join(w[0] for w in c["w"]), from_s=round(c["a"] / F.FPS, 2), seconds=round((c["b"] - c["a"]) / F.FPS, 2), words_a_second=round(len(c["w"]) / max(.03, (c["b"] - c["a"]) / F.FPS), 1)) for c in inside]
        if b.get("say") and said:
            loud = [min(y, b["end_s"]) for x, y in said if x < b["end_s"] and y > b["start_s"]]; over = any(x < b["end_s"] - .04 and y > b["end_s"] + .04 for x, y in said)
            lines.append(dict(beat=b.get("n"), ends_s=round(max(loud), 2) if loud else None, beat_ends_s=b["end_s"], in_time=bool(loud) and not over))
    words = sum(len(b["say"].split()) for b in beats if b.get("say"))
    return dict(first_word_s=said[0][0] if said else None, before_first_word_s=said[0][0] if said else round(long, 2), last_word_ends_s=said[-1][1] if said else None, written=written,
                words_a_second=round(words / heard, 2) if heard else None, silent_share=round(1 - heard / long, 3) if long else None, lines=lines)


def play_facts(folder):
    """From the shot list in a build folder (src/play.json with its player and board), before anything is drawn."""
    import batch_play
    got = json.loads(batch_play.node(folder, "facts", PLAY).strip().splitlines()[-1].removeprefix("FACTS ")); n = max(1, got["shots"]); second = lambda f: round(f / F.FPS, 2) if f >= 0 else None
    return dict(pose_still_s=round(got["still"] / F.FPS, 2), somebody_on_screen_s=round(got["peopled"] / F.FPS, 2), first_actor=(got["actors"] or [None])[0], face_seen_s=second(got["face"]), brand_seen_s=second(got["brand"]),
                brand_showings=got["showings"], shots=got["shots"], close_face_share=round(got["close"] / n, 2), hold_share=round(got["hold"] / n, 2), front_share=round(got["front"] / n, 2),
                nobody_acts=[[second(a), second(b)] for a, b in got["idle"]], first_pose_s={k: second(v) for k, v in got["first"].items() if v >= F.FPS})


def hints(p):
    """What the shot list alone shows, as lines for its writer before anything is drawn. Hints: a film may stand still on purpose."""
    n, out = p["shots"], []
    if n >= 5 and p["hold_share"] >= .75: out.append(f"The camera stands still in {round(p['hold_share'] * n)} of {n} shots.")
    if n >= 5 and p["close_face_share"] < .2: out.append(f"A face fills a third of the picture in {round(p['close_face_share'] * n)} of {n} shots.")
    out += [f"Nobody on screen does anything from {a:.1f} to {b:.1f} s." for a, b in sorted(p["nobody_acts"], key=lambda x: x[0] - x[1])[:3]]
    out += [f"\"{who}\" stands in the first pose for {s:.0f} s on screen." for who, s in sorted(p["first_pose_s"].items(), key=lambda x: -x[1])[:3] if s >= 5]
    return out


def setting(root, slot):
    """What a film of this run stands on: the folder of its setting and its real pictures. Read from the files, so a run whose settings are no longer accepted is measured too."""
    import batch
    card, brief, state = batch.cards(root)[slot], core.read(root / "brief.json"), core.read(root / "batch/state.json"); cfg = core.read(root / "batch.json") if (root / "batch.json").is_file() else {}
    fine = (state.get("grade") or str(cfg.get("grade", "plain"))).strip().lower() in ("high", "fine", "high fidelity")
    stages = core.HOME / "state/stages" / re.sub("[^a-z0-9]+", "-", brief["brand"].lower()).strip("-")
    home = stages / ((state.get("stock") or {}).get(card["group"]) or card["name"] + ("-fine" if fine else ""))  # the stage of this brand its format was played in (switch "stage_stock"), or its own
    import batch_setting
    home = batch_setting.made_on(home, (state.get("films") or {}).get(slot) or {})
    return brief, card["platform"], home, {k: p["row"] for k, p in F.photos(brief, root, card["platform"]).items()}


def staged(root, slot, desk, name):
    """A build folder for a stored shot list, on its own setting. The caller removes it."""
    import batch_play, studio
    root = Path(root).resolve(); brief, platform, home, photos = setting(root, slot); studio.drop(studio.RUNTIME / "v3-local" / name)
    frames = core.read(desk / "play.json")["frames"]; files = {**F.parts_of(brief["brand"])[0], "stage.tsx": home / "stage.tsx", "board.tsx": home / "board.tsx", "play.json": desk / "play.json"}; wav = desk.parent / "voice.wav"
    folder, _ = studio.stage(F.NS(brief=root / "brief.json"), slot, dict(build=name, frames=frames), (files, batch_play.SCENE, F.cues_of(desk, frames / F.FPS), photos, wav if wav.is_file() else None))
    if not (folder / "src/voice.json").is_file(): (folder / "src/voice.json").write_text('{"caps": []}', encoding="utf-8")
    return folder, frames, platform


def of_play(root, slot, desk):
    import studio
    name = f"facts-{Path(root).name}-{slot}"
    try:
        return play_facts(staged(root, slot, desk, name)[0])
    finally:
        studio.drop(studio.RUNTIME / "v3-local" / name)


def measured(video, root=None, film=None, end=None):
    """Every fact there is of a film. With only a file: the first kind."""
    out = dict(file=Path(video).name, of=core.file_id(video)); script = None
    if film:
        here = Path(root) / "batch" / film["slot"] / f"t{film['tries']}"; voice = core.read(here / "voice.json") if (here / "voice.json").is_file() else {}
        script = of_script(film.get("beats") or [], voice, here / "voice.wav", batch_eyes.facts(video)[2])
    out["film"] = of_file(video, end, (script or {}).get("last_word_ends_s"), held=core.HELD.get((core.look_of(film) or {}).get("id"), 1))
    if script: out["script"] = script
    if film and film.get("way") == "player" and (here / "desk/play.json").is_file(): out["play"] = of_play(root, film["slot"], here / "desk")
    return out


def whose(root, film):
    """What batch_eyes.drawn must know of a stored film's run, without opening the run as a batch."""
    import batch_mend
    root = Path(root).resolve(); brief, p = core.read(root / "brief.json"), film["platform"]; cfg = core.read(root / "batch.json") if (root / "batch.json").is_file() else {}
    order = core.read(root / "request.json").get("order", {}) if (root / "request.json").is_file() else {}
    clips = F.clips(brief, root, p) or {k: dict(v["row"], file=v["row"]["path"]) for k, v in F.photos(brief, root, p).items()}
    return F.NS(card=order.get("end_card") == "yes", clips={p: clips}, cfg=cfg)


def in_words(facts):
    """The facts a person reads in the report. Hints, no verdicts."""
    f, s, out = facts.get("film") or {}, facts.get("script") or {}, []
    if s:
        out.append(f"The first words are heard at {s['first_word_s']:.1f} s." if s.get("first_word_s") is not None else "Nobody speaks in it.")
        first = next((w for w in s.get("written") or [] if w["from_s"] < 2), None)
        if first: out.append(f"The opening words are on screen for {first['seconds']:.1f} s.")
        late = [x for x in s.get("lines") or [] if not x["in_time"]]
        if late: out.append("A line is still being spoken when its picture ends, at " + ", ".join(f"{x['beat_ends_s']:.1f}" for x in late) + " s.")
    if f.get("still_share") is not None: out.append(f"In {f['still_share']:.0%} of its pictures nothing moves.")
    j = f.get("join") or {}
    if j and j["quietest_db"] < min(j["after_last_word_db"], j["clip_starts_db"]) - 6: out.append(f"Before the real clip the sound drops to {j['quietest_db']:.0f} dB for half a second, then it starts again at {j['clip_starts_db']:.0f} dB.")
    p = facts.get("play") or {}
    if p.get("brand_seen_s") is not None: out.append(f"The brand is first seen at {p['brand_seen_s']:.1f} s.")
    return " ".join(out)


def write(batch, film, video):
    """films/SLOT.facts.json. A film whose facts cannot be measured goes out all the same."""
    try:
        end = batch_eyes.drawn(batch, film, video) if film.get("landed") else None
        core.write_json(batch.root / "films" / f"{film['slot']}.facts.json", measured(video, batch.root, film, end), replace=True)
    except Exception as error:
        batch.note("faults.jsonl", film=film["slot"], fault=f"The facts of the film could not be measured, nothing else hangs on them: {type(error).__name__} {str(error)[-300:]}")
