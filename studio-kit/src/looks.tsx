import React, { createContext } from "react";
import * as THREE from "three";
import { Freeze, getInputProps, useCurrentFrame } from "remotion";
import { drawPass, Plan } from "./looks-pass";
import { GRADE, POST, grade } from "./looks-post";
import { voxelize } from "./looks-voxel";
import { albedo, goochMat, heatMat, holes, isoMat, lowGeo, lowMat, own, paperMat, plainMat, ps1Mat, tintOf, toonMat, velvetMat } from "./looks-mat";

/** The looks a finished 3D scene can wear: the 23 of the catalogue (references/looks/threejs), and clay from before it. A look is one row of LOOKS. It reaches every shape of every setting:
 *  those made with Part and Fine, and those a setting made by itself. No look at all touches nothing: the setting as it was made.
 *  Two ways a look is put on. In place (pbr, clay): one walk over the scene before each frame changes numbers of lights and materials (Row). All others draw the frame themselves (Rig in core.tsx
 *  hands it over): the setting's materials are swapped for the look's while the frame is drawn, and one shader writes the picture (looks-pass.tsx, looks-mat.tsx, looks-post.tsx).
 *  Row: rough: a material that was 0 becomes the first number, one that was 1 the second. metal, key, fill, rim, env: times what the setting had
 *  (key = the light with the shadows, rim = the other lamps, fill = the light from all sides, env = reflections). ink: keep the dark outline.
 *  lumps: how many metres a surface goes up and down, as if pressed by a thumb. A pattern that is the same all over (leaves, grass, hair) becomes one clear colour. Words, faces and pictures always stay.
 *  Look: bare: grass and other small things set out by the hundred are left out, a line round every blade is only noise (a crown of large leaves is no such thing and stays). every: a picture stands for this many frames, the captions never do. boil: what a hand draws (strokes, washes) is drawn anew every this many frames. low: fewer corners (cells along a shape).
 *  A new look goes into LOOKS of scripts/core.py too, and is offered only once it was seen moving on a finished film (READY there) */
type Row = { rough?: [number, number]; metal?: number; key?: number; fill?: number; rim?: number; env?: number; ink?: boolean; lumps?: number };
type Look = { row?: Row; every?: number; boil?: number; ink?: boolean; bare?: boolean; mono?: boolean; voxel?: boolean; base?: "albedo"; mat?: (o: any, mesh: any) => THREE.Material | null; low?: number; cam?: "ortho"; plan?: Plan };
const CLAY: Row = { rough: [0.82, 1], metal: 0, key: 1.02, fill: 1.16, rim: 0.8, env: 0.6, ink: false, lumps: 0.03 };
const PRISTINE: Row = { rough: [0.06, 0.6], metal: 1, key: 1.12, fill: 0.62, rim: 1.4, env: 1.9, ink: false, lumps: 0 };
const hand = (name: string, every = 2, boil = 8): Look => ({ base: POST[name].base, plan: POST[name], bare: true, every, boil });
const lined = (name: string): Look => ({ base: POST[name].base, plan: POST[name], bare: true });
const LOOKS: Record<string, Look> = {
  pbr: { row: PRISTINE },
  lowpoly: { low: 5, mat: lowMat, plan: { normals: false } },
  toon: { ink: true, mat: toonMat, row: { key: 1.15, fill: 0.5 }, plan: { normals: false } },
  gooch: { bare: true, mat: goochMat, plan: { post: "void main(){ gl_FragColor=vec4(mix(col(vUv),vec3(.04,.04,.08),edge(vUv,1.2)),1.); }" } },
  voxel: { voxel: true, bare: true, plan: { post: "void main(){ gl_FragColor=vec4(col(vUv)*(1.-.22*edge(vUv,1.)),1.); }" } },
  velvet: { mat: velvetMat, row: { key: 0.9, fill: 0.7, env: 0.8 }, plan: { normals: false } },
  paper: { low: 5, mat: paperMat, row: { key: 1, fill: 1.12 }, plan: { flat: true, post: "void main(){ vec3 c=col(vUv); vec2 p=vUv*res; c=mix(c,vec3(.6,.55,.49),edgeN(vUv,1.1)*.3); c*=.95+.08*fbm(p*.55); c*=vec3(1.,.99,.96); gl_FragColor=vec4(c,1.); }" } },
  iso: { cam: "ortho", mat: isoMat, plan: { normals: false, post: "void main(){ vec2 uv=vUv; if(cover(uv)<.5){ for(int i=1;i<=40;i++){ vec2 q=vUv+vec2(0.,float(i)*.012); if(q.y<1.&&cover(q)>.5){ uv=q+vec2(0.,.004); break; } } vec3 s=vec3(0.); for(int j=0;j<9;j++) s+=col(vec2(clamp(uv.x+(float(j)-4.)*.035,0.,1.),uv.y)); gl_FragColor=vec4(s/9.,1.); return; } gl_FragColor=vec4(col(uv),1.); }" } },  // without perspective the ground ends before the lower edge: it is drawn on downwards
  flat: { mat: plainMat, plan: { light: "shadow", post: "void main(){ vec3 c=col(vUv)*mix(vec3(1.),mood,.6); float up=smoothstep(.7,.85,wnrm(vUv).y); c*=1.-.2*(1.-texture2D(tLight,vUv).r)*up*cover(vUv); gl_FragColor=vec4(c,1.); }" } },
  ps1: { low: 6, mat: ps1Mat, plan: { normals: false, post: "void main(){ vec2 cell=floor(vUv*res/4.); vec3 c=col((cell+.5)*4./res); c=floor(c*15.+bayer4(cell))/15.; gl_FragColor=vec4(c,1.); }" } },
  moebius: hand("moebius"),
  sketch: hand("sketch"),
  dither: lined("dither"),
  pixel: lined("pixel"),
  watercolor: hand("watercolor"),
  oil: { plan: POST.oil, every: 2, boil: 8 },
  halftone: lined("halftone"),
  crt: { ink: true, plan: POST.crt },
  engrave: lined("engrave"),
  sumie: hand("sumie"),
  chalk: hand("chalk"),
  noir: { ink: true, row: { key: 1.35, fill: 0.45, rim: 0.4 }, plan: POST.noir },
  thermal: { bare: true, mono: true, mat: heatMat, plan: POST.thermal },
  clay: { row: CLAY, every: 2 },
  pristine: { row: PRISTINE },
};
let look: Look | undefined, worn: Row | undefined, lit = false;
/** puts a look on everything this film draws */
export const wear = (name?: string, light = false) => { lit = light && !name; if (name && !LOOKS[name]) throw new Error(`No look is called ${name}`); look = name ? LOOKS[name] : undefined;
  if (look?.plan && typeof document !== "undefined" && (getInputProps() as { plain?: boolean }).plain) look = undefined;  // frames drawn to check the staging (stills.mjs ... plain) show the setting as it was made. Outside a browser (the measures that run a shot list in node) nothing is drawn and nothing is asked: Remotion would answer with warnings
  worn = look?.row; };
/** true when the look draws the frame itself */
export const takes = () => !!look?.plan;
/** true when light is laid over the finished picture (light.tsx): only in a film without a look */
export const glows = () => lit;

/** a number of a light or a material: what the setting gave it is remembered, also when the setting changes it later */
const given = new WeakMap<object, Record<string, [number, number]>>();
const turn = (o: any, key: string, make: (n: number) => number) => { const all = given.get(o) ?? {}, was = all[key], base = was && was[1] === o[key] ? was[0] : o[key], next = make(base); given.set(o, { ...all, [key]: [base, next] }); if (o[key] !== next) o[key] = next; };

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
/** the dark outline of core.tsx and fine.tsx: the same shape drawn inside out */
export const isInk = (o: any) => { const m = Array.isArray(o.material) ? o.material[0] : o.material; return !!m?.isMeshBasicMaterial && m.side === THREE.BackSide && m.customProgramCacheKey !== THREE.Material.prototype.customProgramCacheKey; };
/** the walk: called just before a frame is drawn */
export const dressed = (scene: THREE.Scene) => { const L = worn; if (!L) return; const seen = new Set<THREE.Material>(), R = L.rough;
  turn(scene, "environmentIntensity", (n) => n * (L.env ?? 1));
  scene.traverse((o: any) => {
    if (o.isLight) return void (o.isPointLight || o.isSpotLight ? 0 : turn(o, "intensity", (n) => n * (o.isDirectionalLight ? (o.castShadow ? L.key ?? 1 : L.rim ?? 1) : L.fill ?? 1)));
    if (!o.isMesh || !R || takes()) return; const list: any[] = Array.isArray(o.material) ? o.material : [o.material];
    if (isInk(o)) { o.visible = !!L.ink; return; }
    for (const m of list) { if (!m?.isMeshStandardMaterial || seen.has(m)) continue; seen.add(m);
      if (m.map && !m.transparent && !met.has(m) && (m.roughness < 0.68 || m.roughness >= 0.84)) { const c = tintOf(m.map); if (c) { m.map = null; m.color.multiply(c); m.needsUpdate = true; } }
      const dark = m.map ? 1 : Math.max(m.color.r, m.color.g, m.color.b), least = dark < 0.09 ? 0.4 : 0;  // black hair that shines like a ball is a helmet
      turn(m, "roughness", (n) => (n >= 0.84 ? Math.max(n, R[1]) : Math.max(least, R[0] + (R[1] - R[0]) * n)));  // what is dull by nature, a lawn or a road, stays dull
      turn(m, "metalness", (n) => n * (L.metal ?? 1));
      if (!met.has(m)) { met.add(m); if (L.lumps && !o.isInstancedMesh) pressedIn(m, L.lumps); m.needsUpdate = true; } }
  }); };

// ---- a look that draws the frame itself
const flatCam = new THREE.OrthographicCamera();
/** the same view without perspective: what is far is as large as what is near */
const flatView = (c: THREE.PerspectiveCamera) => { const D = (c.userData.focus as number) || 5, h = (Math.tan((c.fov * Math.PI) / 360) * D) / c.zoom, o = flatCam; o.left = -h * c.aspect; o.right = h * c.aspect; o.top = h; o.bottom = -h; o.near = c.near; o.far = c.far;
  c.matrixWorld.decompose(o.position, o.quaternion, o.scale); const v = c.view; if (v?.enabled) o.setViewOffset(v.fullWidth, v.fullHeight, v.offsetX, v.offsetY, v.width, v.height); else o.clearViewOffset();
  o.updateProjectionMatrix(); o.updateMatrixWorld(true); o.userData.focus = D; o.userData.grain = c.userData.grain; return o; };
/** a see-through thing that is no solid sheet: a glow, smoke, words on a clear sheet. Water and glass, clear all over, are solid */
const sheet = (m: any) => !!m && (m.blending === THREE.AdditiveBlending || (m.transparent && (m.opacity < 0.5 || !!m.alphaMap || (!!m.map && holes(m.map)))));
/** water, glass: clear all over and nearly solid. It hides what is under it, also from the lines */
const pane = (m: any) => !!m && m.transparent && m.opacity >= 0.5 && !sheet(m);
const thin = (m: any) => !!m && (sheet(m) || (m.depthWrite === false && !pane(m)));
export const soft = (o: any) => { const list: any[] = Array.isArray(o.material) ? o.material : [o.material]; return list.some(thin); };
/** what has no place in the pictures of facing and light: glows, smoke, lines, see-through things, the dark outline */
const apart = (o: any) => o.isSprite || o.isPoints || o.isLine || (o.isMesh && (isInk(o) || soft(o)));
/** grass, leaves, pebbles: a thing set out by the hundred whose single piece is small in the picture. A crown of large leaves is not one */
const one = new THREE.Matrix4(), sizes = new WeakMap<object, { v: number; r: number }>();
export const fluff = (o: any, cam: any) => { if (!o.isInstancedMesh || o.count <= 200 || o.userData.cubes) return false; const had = sizes.get(o), v = o.instanceMatrix.version + o.count * 1e6; let r = had && had.v === v ? had.r : undefined;
  if (r === undefined) { if (!o.geometry.boundingBox) o.geometry.computeBoundingBox(); const size = o.geometry.boundingBox.getSize(new THREE.Vector3()), e = one.elements; let sum = 0; const n = Math.min(12, o.count);
    for (let i = 0; i < n; i++) { o.getMatrixAt(Math.floor((i * o.count) / n), one); sum += Math.max(size.x * Math.hypot(e[0], e[1], e[2]), size.y * Math.hypot(e[4], e[5], e[6]), size.z * Math.hypot(e[8], e[9], e[10])); }  // how long one piece is, as it is set out
    r = sum / n / 2; sizes.set(o, { v, r }); }
  const tall = (2 * ((cam.userData.grain as number) || 5) * Math.tan(((cam.fov ?? 34) * Math.PI) / 360)) / (cam.zoom || 1); return r * o.matrixWorld.getMaxScaleOnAxis() < tall * 0.035; };
/** draws the frame in the look: Rig calls it in place of the usual drawing. Whatever happens on the way, the setting gets back what was its own */
export const draw = (s: { gl: THREE.WebGLRenderer; scene: THREE.Scene; camera: THREE.Camera }, frame: number) => { const L = look; if (!L?.plan) return; const back: (() => void)[] = [];
  try { s.scene.updateMatrixWorld(true);  // a look runs before three.js has placed the frame's things: without this a thing is where it was in the frame drawn before, and after a cut nowhere
    if (L.voxel) back.push(voxelize(s.scene, s.camera, (o) => isInk(o) || soft(o)));
    s.scene.traverse((o: any) => { if (!o.isMesh || !o.material) return;
      if (isInk(o)) { if (!L.ink && o.visible) { o.visible = false; back.push(() => { o.visible = true; }); } return; }
      if (L.bare && fluff(o, s.camera)) { if (o.visible) { o.visible = false; back.push(() => { o.visible = true; }); } return; }
      if (L.mono && o.isInstancedMesh && o.instanceColor) { const tint = o.instanceColor; o.instanceColor = null; back.push(() => { o.instanceColor = tint; }); }  // warmth is no colour: a red flower is not hotter than a green leaf  // a line round every blade of grass is only noise: the painted ground stays
      const was = o.material, first: any = Array.isArray(was) ? was[0] : was;
      if (L.low && !o.isInstancedMesh && o.geometry && !own(first) && !(first?.map && !tintOf(first.map))) { const had = o.geometry, g = lowGeo(had, L.low); if (g !== had) { o.geometry = g; back.push(() => { o.geometry = had; }); } }  // a shape that carries a picture (a face, a sign) keeps its corners, or the picture is torn
      const pick = (m: any) => (own(m) ? null : L.mat?.(m, o) ?? (L.base === "albedo" ? albedo(m) : null)) ?? m, now = Array.isArray(was) ? was.map(pick) : pick(was);
      if (Array.isArray(was) ? now.some((m: any, i: number) => m !== was[i]) : now !== was) { o.material = now; back.push(() => { o.material = was; }); }
      for (const m of Array.isArray(now) ? now : [now]) { if (!m) continue;
        if (m.depthWrite && sheet(m)) { m.depthWrite = false; back.push(() => { m.depthWrite = true; }); }  // a see-through sheet must not leave its outline in the depth
        else if (!m.depthWrite && pane(m)) { m.depthWrite = true; back.push(() => { m.depthWrite = false; }); } }
    });
    drawPass(s.gl, s.scene, L.cam === "ortho" && (s.camera as any).isPerspectiveCamera ? flatView(s.camera as THREE.PerspectiveCamera) : s.camera, L.plan, Math.floor(frame / (L.boil ?? 1)) % 89, apart);
  } finally { for (const undo of back.reverse()) undo(); } };

/** the true frame, for what must not step with the picture (the captions) */
export const TrueFrame = createContext<number | null>(null);
/** a look that is moved on every second frame holds each picture for two */
export const Twos: React.FC<{ children: React.ReactNode }> = ({ children }) => { const f = useCurrentFrame(), n = look?.every ?? 1;
  return n > 1 ? <TrueFrame.Provider value={f}><Freeze frame={f - (f % n)}>{children}</Freeze></TrueFrame.Provider> : <>{children}</>; };
