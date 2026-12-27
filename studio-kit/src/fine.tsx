import React, { useMemo } from "react";
import * as THREE from "three";
import type { V3 } from "./core";

/** The fine grade: helpers for a stage drawn with care. The same toon style as core.tsx (glossy toy parts, a dark outline), with more craft:
 *  parts that sit ON a body's surface, limbs that meet at their joints, painted textures, a ground that is alive.
 *  The rules for using it are in FINE.md. Everything is a pure function of its inputs: nothing here moves by itself. */
const PI = Math.PI, sin = Math.sin, cos = Math.cos;
/** a fixed random number 0..1 for n: the same film every time */
export const rnd = (n: number) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
const mixN = (a: number, b: number, t: number) => a + (b - a) * t;

// ---------------------------------------------------------------- ink outline, as in core.tsx
const inks = new Map<string, THREE.Material>();
/** the dark toon outline as a material: a second mesh of the same shape drawn inside out. <mesh geometry={g} material={ink(0.016)} /> */
export const ink = (w: number, c = "#3A2114") => { const key = w + c; if (!inks.has(key)) { const m = new THREE.MeshBasicMaterial({ color: c, side: THREE.BackSide });
  m.onBeforeCompile = (s) => { s.vertexShader = s.vertexShader.replace("#include <begin_vertex>", `vec3 transformed = position; float sc = length((modelMatrix * vec4(normalize(normal), 0.0)).xyz); transformed += normalize(normal) * ${w.toFixed(4)} / max(sc, 0.05);`); };
  m.customProgramCacheKey = () => key; inks.set(key, m); } return inks.get(key)!; };

// ---------------------------------------------------------------- painted textures
const made = new Map<string, THREE.Texture>();
/** a texture painted in code, made once by name. Call it while drawing (it needs the browser): paint("moss", 256, 256, (x, w, h) => {...}) */
export const paint = (name: string, w: number, h: number, draw: (x: CanvasRenderingContext2D, w: number, h: number) => void) => { if (!made.has(name)) { const c = document.createElement("canvas"); c.width = w; c.height = h; draw(c.getContext("2d")!, w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; made.set(name, t); } return made.get(name)!; };
/** many short brush strokes on a canvas: count, colours, [shortest, longest], [thinnest, widest], lean in radians, seed */
export const strokes = (x: CanvasRenderingContext2D, w: number, h: number, n: number, colors: string[], len: [number, number], wide: [number, number], lean: number, seed: number) => {
  for (let i = 0; i < n; i++) { const px = rnd(seed + i) * w, py = rnd(seed + i * 3.1) * h, l = mixN(len[0], len[1], rnd(seed + i * 7.7)), a = (rnd(seed + i * 5.3) - 0.5) * lean;
    x.strokeStyle = colors[i % colors.length]; x.globalAlpha = 0.25 + rnd(seed + i * 9.1) * 0.5; x.lineWidth = mixN(wide[0], wide[1], rnd(seed + i * 2.3)); x.lineCap = "round";
    x.beginPath(); x.moveTo(px, py); x.lineTo(px + sin(a) * l, py - cos(a) * l); x.stroke(); } x.globalAlpha = 1; };
/** wood grain: wood("plank", base, dark, light) */
export const wood = (name: string, base: string, dark: string, light: string) => paint(name, 512, 512, (x, w, h) => { x.fillStyle = base; x.fillRect(0, 0, w, h);
  strokes(x, w, h, 520, [dark, light, dark], [120, 420], [1, 4], 0.05, 3); for (let i = 0; i < 4; i++) { x.strokeStyle = dark; x.globalAlpha = 0.5; x.lineWidth = 3; x.beginPath(); x.ellipse(rnd(i + 40) * w, rnd(i + 50) * h, 9, 22, 0, 0, PI * 2); x.stroke(); } x.globalAlpha = 1; });
/** tree bark */
export const bark = () => paint("bark", 512, 512, (x, w, h) => { x.fillStyle = "#6E4428"; x.fillRect(0, 0, w, h); strokes(x, w, h, 700, ["#4A2A16", "#8B5B37", "#553119"], [60, 260], [3, 9], 0.12, 11); strokes(x, w, h, 80, ["#3B200F"], [10, 40], [2, 4], 3, 17); });
/** the cut end of a log: year rings and cracks */
export const rings = () => paint("rings", 256, 256, (x, w, h) => { x.fillStyle = "#5B371F"; x.fillRect(0, 0, w, h); x.fillStyle = "#F3CB93"; x.beginPath(); x.arc(w / 2, h / 2, 112, 0, PI * 2); x.fill();
  for (let r = 10; r < 110; r += 9 + rnd(r) * 5) { x.strokeStyle = "#C9915A"; x.globalAlpha = 0.75; x.lineWidth = 2 + rnd(r + 1) * 2; x.beginPath(); for (let a = 0; a <= 64; a++) { const t = (a / 64) * PI * 2, q = r + sin(t * 3 + r) * 2.2; a ? x.lineTo(w / 2 + cos(t) * q, h / 2 + sin(t) * q) : x.moveTo(w / 2 + q, h / 2); } x.stroke(); }
  x.globalAlpha = 0.6; x.strokeStyle = "#A06A3A"; x.lineWidth = 2; for (let i = 0; i < 5; i++) { const t = rnd(i + 3) * PI * 2; x.beginPath(); x.moveTo(w / 2 + cos(t) * 8, h / 2 + sin(t) * 8); x.lineTo(w / 2 + cos(t) * (60 + rnd(i) * 45), h / 2 + sin(t) * (60 + rnd(i) * 45)); x.stroke(); }
  x.globalAlpha = 1; x.fillStyle = "#B47A45"; x.beginPath(); x.arc(w / 2, h / 2, 6, 0, PI * 2); x.fill(); });
/** painted grass for the ground under a Lawn */
export const grass = () => paint("grass", 1024, 1024, (x, w, h) => { x.fillStyle = "#79D447"; x.fillRect(0, 0, w, h); strokes(x, w, h, 9000, ["#5FC036", "#93E65C", "#52B22F", "#A6F06C"], [8, 22], [2, 4], 0.9, 23);
  for (let i = 0; i < 260; i++) { x.fillStyle = i % 3 ? "#4FAE2E" : "#B8F57C"; x.globalAlpha = 0.5; x.beginPath(); x.arc(rnd(i + 900) * w, rnd(i + 950) * h, 3 + rnd(i) * 5, 0, PI * 2); x.fill(); } x.globalAlpha = 1; });
/** sand with ripples */
export const sand = () => paint("sand", 512, 512, (x, w, h) => { x.fillStyle = "#F4CC72"; x.fillRect(0, 0, w, h); for (let i = 0; i < 46; i++) { x.strokeStyle = i % 2 ? "#E7B85A" : "#FBDD92"; x.globalAlpha = 0.55; x.lineWidth = 3; x.beginPath(); for (let px = 0; px <= w; px += 16) { const y = (i / 46) * h + sin(px * 0.03 + i) * 7; px ? x.lineTo(px, y) : x.moveTo(px, y); } x.stroke(); } x.globalAlpha = 1; });
/** pine needles, also good for hedges and bushes when tinted */
export const needles = () => paint("needles", 512, 512, (x, w, h) => { x.fillStyle = "#2E979E"; x.fillRect(0, 0, w, h); strokes(x, w, h, 2600, ["#237E85", "#4FBDC2", "#1F7077", "#66CCD0"], [10, 26], [2, 4], 1.4, 31); });

// ---------------------------------------------------------------- one drawn part
export type FineProps = { g: THREE.BufferGeometry; c?: string; map?: THREE.Texture; p?: V3; r?: V3; s?: V3 | number; o?: number; rough?: number; metal?: number; shadow?: boolean; vc?: boolean; q?: THREE.Quaternion; rep?: [number, number]; flat?: boolean };
/** one part in the fine grade: like Part of core.tsx, and it takes a painted texture (map, rep = how often it repeats), a quaternion q, or flat for an unlit face */
export const Fine: React.FC<FineProps> = ({ g, c = "#fff", map, p, r, s = 1, o = 0.016, rough = 0.5, metal = 0, shadow = true, vc, q, rep, flat }) => { const m = useMemo(() => { if (!map || !rep) return map; const t = map.clone(); t.repeat.set(rep[0], rep[1]); t.needsUpdate = true; return t; }, [map, rep?.[0], rep?.[1]]);
  return <group position={p} rotation={q ? undefined : r} quaternion={q} scale={s as number}><mesh geometry={g} castShadow={shadow} receiveShadow>{flat ? <meshBasicMaterial color={c} map={m} toneMapped={false} side={THREE.DoubleSide} /> : <meshStandardMaterial color={c} map={m} roughness={rough} metalness={metal} vertexColors={vc} side={THREE.DoubleSide} />}</mesh>{o > 0 && <mesh geometry={g} material={ink(o)} />}</group>; };
/** shapes at size 1: ball, cylinder, box, a rough stone, a five-sided cone */
export const SPH = new THREE.SphereGeometry(1, 48, 32), CYL = new THREE.CylinderGeometry(1, 1, 1, 48), BOX = new THREE.BoxGeometry(1, 1, 1), LOW = new THREE.IcosahedronGeometry(1, 1), CONE = new THREE.ConeGeometry(1, 1, 5);
/** a rounded limb from point a to point b, radius r: an arm from the shoulder to the elbow, a finger, a rope. Joints meet because both limbs share the point */
export const Limb: React.FC<{ a: V3; b: V3; r: number; c: string; o?: number; rough?: number }> = ({ a, b, r, c, o = 0.014, rough = 0.42 }) => { const [g, mid, q] = useMemo(() => { const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b);
  return [new THREE.CapsuleGeometry(r, A.distanceTo(B), 10, 22), A.clone().add(B).multiplyScalar(0.5), new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), B.clone().sub(A).normalize())] as const; }, [a.join(), b.join(), r]);
  return <Fine g={g} c={c} p={[mid.x, mid.y, mid.z]} q={q} o={o} rough={rough} />; };

// ---------------------------------------------------------------- a body, and parts that lie on its skin
/** 0 at both ends, 1 in the middle, round: the lower edge of an open mouth, the hem of a cap */
export const arc = (u: number) => Math.sqrt(Math.max(0, 1 - (2 * u - 1) ** 2));
/** A round body turned from its outline R(y), the radius at height y. surface(R) gives three tools:
 *  at(th, y, lift): a point on the skin; th = angle from the front in radians, y = height, lift = how far above the skin.
 *  patch(th0, th1, top, bottom, lift): a piece of skin between two angles and two curves of height (functions of u, 0..1 across): a mouth, a tongue, a strap, a badge, a patch of fur.
 *  body(y0, y1, top, bottom): the body itself, coloured from the top colour to the bottom colour; draw it with <Fine g={...} vc />.
 *  A part built with at() or patch() cannot poke out of the body or sink into it, in any pose that moves the whole body. */
export const surface = (R: (y: number) => number) => {
  const at = (th: number, y: number, lift = 0): V3 => [(R(y) + lift) * sin(th), y, (R(y) + lift) * cos(th)];
  const patch = (th0: number, th1: number, top: (u: number) => number, bottom: (u: number) => number, lift: number, nu = 28, nv = 8) => { const v: number[] = [], idx: number[] = [];
    for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { const u = i / nu; v.push(...at(mixN(th0, th1, u), mixN(top(u), bottom(u), j / nv), lift)); }
    for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = j * (nu + 1) + i; idx.push(a, a + nu + 1, a + 1, a + 1, a + nu + 1, a + nu + 2); }
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(v, 3)); g.setIndex(idx); g.computeVertexNormals(); return g; };
  const body = (y0: number, y1: number, top = "#FFFFFF", bottom = top, steps = 48) => { const g = new THREE.LatheGeometry(Array.from({ length: steps + 1 }, (_, i) => { const y = y0 + ((y1 - y0) * i) / steps; return new THREE.Vector2(Math.max(0.0005, R(y)), y); }), 96);
    const pos = g.attributes.position, col: number[] = [], a = new THREE.Color(top), b = new THREE.Color(bottom), c = new THREE.Color(), mid = y0 + (y1 - y0) * 0.5;
    for (let i = 0; i < pos.count; i++) { const t = Math.min(1, Math.max(0, (mid - pos.getY(i)) / (mid - y0))); c.copy(a).lerp(b, t * t * (3 - 2 * t)); col.push(c.r, c.g, c.b); }
    g.setAttribute("color", new THREE.Float32BufferAttribute(col, 3)); g.computeVertexNormals(); return g; };
  return { at, patch, body }; };

// ---------------------------------------------------------------- a ground that is alive
/** a lawn: n short blades on a round patch of radius r around `at`, with a few taller tufts. free(x, z) false keeps a spot bare (where someone stands, where a thing lies). Put the painted grass() on the ground under it */
export const Lawn: React.FC<{ r: number; at?: V3; n?: number; free?: (x: number, z: number) => boolean; colors?: string[] }> = ({ r, at = [0, 0, 0], n = 7000, free, colors = ["#6CCB3E", "#86DD52", "#62C238", "#93E65C", "#77D145"] }) => {
  const mesh = useMemo(() => { const im = new THREE.InstancedMesh(new THREE.ConeGeometry(0.016, 1, 3), new THREE.MeshStandardMaterial({ roughness: 0.9 }), n), o = new THREE.Object3D(), c = new THREE.Color(); let k = 0;
    for (let i = 0; i < n * 3 && k < n; i++) { const a = rnd(i) * PI * 2, d = Math.sqrt(rnd(i + 0.5)) * r, x = at[0] + sin(a) * d, z = at[2] + cos(a) * d; if (free && !free(x, z)) continue;
      const tuft = rnd(Math.floor(x * 1.3) * 13.7 + Math.floor(z * 1.3) * 7.1) > 0.86, h = (0.045 + rnd(i + 2) * 0.07) * (tuft ? 2.6 : 1);
      o.position.set(x, at[1] + h / 2, z); o.scale.set(1 + rnd(i + 4), h, 1 + rnd(i + 5)); o.rotation.set((rnd(i + 6) - 0.5) * 0.5, rnd(i + 7) * 6, (rnd(i + 8) - 0.5) * 0.5 + 0.12); o.updateMatrix(); im.setMatrixAt(k, o.matrix);
      im.setColorAt(k, c.set(colors[i % colors.length])); k++; } im.count = k; im.receiveShadow = true; return im; }, [r, n, at.join(), colors.join()]);
  return <primitive object={mesh} />; };
/** one small flower with a stem, a leaf and five petals: <Flower p c="#FF8FB8" /> */
export const Flower: React.FC<{ p: V3; c: string; s?: number }> = ({ p, c, s = 1 }) => <group position={p} scale={s} rotation={[0, p[0] * 7, 0.08]}><Fine g={CYL} c="#3E9A2E" s={[0.012, 0.24, 0.012]} p={[0, 0.12, 0]} o={0.005} shadow={false} />
  <Fine g={SPH} c="#4FAE2C" s={[0.06, 0.012, 0.03]} p={[0.045, 0.09, 0]} r={[0, 0, 0.5]} o={0} shadow={false} />{[0, 1, 2, 3, 4].map((i) => <Fine key={i} g={SPH} c={c} s={[0.042, 0.012, 0.028]} p={[sin(i * 1.257) * 0.04, 0.245, cos(i * 1.257) * 0.04]} r={[0, i * 1.257 + PI / 2, 0]} o={0.005} rough={0.6} shadow={false} />)}<Fine g={SPH} c="#FFD23A" s={0.022} p={[0, 0.252, 0]} o={0.004} shadow={false} /></group>;
/** a soft cloud, for far away and high up: <Cloud p={[-24, 13, -75]} s={4} /> */
export const Cloud: React.FC<{ p: V3; s: number }> = ({ p, s }) => <group position={p} scale={s}>{[[0, 0, 1], [0.9, -0.1, 0.75], [-0.95, -0.12, 0.7], [0.4, 0.35, 0.7], [-0.4, 0.3, 0.62], [1.6, -0.22, 0.45], [-1.65, -0.25, 0.4]].map(([x, y, r], i) => <Fine key={i} g={SPH} c={i % 2 ? "#FFFFFF" : "#F4FAFF"} s={[r, r * 0.72, r * 0.6]} p={[x, y, 0]} o={0} flat shadow={false} />)}</group>;
/** painted words on a flat face, s = [width, height]. For a sign, a board, a tag: <Words text="OPEN" s={[1.2, 0.4]} p={[0, 1, 0.08]} /> */
export const Words: React.FC<{ text: string; s: [number, number]; p?: V3; r?: V3; color?: string; edge?: string }> = ({ text, s, p, r, color = "#FFF6DF", edge = "#4A2810" }) => { const map = useMemo(() => { const w = 1024, h = Math.round((1024 * s[1]) / s[0]), c = document.createElement("canvas"); c.width = w; c.height = h; const x = c.getContext("2d")!;
  let size = h * 0.8; x.font = `800 ${size}px BalooL`; while (x.measureText(text).width > w * 0.92) { size -= 4; x.font = `800 ${size}px BalooL`; }
  x.textAlign = "center"; x.textBaseline = "middle"; x.lineJoin = "round"; x.lineWidth = size * 0.2; x.strokeStyle = edge; x.strokeText(text, w / 2, h * 0.56); x.fillStyle = color; x.fillText(text, w / 2, h * 0.56);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }, [text, s[0], s[1], color, edge]);
  return <mesh userData={{ words: true }} position={p} rotation={r}><planeGeometry args={s} /><meshBasicMaterial map={map} transparent toneMapped={false} /></mesh>; };
