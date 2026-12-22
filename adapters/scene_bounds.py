"""Measure a template's safe-area bounds from its own camera and write the slot's scene.json. No render, no browser.

  python -B -X utf8 adapters/scene_bounds.py RUN SLOT --template NAME [--config words.json] [--text 160,215,915,425] [--late 7:160,1385,915,1495]

The template exports camAt(frame) and spots(frame), the same functions it draws with. --text is the caption area in pixels,
--late moves it for one beat (number from 1)."""
import argparse, json, shutil, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
HOME = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HOME / "scripts"))
import core, production, studio

MEASURE = """
import * as THREE from "three"
import {projectBounds} from %s
import {camAt, spots} from "./scene"
const W=1080,H=1920
const N=%d, UI=%s, bad={}
const at=f=>{
  const c=camAt(f), camera=new THREE.PerspectiveCamera(c.fov??34,W/H,0.1,200)
  camera.position.set(...c.pos); camera.lookAt(...c.at); if(c.roll) camera.rotateZ(c.roll)
  const [z,up]=c.fit??[1,0]; camera.zoom=z; camera.setViewOffset(W,H,0,up*H,W,H)
  const targets=spots(f).map(s=>{const m=new THREE.Mesh(new THREE.BoxGeometry(s.w,s.h,0.05)); m.position.set(...s.c); m.quaternion.copy(camera.quaternion); return {id:s.id,kind:s.kind,object:m}})
  return {camera,targets}
}
for(let f=0;f<N;f++){ const {camera,targets}=at(f); camera.updateProjectionMatrix(); camera.updateMatrixWorld()
  for(const {id,object} of targets){ object.updateMatrixWorld(); const b=new THREE.Box3().setFromObject(object), xs=[], ys=[]
    for(let i=0;i<8;i++){ const v=new THREE.Vector3((i&1?b.max:b.min).x,(i&2?b.max:b.min).y,(i&4?b.max:b.min).z).project(camera); xs.push((1+v.x)/2); ys.push((1-v.y)/2) }
    const r=[Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys)], hit=UI.some(([l,t,x,y])=>!(r[2]<=l||r[0]>=x||r[3]<=t||r[1]>=y))||r[0]<0||r[2]>1||r[1]<0||r[3]>1
    if(hit) (bad[id]??=[]).push([f,...r.map((n,i)=>Math.round(n*(i%%2?H:W)))]) } }
if(Object.keys(bad).length){ for(const [id,l] of Object.entries(bad)){ let a=0; for(let i=1;i<=l.length;i++) if(i===l.length||l[i][0]!==l[i-1][0]+1){ const w=l.slice(a,i); console.error(`${id} frames ${w[0][0]} to ${w.at(-1)[0]}, worst left ${Math.min(...w.map(q=>q[1]))} top ${Math.min(...w.map(q=>q[2]))} right ${Math.max(...w.map(q=>q[3]))} bottom ${Math.max(...w.map(q=>q[4]))}`); a=i } } process.exit(3) }
console.log(JSON.stringify(projectBounds(THREE,N,at)))
"""


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("run"); p.add_argument("slot"); p.add_argument("--template", required=True); p.add_argument("--config", type=Path)
    p.add_argument("--text", default="160,215,915,425"); p.add_argument("--late", action="append", default=[]); p.add_argument("--contacts", required=True, help="frames where a hand, tool or thing touches something")
    a = p.parse_args()
    run = core.Run(a.run, snapshot=True)
    files, _, templates = production.catalog(run.b["brand"]); path, spec = templates[a.template]
    config = {**core.read(path / "defaults.json"), **(core.read(a.config) if a.config else {})}
    folder = studio.RUNTIME / "v3-local" / ("bounds-" + core.digest([a.run, a.slot, config])[:16]); (folder / "src").mkdir(parents=True, exist_ok=True)
    try:
        for name, file in files.items(): shutil.copyfile(file, folder / "src" / name)
        said = run.root / a.slot / "voice.json"  # before the voice exists the scene is drawn without its words
        (folder / "src/voice.json").write_text(said.read_text(encoding="utf-8") if said.is_file() else '{"caps": []}', encoding="utf-8")
        (folder / "src/scene.tsx").write_text((path / "scene.tsx").read_text(encoding="utf-8").replace("__CONFIG__", json.dumps(config, ensure_ascii=False)), encoding="utf-8")
        (folder / "src/measure.ts").write_text(MEASURE % (json.dumps((HOME / "scripts/projection.mjs").as_posix()), spec["frames"], json.dumps(production.ui_profile(run, run.slots[a.slot]["platform"])["blocked"])), encoding="utf-8")
        run_in = lambda *c: subprocess.run(list(map(str, c)), cwd=folder, capture_output=True, text=True, encoding="utf-8")
        built = run_in("node", studio.RUNTIME / "node_modules/esbuild/bin/esbuild", "src/measure.ts", "--bundle", "--platform=node", "--format=esm", "--outfile=measure.mjs",
                       "--jsx=automatic", "--log-level=error", "--banner:js=import{createRequire}from'module';const require=createRequire(import.meta.url);")
        core.check(built.returncode == 0, "Bundle failed. " + built.stderr[-900:])
        out = run_in("node", "measure.mjs")
        core.check(out.returncode != 3, "Under the app buttons or out of the picture (pixels):\n" + out.stderr)
        core.check(out.returncode == 0, "Measure failed. " + out.stderr[-900:])
        rows = json.loads(out.stdout.strip().splitlines()[-1])
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    plan = core.read(run.root / a.slot / "plan.json"); box = lambda t: [round(float(v) / s, 6) for v, s in zip(t.split(","), (1080, 1920, 1080, 1920))]
    late = {int(k): box(v) for k, v in (x.split(":") for x in a.late)}
    for i, beat in enumerate(plan["beats"], 1):
        if beat.get("caption"): rows.append(["text", round(beat["start_s"] * 30), round(beat["end_s"] * 30) - 1, *late.get(i, box(a.text))])
    versions = core.read(run.root / a.slot / "versions.json"); defaults = core.read(path / "defaults.json")
    scene = dict(direction=versions[plan["version"]]["direction"], template=a.template, pieces=spec["pieces"], mechanics=spec["mechanics"], frames=spec["frames"],
                 settings={k: v for k, v in config.items() if v != defaults[k]}, contacts=[int(x) for x in a.contacts.split(",") if x], bounds=rows)
    core.write_json(run.root / a.slot / "scene.json", scene, replace=True)
    print(json.dumps(dict(rows=len(rows), subjects=sorted({r[0] for r in rows}))))


if __name__ == "__main__":
    try: main()
    except (ValueError, KeyError, OSError) as error: sys.exit(f"HOLD {type(error).__name__} {error}")
