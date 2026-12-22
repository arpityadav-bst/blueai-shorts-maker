const config = __CONFIG__
import React from "react";
import { AbsoluteFill, Easing, useCurrentFrame } from "remotion";
import { Bob, BobPose, Cactus, CactusPose } from "./cast";
import { Cam, G, Part, V3, bump, k, lerp, mixV, pop, shake, add } from "./core";
import { Tree } from "./world";
import { Chair, view, walk } from "./yt";
import { PI, SPOTS } from "./reel";
import { Axe, Hire, House, Log, Reach, TallPine } from "./village";
import { Altar, Coin, CrateTable, Dinner, FillRing, Fork, Ghost, Giant, GiantPose, HandCart, Puff, Stage } from "./friends";
import { Caps } from "./text";
import voice from "./voice.json";

/** "How a lonely guy becomes a whole village", 50 s at 30 fps, narrated. Every plan brings somebody, and nobody sits down until he gives up.
 *  One set: table in the middle, houses left, tree behind, the fight and the altar right. The camera check reads camAt and spots, the same numbers the drawing uses. */
void config;
export const LG_LEN = 1500;
/** first frame of each of the 16 beats */
const A = [0, 129, 243, 303, 357, 429, 564, 636, 693, 765, 885, 987, 1119, 1215, 1269, 1392, 1500];
const B = 1.2, S = 0.52, TREE: V3 = [0.1, 0, -3.1], SEAT: V3 = [-1.3, 0, 0], GUEST: V3 = [1.3, 0, 0], H1: V3 = [-3.9, 0, -0.7], H2: V3 = [-5.4, 0, -0.7], PINE: V3 = [3.75, 0, -0.2], G1: V3 = [4.1, 0, 1.8], G2: V3 = [6.5, 0, 1.8], ALTAR: V3 = [10, 0, -1.2];
const io = Easing.inOut(Easing.cubic), out = Easing.out(Easing.cubic), inn = Easing.in(Easing.quad), lin = Easing.linear, sin = Math.sin, abs = Math.abs;
const blend = (a: Cam, b: Cam, t: number): Cam => ({ pos: mixV(a.pos, b.pos, t), at: mixV(a.at, b.at, t), fov: 40 });
const beat = (f: number) => { let i = 0; while (i < 15 && f >= A[i + 1]) i++; return i; };

const TABLE = view([0.12, 1.15, 0], 4.05, [0.02, 0.27, 1]), CHAIR = view([0.14, 1.1, 0], 3.92, [0.03, 0.25, 1]);
const cam0 = (f: number): Cam => { const b = beat(f), t = f - A[b], n = A[b + 1] - A[b]; switch (b) {
  case 0: return blend(TABLE, CHAIR, k(t, 50, n, 0, 1, io));
  case 1: return blend(view([-3.05, 1.15, -0.2], 3.4, [0.1, 0.24, 1]), view([-3.0, 1.0, -0.1], 3.2, [0.08, 0.22, 1]), k(t, 40, 80, 0, 1, io));
  case 2: return blend(view([0.8, 1.2, 0.2], 4.05, [0.05, 0.27, 1]), view([2.5, 1.3, 0.2], 3.7, [0, 0.24, 1]), k(t, 12, 42, 0, 1, io));
  case 3: return view([-5.4, 1.2, -0.2], 4.1 - 0.1 * (t / n), [0.02, 0.24, 1]);
  case 4: return view([lerp(-1.35, 2.75, k(t, 4, 71, 0, 1, lin)), 1.05, 0.6], 3.35, [0, 0.22, 1]);
  case 5: return blend(view([-0.7, 0.95, -2.9], 2.75, [0, 0.6, 1]), view([-0.1, 3.75, -2], 8.8, [0.04, 0.3, 1]), k(t, 44, 98, 0, 1, io));
  case 6: return t < 44 ? view([5.7, 1.35, 0.6], 3.3, [-0.2, 0.3, 1]) : view([5.8, 1.0, -2], 3.4 - 0.3 * ((t - 44) / 28), [0, 0.16, 1]);
  case 7: return view([5.55, 1.25, 1.4], 4.0, [0, 0.24, 1]);
  case 8: return blend(view([5.5, 1.25, 1.4], 4.1, [0, 0.24, 1]), view([5.5, 1.25, 1.6], 4.0, [0, 0.22, 1]), k(t, 0, n, 0, 1, io));
  case 9: return blend(view([5.4, 1.2, 1.6], 4.0, [0, 0.24, 1]), view([5.6, 1.2, 1.6], 3.95, [0, 0.24, 1]), k(t, 52, 66, 0, 1, io));
  case 10: return t < 58 ? view([6.2, 1.9, -9], 6.4 - 0.5 * (t / 58), [-0.05, 0.2, 1]) : view([5.3, 1.15, 1.6], 3.5 - 0.2 * ((t - 58) / 44), [0, 0.2, 1]);
  case 11: return t < 82 ? blend(view([9.35, 1.7, 0], 4.9, [0.05, 0.24, 1]), view([9.75, 1.85, 0], 5.0, [0, 0.22, 1]), k(t, 46, 78, 0, 1, io)) : view([12.48, 1.6, 0.8], 5.5, [-0.1, 0.24, 1]);
  case 12: return view([0.6, 1.45, 0], 5.1 - 0.15 * (t / n), [0.02, 0.24, 1]);
  case 13: return view([-0.35, 1.2, 0], 3.3 - 0.2 * (t / n), [0.02, 0.24, 1]);
  case 14: return t < 44 ? view([1.0, 1.05, -1.95], 3.9, [1, 0.24, 0.14]) : blend(view([0.16, 1.2, 0], 4.05, [0.02, 0.25, 1]), view([0.16, 1.15, 0], 3.96, [0.02, 0.23, 1]), k(t, 50, 118, 0, 1, io));
  default: return blend(view([0.98, 1.6, 0], 5.35, [0.02, 0.24, 1]), view([0.7, 2.7, -0.6], 7.1, [0.02, 0.2, 1]), k(t, 30, 100, 0, 1, io)); } };
export const camAt = (f: number): Cam => { const c = cam0(f), q = add(add(shake(f, A[7] + 10, 0.1), shake(f, A[11] + 58, 0.14)), shake(f, A[1] + 13, 0.06)); return { ...c, pos: add(c.pos, q), at: add(c.at, q) }; };

/** where the little ones and Bob are, shared by the drawing and the camera check */
const w1At = (f: number): V3 => { const b = beat(f), t = f - A[b];
  if (b === 1) return [H1[0], 0, lerp(-0.25, 0.95, k(t, 58, 78, 0, 1, io))];
  if (b === 2) return mixV([-0.75, 0, 1.35], [PINE[0] - 1.0, 0, 0.35], k(t, 0, 36, 0, 1, lin));
  if (b === 7) return [4.4, 0, 2.0]; return G1; };
const w2At = (f: number): V3 => { const b = beat(f), t = f - A[b]; if (b === 7) return [6.35, 0, 2.0]; return b === 4 ? [cartX(f) - 1.25, 0, 1.45] : G2; };
const cartX = (f: number) => lerp(-1.75, 3.0, k(f - A[4], 0, 72, 0, 1, lin));
const bobAt = (f: number): V3 => { const b = beat(f), t = f - A[b]; switch (b) {
  case 0: case 12: case 13: case 14: case 15: return [SEAT[0], 0.26, 0];
  case 1: return [-2.35, 0, 0.1]; case 2: case 4: return [0.35, 0, -1.05]; case 3: return [-6.75, 0, 0.2];
  case 5: return mixV([-1.35, 0, -2.6], [-3.0, 0, -1.3], k(t, 62, 74, 0, 1, out));
  case 6: return [5.0, 0, 0.6]; case 7: return [5.4, 0, 1.2]; case 8: return [5.3, 0, 1.0];
  case 9: return [t < 56 ? lerp(5.3, 5.0, k(t, 0, 12)) : lerp(5.0, 5.6, k(t, 58, 70)), 0, 1.45];
  case 10: return [5.3, 0, 1.3]; case 11: return [7.55, 0, 0.5]; default: return [0, 0, 0]; } };
const heroAt = (f: number): V3 => { const b = beat(f), t = f - A[b]; return b === 11 ? (t < 82 ? [ALTAR[0], lerp(0.43, 0, k(t, 72, 78)), lerp(-1.5, 0.75, k(t, 58, 80, 0, 1, io))] : [10.4, 0, 0.6]) : [b === 15 ? 2.75 : 2.6, 0, b === 15 ? -0.25 : -0.5]; };
type Spot = { id: string; kind: "action" | "face" | "product"; c: V3; w: number; h: number };
export const spots = (f: number): Spot[] => { const b = beat(f), t = f - A[b], r: Spot[] = [], q = bobAt(f), face = (x: number, y: number, z: number, w = 0.95, h = 0.95) => r.push({ id: "bob", kind: "face", c: [x, y, z], w, h }), act = (id: string, c: V3, w: number, h: number) => r.push({ id, kind: "action", c, w, h });
  if (b === 0 || b === 13) face(q[0], 1.9, 0.3);
  if (b === 0) act("chair", [1.3, 0.9, 0], 0.85, 1.0);
  if (b === 1) { face(q[0], 1.6, 0.3); act("house", [H1[0], 0.8, 0], 1.2, 1.4); }
  if (b === 2) { const w = w1At(f); act("w1", [w[0], 0.55, w[2]], 0.6, 0.9); }
  if (b === 3) { face(q[0], 1.6, 0.4); act("house", [H2[0], 0.8, 0], 1.2, 1.4); }
  if (b === 4) r.push({ id: "name", kind: "product", c: [cartX(f), 0.67, 1.86], w: 1.4, h: 0.44 });
  if (b === 5) { if (t < 60) face(q[0], 1.6, q[2] + 0.3, 0.9, 0.8); else { const g = grown(f); act("tree", [TREE[0], 4.4 * g, TREE[2]], 4.2 * g, 5.6 * g); }; }
  if (b === 6) { if (t < 44) act("wave", [5.4, 1.5, 0.6], 1.5, 1.6); else act("mob", [5.8, 0.9, runZ(f, 0)], 1.2, 1.2); }
  if (b === 7) act("fight", [5.5, 1.0, 1.5], 2.4, 1.6);
  if (b === 8) { act("g1", [G1[0], 1.1, G1[2]], 1.0, 1.7); act("g2", [G2[0], 1.3, G2[2]], 1.0, 2.0); face(q[0], 1.6, 1.3); }
  if (b === 9) { face(q[0], 1.6, 1.8); act("ghost", t < 61 ? [G1[0], 0.9, G1[2]] : [6.3, 0.9, G2[2]], 0.9, 1.5); }
  if (b === 10) { if (t < 58) act("swarm", [6.2, 1.6, -9.5], 3.4, 2.4); else face(q[0], 1.6, 1.6); }
  if (b === 11) { const h = heroAt(f); if (t < 58) act("altar", [ALTAR[0], 2.0, -1.0], 2.2, 2.6); else act("hero", [h[0], 1.8 + h[1], h[2]], 1.4, 2.6); }
  if (b === 12) { act("hero", [2.6, 2.45, -0.4], 0.9, 0.95); face(q[0], 1.9, 0.3); }
  if (b === 14) { if (t < 44) act("tools", [1.4, 0.8, -2.1], 0.9, 1.3); else { face(q[0], 1.9, 0.3); act("chair", [1.3, 1.0, 0.1], 1.0, 1.2); } }
  if (b === 15) { act("table", [0.35, 1.2, 0], 3.6, 1.7); act("hero", [2.75, 1.9, 0], 0.9, 0.9); }
  return r; };

const Axed = () => <Axe s={1.45} p={[0, -0.55, 0.05]} r={[0, -PI / 2, PI]} />;
const LogArm = () => <group position={[0, -0.35, 0.1]}><Part g={G.cyl} c="#8C5A38" s={[0.13, 1.1, 0.13]} rough={0.8} /><Part g={G.cyl} c="#F0BE8A" s={[0.1, 1.12, 0.1]} o={0} /></group>;
/** a log that flies from a to b between frames t0 and t1 */
const Fly: React.FC<{ f: number; t0: number; t1: number; a: V3; b: V3; h?: number }> = ({ f, t0, t1, a, b, h = 0.8 }) => { if (f < t0 || f >= t1) return null; const t = (f - t0) / (t1 - t0), q = mixV(a, b, t); return <Log p={[q[0], q[1] + h * sin(PI * t), q[2]]} r={[0, 0.4, PI / 2 + t * 5]} />; };
const Seats: React.FC<{ wob?: number }> = ({ wob = 0 }) => <><Chair p={SEAT} ry={0.95} /><group position={GUEST} rotation={[0, 0, wob]}><Chair ry={-0.95} c="#D9893F" /></group><CrateTable /></>;
const Guard: React.FC<{ p: V3; ry?: number; pose?: GiantPose }> = ({ p, ry, pose }) => <Giant p={p} ry={ry} pose={pose} />;

/** the tree jumps up in eight steps, each on a landed log */
const FEED = [12, 25, 38, 50, 61, 71, 80, 88], SIZE = [0.045, 0.075, 0.115, 0.17, 0.26, 0.38, 0.52, 0.66, 0.8];
const grown = (f: number) => { if (f < A[5]) return SIZE[0]; const t = f - A[5]; let g = SIZE[0]; FEED.forEach((a, i) => { if (t >= a) g = lerp(SIZE[i], SIZE[i + 1], pop(t, a, 9)); }); return g; };
/** the first monsters: far dots, then right in front of him */
const runZ = (f: number, i: number) => { const t = f - A[6]; return t < 44 ? lerp(-27, -9, t / 44) - SPOTS[i][1] * 1.1 : lerp(-7, -1.2, (t - 44) / 28) - SPOTS[i][1] * 0.9; };
const rush = (f: number, i: number): CactusPose => { const t = f * 0.85 + i * 1.7; return { step: sin(t), y: abs(sin(t)) * 0.2, mouth: 0.9, arms: 0.9, lean: [0.16, 0, 0] }; };
const COINS: V3[] = [[4.75, 0.08, 2.75], [5.55, 0.08, 2.55], [6.0, 0.08, 2.95], [3.35, 0.08, 2.75], [5.05, 0.08, 3.15], [7.15, 0.08, 2.75], [4.3, 0.08, 3.05], [5.9, 0.08, 0.5], [4.5, 0.08, 0.4], [6.6, 0.08, 3.15], [3.7, 0.08, 0.9], [7.0, 0.08, 1.0]];

/** a rolling cloud with a fight inside it */
const Brawl: React.FC<{ f: number; p: V3; s: number }> = ({ f, p, s }) => s <= 0 ? null : <group position={[p[0], 0.62, p[2] + 0.25]} scale={s * (1 + 0.06 * sin(f * 1.3))}>{Array.from({ length: 13 }, (_, i) => { const a = i * 2.4 + f * 0.13, r = (i % 4) * 0.17; return <Part key={i} g={G.ball} c={i % 3 ? "#FFF0CC" : "#FFFFFF"} s={0.3 + (i % 3) * 0.07 + 0.04 * sin(f * 0.8 + i)} p={[Math.cos(a) * r * 1.2, sin(a) * r * 0.85, sin(i * 2) * 0.12]} o={0.022} oc="#C9A56A" rough={1} shadow={false} />; })}</group>;
const Fight: React.FC<{ f: number }> = ({ f }) => { const t = f - A[7], puff = k(t, 19, 27, 0, 1, out), swing = (a: number) => bump(t, a - 4, 10);
  const foe = (i: number, at: number, y: number, dz: number) => { const run = lerp(9.2 + i * 0.9, 7.1, Math.min(1, t / at)); if (t < at) return <Cactus key={i} pos={[run, 0, 1.6 + dz]} ry={-PI / 2 + 0.35} s={0.85} pose={rush(f, i)} />;
    const u = (t - at) / 16; return u > 1 ? null : <group key={i} position={[7.0 + u * 2.2, y * sin(PI * Math.min(1, u * 0.7)) + u * 1.4, 1.6 + dz]} rotation={[0, 0, -u * 9]}><Cactus s={0.85} ry={-0.6} pose={{ awe: 1, arms: 1 }} /></group>; };
  const flee = (t - 40) * 0.17;
  return <>
    <Bob pos={bobAt(f)} s={B} ry={1.0} pose={{ armR: [-2.6 + 2.0 * swing(12), 0, 0.2], armL: [0, 0, -1.0], lean: [0.25 * swing(12), 0, 0], mouth: 0.8, y: 0.12 * swing(12) }} hold={<LogArm />} />
    {t < 27 && [w1At(f), w2At(f)].map((p, i) => <Hire key={i} p={[p[0], 0.18 * bump(t, i ? 14 : 4, 10), p[2]]} ry={0.9} s={S} pose={{ armR: [-2.6 + 2.0 * swing(i ? 19 : 26), 0, 0.2], mouth: 0.8, step: sin(f * 0.7) * 0.3 }} axe={<LogArm />} />)}
    {foe(0, 12, 2.0, 0)}{foe(1, 19, 1.5, 0.5)}
    {t >= 8 && t < 26 && [0, 1].map((i) => <Cactus key={i} pos={[lerp(10.5, i ? 6.9 : 5.0, k(t, 8, 25, 0, 1, lin)), 1.1 * bump(t, 14, 13), 2.3 + i * 0.3]} ry={-PI / 2 + 0.3} s={0.9} pose={rush(f, i)} />)}
    {puff > 0 && [w1At(f), w2At(f)].map((p, i) => <Brawl key={i} f={f + i * 9} p={p} s={puff} />)}
    {puff > 0.3 && [0, 1, 2].map((i) => <group key={i} position={[(i % 2 ? 6.35 : 4.55) + Math.cos(t * 0.6 + i * 2.1) * 0.85, 0.75 + sin(t * 0.6 + i * 2.1) * 0.6, 2.7]} rotation={[0, 0, t * 0.7 + i]}>{i ? <Part g={G.cap} c={i > 1 ? "#C71F2B" : "#FFC93C"} s={[0.22, 0.24, 0.22]} /> : <LogArm />}</group>)}
    {t >= 40 && <Cactus pos={[6.9 + flee, 0.2 * abs(sin(f * 0.8)), 2.0]} ry={PI / 2 - 0.3} s={0.9} pose={{ step: sin(f * 0.9), awe: 1, arms: 1, mouth: 0.8 }} />}
    {t >= 34 && COINS.map((c, i) => { const u = k(t, 34 + (i % 5), 48 + (i % 5), 0, 1, lin), q = mixV([5.6, 1.0, 2.0], c, u); return <Coin key={i} p={[q[0], q[1] + 1.3 * sin(PI * u), q[2]]} r={[PI / 2 - 0.35 + (1 - u) * 9, 0, 0]} />; })}</>; };

const Camp: React.FC<{ f: number }> = ({ f }) => { const b = beat(f), t = f - A[b], back1 = b === 9 ? pop(t, 52, 10) : b > 9 ? 1 : 0, back2 = b === 9 ? pop(t, 106, 10) : b > 9 ? 1 : 0;
  const ring1 = b === 9 ? k(t, 14, 52, 0, 1, lin) : 0, ring2 = b === 9 ? k(t, 70, 106, 0, 1, lin) : 0, sad = b === 8 ? k(t, 26, 38) : 0, gulp = b === 10 ? t - 58 : -1;
  const pose: BobPose = b === 8 ? { mouth: lerp(0.8, 0.02, k(t, 12, 28)), armL: [0, 0, lerp(-1.6, -0.12, sad)], armR: [0, 0, lerp(1.6, 0.12, sad)], squash: 1 - 0.13 * sad, y: 0.1 * bump(t, 4, 8), look: [0, -sad] }
    : b === 9 ? { ...(t < 12 || (t >= 58 && t < 70) ? walk(f, 0.8) : {}), mouth: t > 52 && t < 60 ? 0.9 : t > 106 ? 1 : 0.1, armL: [0, 0, t > 106 ? -2.4 : -0.5], armR: [0, 0, t > 106 ? 2.4 : 0.5], y: 0.25 * bump(t, 107, 12), look: t < 58 ? [0.4, -0.8] : [0.4, -0.5] }
    : { mouth: gulp < 8 ? 0.5 : 0.05, armL: [0, 0, -0.35], armR: [0, 0, 0.35], look: [0, 0], squash: 1 - 0.06 * bump(gulp, 26, 10), y: 0.08 * bump(gulp, 2, 8) };
  const ry = b === 8 ? lerp(0, -0.55, k(t, 28, 36)) + 1.1 * k(t, 48, 56) : b === 9 ? (t < 56 ? -0.75 : 0.75) : lerp(0, -0.7, k(gulp, 8, 13)) + 1.4 * k(gulp, 22, 27) - 0.7 * k(gulp, 36, 41);
  const mate = (i: number, p: V3, s: number, at: number) => s > 0 && <Hire p={[p[0], b === 9 ? 0.35 * bump(t, at, 14) : 0, p[2]]} ry={b === 9 ? (i ? -0.3 : 0.3) : (i ? -1 : 1) * k(gulp, 8, 13) * 0.8} s={S * s} pose={{ mouth: b === 9 ? 0.9 : 0.05, armR: [0, 0, b === 9 ? 2.4 : 0.3], armL: [0, 0, b === 9 ? -2.4 : -0.3] }} />;
  return <>{COINS.map((c, i) => <Coin key={i} p={c} r={[PI / 2 - 0.35, 0, i]} />)}
    <Bob pos={bobAt(f)} s={B} ry={ry} pose={pose} />
    {b < 10 && back1 <= 0 && <Ghost f={f} p={G1} i={0} s={b === 8 ? k(t, 4, 14) : 1} sign={b === 8 ? pop(t, 18, 9) : 1} />}{b < 10 && back2 <= 0 && <Ghost f={f} p={G2} i={1} s={b === 8 ? k(t, 6, 16) : 1} sign={b === 8 ? pop(t, 24, 9) : 1} />}
    {b === 9 && t < 58 && <FillRing p={G1} v={ring1} r={0.72} />}{b === 9 && t >= 62 && t < 112 && <FillRing p={G2} v={ring2} r={0.72} />}
    {mate(0, G1, back1, 54)}{mate(1, G2, back2, 108)}<Puff f={f} at={A[9] + 51} p={[G1[0], 0.3, G1[2] + 0.4]} s={1.2} c="#FFE36B" /><Puff f={f} at={A[9] + 105} p={[G2[0], 0.3, G2[2] + 0.4]} s={1.2} c="#FFE36B" />
    {b === 8 && t < 16 && [G1, G2].map((p, i) => <Brawl key={i} f={f + i * 9} p={p} s={1 - k(t, 2, 16)} />)}</>; };

const HILL = (z: number) => { const u = (z + 17) / 7; return abs(u) < 1 ? 3.2 * Math.sqrt(1 - u * u) : 0; };
const Swarm: React.FC<{ f: number }> = ({ f }) => { const t = f - A[10]; return <><Part g={G.ball} c="#EDB45C" s={[15, 3.2, 7]} p={[6, 0, -17]} o={0} rough={0.95} />
  {Array.from({ length: 22 }, (_, i) => { const z = Math.min(-15 - Math.floor(i / 5) * 2.3 + t * 0.165, 0), x = 6.2 + ((i % 5) - 2) * 1.45 + sin(i * 3) * 0.4; return z < -23 ? null : <Cactus key={i} pos={[x, HILL(z) + abs(sin(f * 0.85 + i)) * 0.2, z]} s={1.0 + (i % 3) * 0.12} pose={{ ...rush(f, i), y: 0 }} />; })}</>; };

const THROW = [4, 12, 20, 28, 36, 44];
const Summon: React.FC<{ f: number }> = ({ f }) => { const t = f - A[11], lit = Math.min(1, THROW.filter((a) => t >= a + 9).length / 6), h = heroAt(f), late = t >= 82, turn = 100;
  return <><Altar p={ALTAR} lit={lit} f={f} />
    {!late && <><Bob pos={bobAt(f)} s={B} ry={t < 54 ? 1.25 : 0.9} pose={t < 54 ? { armR: [-1.0 - 1.4 * abs(sin((t - 4) * PI / 8)), 0, 0.2], armL: [-0.7, 0, -0.3], mouth: 0.4 } : { mouth: 1, armL: [0, 0, -2.0], armR: [0, 0, 2.0], y: 0.2 * bump(t, 56, 12), look: [0, 2] }} />{THROW.map((a) => <Fly key={a} f={t} t0={a} t1={a + 9} a={[8.0, 1.5, 0.7]} b={[ALTAR[0], 0.9, -0.9]} />)}</>}
    {t >= 56 && <Guard p={h} ry={late ? 1.0 : 0.15} pose={{ stern: 1, step: t < 80 ? sin(t * 0.45) * 0.7 : 0, armL: late ? [0, 0, -0.75] : [0, 0, -0.3], armR: late ? [-1.5, 0, 0.35] : [0, 0, 0.3], y: late ? 0.12 * bump(t, 84, 8) : 0 }} />}
    {t >= 56 && t < 76 && Array.from({ length: 12 }, (_, i) => <Part key={i} g={G.low} c="#BDF8FF" glow="#38DDF5" gi={1.5} s={0.13 * (1 - (t - 56) / 20)} p={[ALTAR[0] + sin(i * 0.52 * 2) * (1 + (t - 56) * 0.09), 2 + Math.cos(i * 0.52 * 2) * (1 + (t - 56) * 0.09), -0.3]} o={0} shadow={false} />)}
    {late && Array.from({ length: 9 }, (_, i) => { const stop = 12.75 + (i % 3) * 1.15 + (i > 5 ? 0.6 : 0), z = 1.9 - Math.floor(i / 3) * 1.3, x = t < 94 ? stop + (94 - t) * 0.22 : t < turn + i % 3 ? stop : stop + (t - turn - i % 3) * 0.13; const gone = t >= turn + i % 3;
      return <Cactus key={i} pos={[x, 0, z]} ry={gone ? PI / 2 - 0.35 : -PI / 2 + 0.55} s={0.95} pose={t < 94 ? rush(f, i) : gone ? { ...rush(f, i), awe: 1 } : { awe: 1, arms: 1, mouth: 0.9, squash: 1 - 0.25 * bump(t, 94, 8) }} />; })}</>; };

const Home: React.FC<{ f: number }> = ({ f }) => { const b = beat(f), t = f - A[b];
  const plate = b === 0 ? lerp(-0.42, 0.42, k(t, 6, 24, 0, 1, io)) : 0.42, wob = b === 0 ? 0.09 * sin((t - 24) * 0.9) * (1 - k(t, 24, 44)) * (t >= 24 ? 1 : 0) : 0, shove = b === 0 && t < 32;
  const w1 = w1At(f), sit = b === 14 ? [k(t, 58, 70, 0, 1, io), k(t, 76, 90, 0, 1, io)] : b === 15 ? [1, 1] : [0, 0], glad = b === 14 ? k(t, 70, 80) : b === 15 ? 1 : 0, breathe = 0.012 * sin(f * 0.13);
  const seated: BobPose = b === 0 ? { sit: 1, lean: [0.22 * bump(t, 4, 26) + 0.12 * k(t, 96, 110), 0, 0], armL: shove ? [0.5, 0, 0.3] : [-0.5, 0, -0.35], armR: [-0.4, 0, 0.3], mouth: t < 96 ? 0.35 : 0.04, look: [t < 60 ? 0.4 : t < 78 ? -1.2 : 1.0, t < 96 ? 0.2 : -1], squash: 1 - 0.09 * k(t, 96, 110) + breathe }
    : b === 12 ? { sit: 1, armL: [0.5, 0, 0.3], armR: [-0.4, 0, 0.3], mouth: lerp(0.8, 0.03, k(t, 58, 74)), look: [0.9, 0.9 - 1.8 * k(t, 74, 84)], squash: 1 - 0.1 * k(t, 74, 86) + breathe, y: 0.08 * bump(t, 12, 10) }
    : b === 13 ? { sit: 1, lean: [0.16, 0, 0], armL: [-0.4, 0, -0.35], armR: [-1.0 - 0.75 * k(t, 16, 34), 0, 0.1], mouth: 0.03, squash: 0.9 + breathe, look: [0, -0.9] }
    : b === 14 ? { sit: 1, lean: [0.14 * (1 - glad), 0, 0], armL: [-0.4, 0, -0.35 - 1.7 * glad * abs(sin(f * 0.2))], armR: [-1.6 + 1.0 * glad, 0, 0.1 + 0.3 * glad], mouth: lerp(0.03, 1, glad), squash: 0.9 + 0.1 * glad + breathe, y: 0.1 * bump(t, 72, 10) + 0.1 * bump(t, 90, 10), look: [0.8, 0.4 * glad] }
    : { sit: 1, armL: [-0.5, 0, -0.35], armR: t < 26 ? [-1.5, 0, 0.3] : [-0.4, 0, 0.4], mouth: 0.9 - 0.3 * abs(sin(f * 0.12)), look: [0.6, 0.6], squash: 1 + breathe };
  const eat = (i: number): BobPose => ({ sit: 1, mouth: 0.4 + 0.4 * abs(sin(f * 0.22 + i * 2)), armL: [0, 0, -0.6], armR: [-0.9 - 0.6 * abs(sin(f * 0.16 + i)), 0, 0.2], squash: 1 + 0.03 * sin(f * 0.2 + i) });
  const Mate: React.FC<{ i: number }> = ({ i }) => { const from: V3 = i ? [2.7, 0, 1.0] : [2.35, 0, 0.75], to: V3 = [GUEST[0] + (i ? 0.2 : -0.13), 0.42, i ? 0.2 : -0.22], s = sit[i]; if (b === 14 && t < 44) return null;
    const walkIn = k(t, 44, 58 + i * 18, 0, 1, lin), start: V3 = [from[0] + 1.6, 0, from[2] + 0.3], q = b === 15 ? to : s > 0 ? mixV(from, to, s) : mixV(start, from, walkIn); return <Hire p={[q[0], q[1] + 0.55 * sin(PI * s) * (b === 14 ? 1 : 0), q[2]]} ry={s > 0.6 ? -0.6 : -1.5} s={S} pose={s >= 1 ? eat(i) : { ...walk(f, 1), mouth: 0.5 }} />; };
  return <>
    <Seats wob={wob + 0.06 * bump(t, b === 14 ? 70 : 9e9, 10)} />
    <Dinner p={[b === 0 || b === 2 ? -0.42 : -0.45, 0.8, 0.2]} s={b === 0 ? k(t, -1, 0) : 1} /><Dinner p={[plate, 0.8, b === 0 ? -0.05 : 0.05]} />
    {(b === 0 || b >= 12) && <group position={[0, 0, 0]}><Bob pos={bobAt(f)} s={B} ry={b === 15 ? 0.8 : 0.95} pose={seated} hold={b === 13 || (b === 14 && glad < 0.5) ? <Fork p={[0, 0.02, 0.1]} r={[1.2, 0, 0]} s={1.3} /> : undefined} /></group>}
    {shove && <Reach a={[-1.55, 1.42, 0.5]} b={[plate - 0.32, 0.95, 0.2]} />}
    {b === 2 && <><Bob pos={bobAt(f)} s={B} ry={lerp(0.4, 1.2, k(t, 10, 34))} pose={{ armR: [0, 0, lerp(1.5, 0.15, k(t, 34, 44))], armL: [0, 0, lerp(-0.9, -0.15, k(t, 34, 44))], mouth: lerp(0.9, 0.03, k(t, 20, 32)), squash: 1 - 0.1 * k(t, 36, 46) }} />
      <group position={PINE} rotation={[0, 0, t > 40 ? 0.05 * bump((t - 40) % 10, 0, 6) : 0]}><TallPine s={1.15} /></group>
      <Hire p={w1} ry={t < 36 ? 1.45 : 1.25} s={S} pose={t < 36 ? { ...walk(f, 1.2), mouth: 0.3, armR: [-2.15, 0, 0.1] } : { mouth: 0.3, armR: [-2.6 + 1.0 * abs(sin((t - 36) * 0.31)), 0, 0.12], armL: [-2.4 + 0.9 * abs(sin((t - 36) * 0.31)), 0, -0.12], lean: [0.15, 0, 0] }} axe={<Axed />} />
      <Puff f={f} at={A[2] + 42} p={[PINE[0] - 0.3, 0.45, 0.3]} s={0.5} c="#E2B27A" len={10} /><Puff f={f} at={A[2] + 52} p={[PINE[0] - 0.3, 0.45, 0.3]} s={0.5} c="#E2B27A" len={10} /></>}
    {b === 4 && (() => { const x = cartX(f), got = x > -0.35; return <>
      <Bob pos={bobAt(f)} s={B} ry={lerp(0.1, 1.0, k(t, 20, 62))} pose={{ armR: [0, 0, lerp(2.2 + 0.4 * sin(f * 0.6), 0.12, k(t, 48, 58))], armL: [0, 0, lerp(-0.6, -0.12, k(t, 48, 58))], mouth: lerp(0.9, 0.03, k(t, 44, 56)), squash: 1 - 0.1 * k(t, 50, 60) }} />
      <group position={PINE}><TallPine s={1.15} /></group>
      {!got && <Log p={[-0.1, 0.1, 1.5]} r={[0, 0.2, PI / 2]} />}{got && x < 0.35 && <Fly f={x} t0={-0.35} t1={0.35} a={[-0.1, 0.1, 1.5]} b={[x, 1.05, 1.45]} h={0.8} />}
      <HandCart p={[x, 0.03 * abs(sin(f * 0.7)), 1.45]} roll={x * 3.4} logs={x >= 0.35 ? 3 : 2} /><Hire p={w2At(f)} ry={PI / 2 - 0.15} s={S * 1.08} pose={{ ...walk(f, 1.1), armL: [-1.3, 0, 0], armR: [-1.3, 0, 0], mouth: 0.4, lean: [0.18, 0, 0] }} /></>; })()}
    {(b === 12 || b === 15) && (() => { const no = b === 12 ? sin((t - 46) * 0.42) * 0.55 * (t > 46 && t < 84 ? 1 : 0) : 0; return <Guard p={heroAt(f)} ry={b === 15 ? -0.75 : b === 12 ? -0.25 : 0.2} pose={b === 15 ? { sit: 1, mouth: 0.8, head: -0.15, armL: [-0.9, 0, -0.1], armR: [-1.2 - 0.4 * abs(sin(f * 0.14)), 0, -0.15] } : { stern: 1, head: no, armL: [-0.5, 0, 0.35], armR: [-0.5, 0, -0.35] }} />; })()}
    {b === 12 && (() => { const up = k(t, 10, 20, 0, 1, out) * (1 - k(t, 72, 82)); return <Reach a={[-1.55, 1.42, 0.5]} b={mixV([-1.15, 0.95, 0.7], [-0.35, 1.5 + 0.06 * sin(f * 0.7), 0.6], up)} />; })()}
    {b === 14 && t < 44 && (() => { const lean = k(t, 2, 12, 0, 1, out), z = lerp(1.2, -1.35, k(t, 6, 28, 0, 1, out)); return <>
      <group position={[1.0, 0.74, lerp(-3.3, -2.95, lean)]} rotation={[lerp(-0.5, 0.12, lean), PI / 2, 0]}><group rotation={[0, 0, lerp(0, 0.22, lean)]}><Axe s={1.35} /></group></group>
      <Hire p={[1.25 + 0.035 * Math.max(0, t - 18), 0, -3.75 + 0.03 * Math.max(0, t - 18)]} ry={t < 18 ? 0.7 : 1.0} s={S * 1.1} pose={{ ...(t > 18 ? walk(f, 1) : {}), armL: [-1.3 * (1 - lean), 0, -0.3], armR: [-1.3 * (1 - lean), 0, 0.3], mouth: 0.6 }} />
      <group position={[1.6, 0, z]} rotation={[0, PI / 2, 0]}><HandCart p={[0, 0, 0]} roll={-z * 3.4} logs={3} /><Hire p={[-1.25 - 0.0 * t, 0, t > 30 ? 0.02 * (t - 30) : 0]} ry={t < 30 ? PI / 2 - 0.15 : 0.3} s={S * 1.08} pose={{ ...(t < 28 ? walk(f, 1.1) : {}), armL: t < 30 ? [-1.3, 0, 0] : [0, 0, -0.6], armR: t < 30 ? [-1.3, 0, 0] : [0, 0, 0.6], mouth: 0.6, y: 0.15 * bump(t, 32, 9) }} /></group></>; })()}
    {b >= 14 && <><Mate i={0} /><Mate i={1} /></>}
    {b === 15 && <Dinner p={t < 8 ? [-0.45, 1.0, 0.25] : (() => { const u = k(t, 8, 26, 0, 1, io), q = mixV([-0.45, 1.0, 0.25], [2.2, 0.98, 0.8], u); return [q[0], q[1] + 0.6 * sin(PI * u), q[2]] as V3; })()} />}
  </>; };

const Yard: React.FC<{ f: number }> = ({ f }) => { const b = beat(f), t = f - A[b], one = b > 1 ? 1 : b === 1 ? pop(t, 26, 11) : 0, two = b > 3 ? 1 : b === 3 ? pop(t, 18, 11) : 0;
  const drop = (at: V3, x0: number) => Array.from({ length: 5 }, (_, i) => { const a = i * 3, land: V3 = [at[0] + (i % 2) * 0.1 - 0.05, 0.12 + i * 0.17, at[2]]; return t < a ? null : t < a + 8 ? <Fly key={i} f={t} t0={a} t1={a + 8} a={[x0, 1.3, 0.3]} b={land} /> : t < (b === 1 ? 26 : 18) ? <Log key={i} p={land} r={[0, 0.2, PI / 2]} /> : null; });
  return <><House p={H1} s={1.35 * one} door={b === 1 ? k(t, 46, 54, 0, 1, out) : b === 2 ? 1 : 0} /><House p={H2} s={1.35 * two} door={b === 3 ? k(t, 38, 46, 0, 1, out) : b === 4 ? 1 : 0} />
    {b === 1 && <>{drop(H1, -2.7)}<Puff f={f} at={A[1] + 26} p={[H1[0], 0, 0.1]} s={1.5} /><Bob pos={bobAt(f)} s={B} ry={-0.75} pose={t < 24 ? { armL: [-1.0 - 1.2 * abs(sin(t * 0.5)), 0, -0.2], armR: [-0.6, 0, 0.3], mouth: 0.4 } : t < 60 ? { mouth: 0.15 + 0.7 * bump(t, 27, 20), look: [0, -0.8], y: 0.2 * bump(t, 27, 10), lean: [0.12, 0, 0] } : { mouth: 1, armL: [0, 0, -1.9 * k(t, 62, 72)], armR: [0, 0, 1.9 * k(t, 62, 72)], y: 0.12 * bump(t, 64, 10) + 0.12 * bump(t, 78, 10) }} />
      {t >= 54 && <Hire p={w1At(f)} ry={0.25} s={S * k(t, 54, 62, 0.7, 1, out)} pose={t < 80 ? { ...walk(f, 0.9), mouth: 0.5 } : { mouth: 0.9, armL: [0, 0, -0.5], y: 0.2 * bump(t, 82, 10) }} axe={<Axe s={1.2} p={[0, 0.1, 0.1]} />} />}</>}
    {b === 3 && <>{drop(H2, -6.3)}<Puff f={f} at={A[3] + 18} p={[H2[0], 0, 0.1]} s={1.5} /><Bob pos={bobAt(f)} s={B} ry={0.75} pose={t < 18 ? { armR: [-1.0 - 1.2 * abs(sin(t * 0.55)), 0, 0.2], armL: [-0.6, 0, -0.3], mouth: 0.5 } : { mouth: 0.8, armR: [0, 0, 1.2], armL: [0, 0, -1.2], y: 0.2 * bump(t, 20, 10), look: [0, -0.6] }} /></>}</>; };

const Garden: React.FC<{ f: number }> = ({ f }) => { const b = beat(f), t = f - A[b], g = grown(f), hop = b === 5 ? FEED.reduce((m, a) => Math.max(m, bump(t, a, 9)), 0) : 0;
  return <><group position={TREE} scale={[1 - 0.08 * hop, 1 + 0.1 * hop, 1 - 0.08 * hop]}><Tree f={f} bare grow={g} sway={0.01 * sin(f * 0.07)} /></group>
    {b === 5 && <>{FEED.map((a, i) => { const p = bobAt(A[5] + a - 5); return <Fly key={a} f={t} t0={a - 9} t1={a} a={[p[0] + 0.5, 1.4, p[2] + 0.3]} b={[TREE[0] - 0.1, 0.3 + SIZE[i] * 2.5, TREE[2] + 0.4]} h={0.5 + i * 0.12} />; })}
      <Bob pos={add(bobAt(f), [0, 0.7 * bump(t, 62, 12), 0])} s={B} ry={t < 62 ? 1.35 : lerp(1.35, 0.7, k(t, 90, 104))} pose={t < 92 ? { armR: [-0.8 - 1.6 * abs(sin((t - 3) * 0.25)), 0, 0.2], armL: [-0.6, 0, -0.3], mouth: 0.5, look: [0, 1] } : { mouth: 1, armL: [0, 0, -2.3], armR: [0, 0, 2.3], y: 0.25 * abs(sin((t - 92) * 0.2)) }} /></>}</>; };

const World: React.FC<{ f: number }> = ({ f }) => { const b = beat(f), t = f - A[b], home = b < 6 || b > 11;
  return <><Garden f={f} />{home && <><Yard f={f} />{(b === 1 || b === 3 || b === 5) ? <><Seats /><Dinner p={[-0.45, 0.8, 0.2]} /><Dinner p={[0.42, 0.8, 0.05]} /></> : <Home f={f} />}</>}
    {b === 6 && <>{t < 44 && <Bob pos={bobAt(f)} s={B} ry={2.55} pose={{ armR: [0, 0, 0.4], armL: [0, 0, -2.5 + 0.45 * sin(f * 0.55)], mouth: 1, y: 0.12 * abs(sin(f * 0.35)) }} />}{Array.from({ length: 9 }, (_, i) => <Cactus key={i} pos={[(t < 44 ? 7.4 : 5.8) + SPOTS[i][0] * 1.25, 0, runZ(f, i)]} s={1.05} pose={rush(f, i)} />)}</>}
    {b === 7 && <Fight f={f} />}{(b === 8 || b === 9 || (b === 10 && t >= 58)) && <Camp f={f} />}{b === 10 && t < 58 && <Swarm f={f} />}{b === 11 && <Summon f={f} />}</>; };
const grass = (f: number) => lerp(0.55, 9.6, Math.min(1, Math.max(0, (grown(f) - SIZE[0]) / (0.8 - SIZE[0]))));
const dusk = (f: number) => 0.55 * k(f, A[13] + 4, A[13] + 40) + 0.45 * k(f, A[14] + 60, A[15] + 30);
export const LonelyGuy: React.FC = () => { const f = useCurrentFrame(), b = beat(f); return <AbsoluteFill><Stage cam={camAt(f)} dusk={dusk(f)} grass={grass(f)} from={TREE} at={b > 5 && b < 12 ? [7, 0, 0] : [0, 0, 0]}><World f={f} /></Stage><Caps list={voice.caps as any} /></AbsoluteFill>; };
