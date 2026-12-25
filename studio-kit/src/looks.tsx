import React, { createContext } from "react";
import * as THREE from "three";
import { Freeze, useCurrentFrame } from "remotion";

/** The looks a finished 3D scene can wear. A look is one row of this table and one walk over the scene just before each frame is drawn (Rig in core.tsx does it),
 *  so it reaches every shape: those made with Part and Fine, and those a setting made by itself. No look at all, or "toon", touches nothing.
 *  rough: a material that was 0 becomes the first number, one that was 1 the second. metal, key, fill, rim, env: times what the setting had
 *  (key = the light with the shadows, rim = the other lamps, fill = the light from all sides, env = reflections). ink: keep the dark outline.
 *  lumps: how many metres a surface goes up and down, as if pressed by a thumb. every: a picture stands for this many frames, the captions never do.
 *  A pattern that is the same all over (leaves, grass, hair) becomes one clear colour in every look. What people wear and boards of wood keep theirs, it tells who is who. Words, faces and pictures always stay.
 *  Fewer sides and flat faces ("low poly") were tried and left out: four blind viewers of four called it unfinished. A new look goes into LOOKS of scripts/core.py too, once two blind viewers passed it */
type Row = { rough: [number, number]; metal: number; key: number; fill: number; rim: number; env: number; ink: boolean; lumps: number; every: number; };
const TABLE: Record<string, Row> = {
  clay: { rough: [0.82, 1], metal: 0, key: 1.02, fill: 1.16, rim: 0.8, env: 0.6, ink: false, lumps: 0.03, every: 2 },
  pristine: { rough: [0.06, 0.6], metal: 1, key: 1.12, fill: 0.62, rim: 1.4, env: 1.9, ink: false, lumps: 0, every: 1 },
};
let worn: Row | undefined;
/** puts a look on everything this film draws */
export const wear = (name?: string) => { if (name && name !== "toon" && !TABLE[name]) throw new Error(`No look is called ${name}`); worn = name ? TABLE[name] : undefined; };

/** a number of a light or a material: what the setting gave it is remembered, also when the setting changes it later */
const given = new WeakMap<object, Record<string, [number, number]>>();
const turn = (o: any, key: string, make: (n: number) => number) => { const all = given.get(o) ?? {}, was = all[key], base = was && was[1] === o[key] ? was[0] : o[key], next = make(base); given.set(o, { ...all, [key]: [base, next] }); if (o[key] !== next) o[key] = next; };

/** the one colour of a pattern that is alike all over, or null for a picture, a face, a sign */
const tints = new WeakMap<object, THREE.Color | null>();
const tintOf = (t: THREE.Texture): THREE.Color | null => { const img: any = t.image; if (!img?.width) return null; const had = tints.get(img); if (had !== undefined) return had;
  const e = document.createElement("canvas"); e.width = e.height = 4; const x = e.getContext("2d", { willReadFrequently: true })!; x.imageSmoothingQuality = "high"; const mid = document.createElement("canvas"); mid.width = mid.height = 64; const y = mid.getContext("2d")!; y.imageSmoothingQuality = "high"; y.drawImage(img, 0, 0, 64, 64); x.drawImage(mid, 0, 0, 4, 4);
  const d = x.getImageData(0, 0, 4, 4).data, sum = [0, 0, 0]; let clear = false; for (let i = 0; i < 64; i += 4) { if (d[i + 3] < 250) clear = true; for (const j of [0, 1, 2]) sum[j] += d[i + j] / 16; }
  const all = y.getImageData(0, 0, 64, 64).data, bins = new Map<number, number[]>();  // the colour there is most of: the mean of green leaves and brown ones is mud
  for (let i = 0; i < all.length; i += 4) { const key = (all[i] >> 5) * 64 + (all[i + 1] >> 5) * 8 + (all[i + 2] >> 5), q = bins.get(key) ?? [0, 0, 0, 0]; bins.set(key, q); q[0] += all[i]; q[1] += all[i + 1]; q[2] += all[i + 2]; q[3]++; }
  const most = [...bins.values()].reduce((m, q) => (q[3] > m[3] ? q : m)), main = most.slice(0, 3).map((v) => v / most[3] / 255);
  let far = 0; for (let i = 0; i < 64; i += 4) far = Math.max(far, ...[0, 1, 2].map((j) => Math.abs(d[i + j] - sum[j]))); const out = clear || far > 34 ? null : new THREE.Color().setRGB(main[0], main[1], main[2], THREE.SRGBColorSpace); tints.set(img, out); return out; };

const NOISE = `varying vec3 vPressed;
float pressed1(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); vec4 a = vec4(0.0, 1.0, 57.0, 58.0) + dot(i, vec3(1.0, 57.0, 113.0)); vec4 b = a + 113.0;
  vec4 x = fract(sin(a) * 43758.5453), y = fract(sin(b) * 43758.5453), z = mix(x, y, f.z); vec2 w = mix(z.xz, z.yw, f.x); return mix(w.x, w.y, f.y); }
float pressed(vec3 p) { return pressed1(p * 10.0) + 0.38 * pressed1(p * 27.0 + 7.0); }
`;
const pressedIn = (m: THREE.MeshStandardMaterial, deep: number) => { m.onBeforeCompile = (s) => {
  s.vertexShader = "varying vec3 vPressed;\n" + s.vertexShader.replace("#include <begin_vertex>", "#include <begin_vertex>\nvPressed = position * vec3(length(modelMatrix[0].xyz), length(modelMatrix[1].xyz), length(modelMatrix[2].xyz));");
  s.fragmentShader = NOISE + s.fragmentShader.replace("#include <normal_fragment_maps>", `#include <normal_fragment_maps>
{ float h = pressed(vPressed) * ${deep.toFixed(4)}; vec3 px = dFdx(-vViewPosition), py = dFdy(-vViewPosition), r1 = cross(py, normal), r2 = cross(normal, px); float det = dot(px, r1);
  normal = normalize(abs(det) * normal - sign(det) * (dFdx(h) * r1 + dFdy(h) * r2)); }`); };
  m.customProgramCacheKey = () => "pressed" + deep; };

const met = new WeakSet<object>();
/** the walk: called just before a frame is drawn */
export const dressed = (scene: THREE.Scene) => { const L = worn; if (!L) return; const seen = new Set<THREE.Material>();
  turn(scene, "environmentIntensity", (n) => n * L.env);
  scene.traverse((o: any) => {
    if (o.isLight) return void (o.isPointLight || o.isSpotLight ? 0 : turn(o, "intensity", (n) => n * (o.isDirectionalLight ? (o.castShadow ? L.key : L.rim) : L.fill)));
    if (!o.isMesh) return; const list: any[] = Array.isArray(o.material) ? o.material : [o.material];
    if (list[0]?.isMeshBasicMaterial && list[0].side === THREE.BackSide && list[0].customProgramCacheKey !== THREE.Material.prototype.customProgramCacheKey) { o.visible = L.ink; return; }  // the dark outline of core.tsx and fine.tsx
    for (const m of list) { if (!m?.isMeshStandardMaterial || seen.has(m)) continue; seen.add(m);
      if (m.map && !m.transparent && !met.has(m) && (m.roughness < 0.68 || m.roughness >= 0.84)) { const c = tintOf(m.map); if (c) { m.map = null; m.color.multiply(c); m.needsUpdate = true; } }
      const dark = m.map ? 1 : Math.max(m.color.r, m.color.g, m.color.b), least = dark < 0.09 ? 0.4 : 0;  // black hair that shines like a ball is a helmet
      turn(m, "roughness", (n) => (n >= 0.84 ? Math.max(n, L.rough[1]) : Math.max(least, L.rough[0] + (L.rough[1] - L.rough[0]) * n)));  // what is dull by nature, a lawn or a road, stays dull
      turn(m, "metalness", (n) => n * L.metal);
      if (!met.has(m)) { met.add(m); if (L.lumps && !o.isInstancedMesh) pressedIn(m, L.lumps); m.needsUpdate = true; } }
  }); };

/** the true frame, for what must not step with the picture (the captions) */
export const TrueFrame = createContext<number | null>(null);
/** a look that is moved on every second frame holds each picture for two */
export const Twos: React.FC<{ children: React.ReactNode }> = ({ children }) => { const f = useCurrentFrame(), n = worn?.every ?? 1;
  return n > 1 ? <TrueFrame.Provider value={f}><Freeze frame={f - (f % n)}>{children}</Freeze></TrueFrame.Provider> : <>{children}</>; };
