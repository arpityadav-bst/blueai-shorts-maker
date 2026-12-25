"""The player measured on every stored film that was played from a shot list. No AI job, nothing is drawn, and no run is changed.

  python -B -X utf8 tests/player_bench.py --out FILE     one line per film: clean, or what the safe-area measure names
  ... --life 1                                          the same films drawn with life, with their surprise beats

For each film its stored play.json goes through today's player on its own setting, and play() is called twice for the same frames: both must give the same.
The films stand in ../build/bench-films.txt, written by the first run, so films made later do not change the bench. --films FILE takes another list.
A stored play.json is read as it is: made again from its shots.json, 27 of them come out different."""
import argparse, json, re, shutil, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "adapters")]
import core, batch_facts, batch_film as F, batch_play as P, shots as S, studio

FILMS = ROOT.parent / "build/bench-films.txt"
SIDE = 16  # films measured at the same time. The measure is one node process each
TWICE = """import { play } from "./player"
import { BOARD } from "./board"
import data from "./play.json"
import voice from "./voice.json"
const one: any = play(BOARD, data as any, voice as any), two: any = play(BOARD, data as any, voice as any), last = (data as any).frames - 1
const wanted = [...Array(41).keys()].map((i) => Math.round((i * last) / 40)), odd: number[] = []
const seen = (film: any, f: number) => JSON.stringify([film.camAt(f), film.spots(f)])
for (const f of wanted) seen(one, f)
for (const f of [...wanted].reverse()) if (seen(one, f) !== seen(two, f)) odd.push(f)
console.log(odd.length ? "TWICE differs at frames " + odd.reverse().join(", ") : "TWICE same")
"""


def stored():
    """The last built try of every film from a shot list, as run/slot/tN."""
    out = []
    for path in sorted((ROOT / "runs").glob("*/batch/state.json")):
        for slot, film in core.read(path)["films"].items():
            desks = sorted((p for p in (path.parent / slot).glob("t*/desk/play.json") if re.fullmatch(r"t\d+", p.parts[-3])), key=lambda p: p.stat().st_mtime)
            if desks and film.get("way") != "clips":
                own = path.parent / slot / f"t{film['tries']}/desk/play.json"; out.append(f"{path.parents[1].name}/{slot}/{(own if own.is_file() else desks[-1]).parts[-3]}")
    return out


def lively(play, film, life):
    """A stored play.json as the player would get it in a run with life."""
    beats = [dict(b, first_frame=round(b["start_s"] * F.FPS), last_frame=round(b["end_s"] * F.FPS) - 1, **({"voice_starts_frame": round(b["say_at"] * F.FPS)} if "say_at" in b else {})) for b in (film or {}).get("beats") or []]
    return dict(play, life=life, holds=S.holds(beats))


def parade(run, name, build, life=0):
    """The test film of a setting's board, kept in ../build/bench-parades with its own board and stage (line in the list: parade/RUN/NAME)."""
    here = ROOT.parent / "build/bench-parades" / name; frames = core.read(here / "play.json")["frames"]
    folder = F.stage(ROOT / "runs" / run / "brief.json", P.KEY, build, frames, P.SCENE, dict(bed="none", cues=[]), None, {x: here / x for x in ("stage.tsx", "board.tsx", "play.json")})
    if not (folder / "src/voice.json").is_file(): (folder / "src/voice.json").write_text('{"caps": []}', encoding="utf-8")
    if life: core.write_json(folder / "src/play.json", lively(core.read(here / "play.json"), None, life), replace=True)
    return folder, frames, "instagram"


def one(film, life=0):
    run, slot, turn = film.split("/"); test = run == "parade"
    if test: run, slot = slot, turn
    key, more = (P.KEY, []) if test else (slot, [S.CAPTIONS]); root = (ROOT / "runs" / run).resolve(); desk = root / "batch" / slot / turn / "desk"
    name = f"bench-{run}-{slot}"; build = studio.RUNTIME / "v3-local" / name
    try:
        folder, frames, platform = parade(run, slot, name, life) if test else batch_facts.staged(root, slot, desk, name)
        if life and not test: core.write_json(folder / "src/play.json", lively(core.read(desk / "play.json"), core.read(root / "batch/state.json")["films"].get(slot), life), replace=True)
        said = F.measure(folder, key, frames, platform, more, [])
        twice = P.node(folder, "twice", TWICE).strip().splitlines()[-1]
        said = " | ".join(re.sub(r"\s+", " ", x).strip() for x in said.splitlines()[1:] if x.strip()) if said.startswith("Under the app's") else re.sub(r"\s+", " ", said)[:600]
        return f"{film} {frames} frames: {said or 'clean'}" + ("" if twice == "TWICE same" else "; " + twice)
    except Exception as error:
        return f"{film}: NOT MEASURED, {type(error).__name__} {re.sub(chr(10), ' ', str(error))[:400]}"
    finally:
        shutil.rmtree(build, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("--out"); parser.add_argument("--films", default=str(FILMS)); parser.add_argument("--only", help="only films whose name holds this"); parser.add_argument("--life", type=float, default=0)
    a = parser.parse_args(); path, t0 = Path(a.films), time.time(); F.STEPS = None
    if not path.is_file():
        path.write_text("\n".join(stored()) + "\n", encoding="utf-8", newline=""); print(f"The list of films was written: {path}")
    films = [x.strip() for x in path.read_text(encoding="utf-8").splitlines() if x.strip() and (a.only or "") in x]
    with ThreadPoolExecutor(SIDE) as pool:
        lines = list(pool.map(lambda x: one(x, a.life), films))
    clean = sum(x.endswith(": clean") for x in lines); odd = sum("TWICE" in x for x in lines); lost = sum("NOT MEASURED" in x for x in lines)
    text = "\n".join(lines) + "\n"
    if a.out: Path(a.out).write_text(text, encoding="utf-8", newline="")
    else: print(text)
    print(f"{len(lines)} films, {clean} clean, {len(lines) - clean - lost} with something named, {odd} that differ when played twice, {lost} not measured, {time.time() - t0:.0f} s")
    return 1 if odd or lost else 0


if __name__ == "__main__":
    sys.exit(main())
