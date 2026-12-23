const config = __CONFIG__
import React from "react";
import { AbsoluteFill, Easing, useCurrentFrame } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { Bob, BobPose, Eye } from "./cast";
import { Cam, G, H, Lights, Part, Rig, V3, W, bump, k, lerp, mixC, mixV, pop, shake, add } from "./core";
import { Label } from "./world";
import { view, walk } from "./yt";
import { Board, PI } from "./reel";
import { Puff, Stage } from "./friends";
import { Caps } from "./text";
import voice from "./voice.json";

/** "What if he never stops picking up logs", 18 s at 30 fps, narrated. The camera check reads camAt and spots, the same numbers the drawing uses. */
void config;
export const EL_LEN = 540;
/** first frame of each of the 6 beats. Beat 5 cuts from space to the desert at EARTH. */
const A = [0, 84, 150, 273, 384, 462, 540], EARTH = 426;
const B = 1.2, TH = 0.25, sin = Math.sin, cos = Math.cos, abs = Math.abs;
const io = Easing.inOut(Easing.cubic), out = Easing.out(Easing.cubic), inn = Easing.in(Easing.quad), lin = Easing.linear;
const blend = (a: Cam, b: Cam, t: number): Cam => ({ pos: mixV(a.pos, b.pos, t), at: mixV(a.at, b.at, t), fov: 40 });
const beat = (f: number) => { let i = 0; while (i < 5 && f >= A[i + 1]) i++; return i; };
/** hammer hits: three boards and the last one, on the words */
const HIT = [193, 208, 224, 243], FREE = 246;
const HOME: V3 = [0, 0, 0], YARD: V3 = [-0.55, 0, 0], WORK: V3 = [-0.62, 0, -0.2], BARN: V3 = [2.05, 0, -1.6], HAM: V3 = [-2.55, 0, -1.0], HEAP: V3 = [-1.5, 0, 1.75];
/** a point in front of a character: d ahead, x to his left hand side */
const front = (p: V3, ry: number, d: number, y: number, x = 0): V3 => [p[0] + sin(ry) * d + cos(ry) * x, y, p[2] + cos(ry) * d - sin(ry) * x];
const pileTop = (n: number) => (0.42 + n * TH) * B;

const OPEN = view([0.15, 2.4, 0], 5.3, [0.06, 0.2, 1]), LAST = view([0.4, 2.0, 0], 4.5, [0.04, 0.2, 1]);
const cam0 = (f: number): Cam => { const b = beat(f), t = f - A[b]; switch (b) {
  case 0: return OPEN;
  case 1: return view([0.25, 2.85, 0], 6.1 - 0.15 * (t / 66), [0.06, 0.18, 1]);
  case 2: { const a = view([-0.15, 2.75, -0.4], 6.8, [0.02, 0.17, 1]), w = view([0.85, 2.95, -0.6], 6.9, [0.02, 0.17, 1]); const c = blend(a, w, k(f, 178, 191, 0, 1, io)), up = 5.5 * k(f, FREE + 9, 273, 0, 1, inn); return { ...c, pos: add(c.pos, [0, up * 0.3, 0]), at: add(c.at, [0, up, 0]) }; }
  case 3: return { pos: [0, 0.6, 16], at: [0, 0, 0], fov: 40 };
  case 4: return f < EARTH ? { pos: [0.15, 0.4, 19 - 1.0 * (t / 42)], at: [0.15, -0.1, 0], fov: 40 } : blend(view([0.35, 2.5, 0], 5.6, [0.03, 0.14, 1]), LAST, k(f, EARTH + 14, 462, 0, 1, io));
  default: return blend(LAST, OPEN, k(f, 508, 522, 0, 1, io)); } };
export const camAt = (f: number): Cam => { const c = cam0(f); let q: V3 = [0, 0, 0]; for (const h of HIT) q = add(q, shake(f, h, 0.05)); q = add(q, add(shake(f, 27, 0.05), shake(f, FREE, 0.14, 20))); return { ...c, pos: add(c.pos, q), at: add(c.at, q) }; };

/** height of the camera on the tower during the race, in world units */
const alt = (f: number) => f < 320 ? k(f, 273, 320, 4, 62, Easing.out(Easing.quad)) : f < 345 ? k(f, 320, 345, 62, 66, lin) : f < 366 ? k(f, 345, 366, 66, 131, io) : k(f, 366, 384, 131, 133, lin);
const BIRDS: [number, number, string][] = [[62.3, 1, "#3E7BE0"], [64.1, -1, "#E5484D"], [65.9, 1, "#F2A93B"]], MOON: V3 = [-2.72, 133.2, 0];
const planeAt = (f: number): V3 => { const u = k(f, 344, 366, 0, 1, lin); return [lerp(4.4, -4.4, u), alt(f) + 1.6 - 2.6 * u, 2.4 * sin(PI * u)]; };
/** the tapping log at the far end of the tower: comes down behind him, taps twice, lets go */
const TAP = [463, 470], DROP = 492;
const tipAt = (f: number): V3 => { const down = k(f, EARTH + 2, EARTH + 27, 0, 1, out), rest = mixV([2.3, 9.5, -2.6], [1.3, 2.35, -0.25], down); let g = 0; TAP.forEach((a) => { g = Math.max(g, k(f, a - 4, a - 1) * (1 - k(f, a + 1, a + 4))); }); return mixV(rest, [0.98, 1.5, -0.18], g); };
type Spot = { id: string; kind: "action" | "face" | "product"; c: V3; w: number; h: number };
export const spots = (f: number): Spot[] => { const b = beat(f), r: Spot[] = [], face = (p: V3, w = 0.95, h = 0.9) => r.push({ id: "bob", kind: "face", c: [p[0], 1.6, p[2] + 0.3], w, h }), act = (id: string, c: V3, w: number, h: number) => r.push({ id, kind: "action", c, w, h });
  if (b === 0) { if (f > 14) face(HOME); act("pile", [-0.25, 3.2, -0.6], 1.5, 2.2); if (f > 66) act("log2", [0.9, 0.15, 1.1], 0.8, 0.3); }
  if (b === 1) { face(HOME); if (f > 121) act("tag", [-0.3, 3.65, 0.35], 2.6, 0.95); }
  if (b === 2) { if (f < 188) { if (f < 180) act("hammock", [HAM[0], 0.9, HAM[2]], 1.7, 1.2); act("sign", [1.4, 1.03, -0.3], 1.7, 0.45); } else { if (f < 262) act("hit", [0.35, 1.3, -0.3], 0.6, 0.6); if (f < 258) { act("sign", [1.4, 1.03, -0.3], 1.7, 0.45); r.push({ id: "name", kind: "product", c: [1.95, wall(f) + 0.65, -0.75], w: 2.7, h: 0.7 }); } } }
  if (b === 3) { const y = alt(f); if (f > 322 && f < 344) act("birds", [0, 64.4 - y, 0], 3.2, 3.6); if (f > 353 && f < 359) { const p = planeAt(f); act("plane", [p[0], p[1] - y, p[2]], 1.6, 0.9); } if (f > 367) act("moon", [-0.75, MOON[1] - y, 1.2], 1.5, 2.4); }
  if (b === 4 && f < EARTH) act("earth", [0, 0, 0], 4.6, 5.4);
  if ((b === 4 && f >= EARTH + 28) || b === 5) { face(HOME); if (f < DROP) { const q = tipAt(f); act("tip", q, 0.7, 0.7); } }
  if (!r.length && b > 3) face(HOME);
  if (!r.length) act("tower", b === 2 ? [-0.9, cam0(f).at[1] + 1, -0.6] : [0, 0, 0], 1.6, 3);
  return r; };

/** the carrying frame and the logs on it, two to a tier. grows from his back, sways more the higher it is */
const Pile: React.FC<{ n: number; f: number; wob?: number; from?: number }> = ({ n, f, wob = 0.05, from = 0 }) => <group position={[0, 0.34, -0.66]}>
  <Part g={G.box} c="#6B4022" s={[0.78, 1.0, 0.07]} p={[0, 0.5, 0.27]} /><Part g={G.box} c="#6B4022" s={[1.0, 0.07, 0.56]} p={[0, 0, 0]} />
  {Array.from({ length: Math.max(0, Math.ceil(n) - from) }, (_, j) => { const i = j + from, u = i / 13, grow = Math.min(1, n - i), x = wob * u * u * sin(f * 0.3 - i * 0.1) * Math.min(1, 13 / Math.max(i, 1)); return <group key={i} position={[x + sin(i * 7.3) * 0.03, 0.17 + i * TH, 0]} scale={grow} rotation={[0, sin(i * 3.1) * 0.05, 0]}>
    {[-1, 1].map((q) => <group key={q} position={[0, 0, q * 0.13]} rotation={[0, 0, PI / 2]}><Part g={G.cyl} c={(i + (q > 0 ? 1 : 0)) % 2 ? "#8C5A38" : "#7D4E30"} s={[0.125, 1.3, 0.125]} rough={0.8} o={0.022} /><Part g={G.cyl} c="#F0BE8A" s={[0.1, 1.325, 0.1]} o={0} shadow={false} /></group>)}</group>; })}
</group>;
/** the worker with his load. Load and body share one place and one turn */
const Carrier: React.FC<{ p: V3; ry: number; pose: BobPose; n: number; f: number; wob?: number; hold?: React.ReactNode }> = ({ p, ry, pose, n, f, wob, hold }) => <><Bob pos={p} ry={ry} s={B} pose={pose} hold={hold} />
  <group position={[p[0], p[1] + (pose.y ?? 0) * B, p[2]]} rotation={[0, ry, 0]} scale={B}><group position={[0, 0, (pose.lean?.[0] ?? 0) * 0.55]} rotation={[(pose.lean?.[0] ?? 0) * 0.3, 0, 0]}><Pile n={n} f={f} wob={wob} /></group></group></>;
const Stick: React.FC<{ p?: V3; r?: V3; s?: number }> = ({ p, r, s = 1 }) => <group position={p} rotation={r} scale={s * B}><Part g={G.cyl} c="#8C5A38" s={[0.125, 1.0, 0.125]} rough={0.8} o={0.022} /><Part g={G.cyl} c="#F0BE8A" s={[0.1, 1.025, 0.1]} o={0} /></group>;
const Fly: React.FC<{ f: number; t0: number; t1: number; a: V3; b: V3; h?: number; ry?: number }> = ({ f, t0, t1, a, b, h = 0.8, ry = 0 }) => { if (f < t0 || f >= t1) return null; const t = (f - t0) / (t1 - t0), q = mixV(a, b, t); return <group position={[q[0], q[1] + h * sin(PI * t), q[2]]} rotation={[0, ry, 0]}><Stick r={[t * 6.28, 0, PI / 2]} /></group>; };
/** picking up: bend, lift, throw it over the shoulder. at = the frame the hand closes */
const pick = (f: number, at: number): BobPose => { const bend = k(f, at - 9, at - 1, 0, 1, io) * (1 - k(f, at + 1, at + 6, 0, 1, io)), up = k(f, at + 1, at + 8, 0, 1, io) * (1 - k(f, at + 15, at + 22, 0, 1, io)); return { squash: 1 - 0.2 * bend, lean: [0.62 * bend, 0, 0], armR: [-0.95 * bend - 2.75 * up, 0, 0.12], armL: [-0.95 * bend - 2.75 * up, 0, -0.12], mouth: 0.5 + 0.4 * up, look: [0, -0.6 * bend] }; };
/** the log in his two hands: off the ground, up his front, over his head */
const Held: React.FC<{ f: number; at: number }> = ({ f, at }) => { if (f < at || f >= at + 10) return null; const way: V3[] = [SPOT0, front(HOME, RY, 1.28, 0.62, 0.03), front(HOME, RY, 1.2, 1.35), front(HOME, RY, 1.05, 2.1), front(HOME, RY, 0.42, 2.72)], x = Math.min(3.999, k(f, at, at + 9, 0, 4)), i = Math.floor(x), q = mixV(way[i], way[i + 1], x - i); return <Stick p={q} r={[0, RY, PI / 2]} />; };

const RY = 0.5, SPOT0 = front(HOME, RY, 1.0, 0.15, 0.08);
const topOf = (n: number, ry: number, p: V3 = HOME): V3 => front(p, ry, -0.66 * B, pileTop(n) + 0.1);
/** beat 1: one more log goes on top, a second one rolls up */
const Start: React.FC<{ f: number }> = ({ f }) => { const on = f >= 27, g = 9, roll = k(f, 48, 66, 0, 1, out), x = lerp(4.4, SPOT0[0], roll);
  const pose = pick(f, g), glad = k(f, 66, 74); return <>
    <Carrier p={HOME} ry={RY} f={f} n={on ? 13 : 12} wob={0.05 + 0.13 * (f >= 27 ? 1 - k(f, 27, 70) : 0)} pose={f < 34 ? pose : { armL: [0, 0, -0.5 - 1.1 * glad], armR: [0, 0, 0.5 + 1.1 * glad], mouth: 0.5 + 0.45 * glad, squash: 1 - 0.08 * bump(f, 27, 9), look: [0.5 * glad, -0.9 * glad], y: 0.12 * bump(f, 68, 9) }} />
    {f < g && <Stick p={SPOT0} r={[0, RY, PI / 2]} />}<Held f={f} at={g} /><Fly f={f} ry={RY} t0={19} t1={27} a={front(HOME, RY, 0.42, 2.72)} b={topOf(12, RY)} h={0.7} />
    {f >= 48 && <Stick p={[x, 0.15, SPOT0[2]]} r={[0, 0, 0]} s={0.0001} />}{f >= 48 && <group position={[x, 0.15, SPOT0[2]]} rotation={[0, 0, (x - SPOT0[0]) * -6]}><group rotation={[PI / 2, 0, 0]}><Stick /></group></group>}</>; };
/** beat 2: thirty, and the next one will not stay */
const Heavy: React.FC<{ f: number }> = ({ f }) => { const top = topOf(15, RY), tag = pop(f, 120, 9), hop = f >= 124; return <>
  <Carrier p={HOME} ry={RY} f={f} n={15} wob={0.06 + 0.12 * bump(f, 100, 40)} pose={{ armL: [0, 0, -0.45 - 0.5 * k(f, 126, 136)], armR: [0, 0, 0.45 + 0.5 * k(f, 126, 136)], squash: 1 - 0.1 * k(f, 103, 110) + 0.012 * sin(f * 0.4), mouth: lerp(0.8, 0.04, k(f, 118, 126)), look: [0.4, f < 124 ? 1 : lerp(1, -1, k(f, 128, 140))] }} />
  <Fly f={f} t0={92} t1={103} a={[2.6, 0.2, 1.0]} b={top} h={1.6} />{f >= 103 && f < 124 && <Stick p={[top[0] + 0.05 * sin(f * 1.4), top[1] + 0.03, top[2]]} r={[0, RY, PI / 2 + 0.06 * sin(f * 1.2)]} />}
  <Fly f={f} t0={124} t1={138} a={top} b={[2.0, 0.15, 1.3]} h={1.0} />{hop && f >= 138 && <Stick p={[2.0 + (f - 138) * 0.05, 0.15, 1.3]} r={[0, 0, PI / 2]} />}
  <Puff f={f} at={138} p={[2.0, 0, 1.3]} s={0.45} n={7} len={10} />
  {tag > 0 && <group position={[-0.3, 4.75, 0.35]} rotation={[0, 0, 0.05 * sin(f * 0.5)]}>{[-1, 1].map((q) => <Part key={q} g={G.cyl} c="#5B3417" s={[0.03, 1.0 * tag, 0.03]} p={[q * 0.5, -0.5 * tag, -0.05]} r={[0, 0, q * 0.35]} o={0.008} />)}<group position={[0, -1.1, 0]} scale={tag * 1.25}><Part g={G.box} c="#E5232E" s={[2.1, 0.72, 0.1]} /><Label text="TOO HEAVY" s={[1.98, 0.5]} p={[0, 0, 0.07]} color="#FFFFFF" /></group></group>}</>; };

const Hammock: React.FC<{ f: number; far?: boolean }> = ({ f, far }) => <group position={far ? [-1.9, 0, -5.2] : HAM}>{[-1, 1].map((i) => <Part key={i} g={G.cyl} c="#7D4E30" s={[0.09, 1.7, 0.09]} p={[i * 1.12, 0.85, 0]} r={[0, 0, -i * 0.1]} />)}
  <group rotation={[0.06 * sin(f * 0.12), 0, 0]}>{Array.from({ length: 11 }, (_, i) => { const x = -1 + i * 0.2; return <Part key={i} g={G.box} c={i % 2 ? "#FFFFFF" : "#2FA8FF"} s={[0.215, 0.07, 0.75]} p={[x, 0.72 + 0.68 * x * x, 0]} r={[0, 0, Math.atan(1.36 * x)]} o={0.015} />; })}<Part g={G.ball} c="#FFE9A8" s={[0.26, 0.15, 0.3]} p={[-0.62, 1.12, 0]} r={[0, 0, -0.7]} /></group></group>;
const Hammer = () => <group position={[0, -0.05, 0]} rotation={[PI / 2, 0, 0]}><Part g={G.cyl} c="#A8683A" s={[0.055, 0.7, 0.055]} p={[0, 0.25, 0]} /><Part g={G.box} c="#8E99A6" s={[0.2, 0.2, 0.46]} p={[0, 0.62, 0]} metal={0.4} rough={0.3} /></group>;
/** the storage barn: roof and frame stand, each hit puts a board on. Name painted on the roof, his limit on the sign */
const TALL = [1.5, 2.0, 2.6, 3.3, 4.3];
const wall = (f: number) => [HIT[0], HIT[1], HIT[2], FREE].reduce((h, at, i) => h + (TALL[i + 1] - TALL[i]) * pop(f, at, 8), TALL[0]);
const Barn: React.FC<{ f: number; far?: boolean }> = ({ f, far }) => { const done = HIT.filter((h) => f >= h).length, word = f >= FREE ? "UNLIMITED" : "CARRY " + [30, 40, 60, 150, 150][done], last = [...HIT, FREE].filter((h) => f >= h).pop() ?? -99, hop = bump(f, last, 9), big = f >= FREE ? 1.18 : 1, h = wall(f);
  return <group position={far ? [3.1, 0, -7.5] : [BARN[0], 0, BARN[2]]}>
    <Part g={G.box} c="#3B2314" s={[3.1, h, 1.9]} p={[0, h / 2, -0.1]} />{[-1.6, 1.6].map((x) => <Part key={x} g={G.box} c="#8E5530" s={[0.2, h + 0.1, 0.2]} p={[x, h / 2 + 0.05, 0.98]} />)}
    {Array.from({ length: Math.floor((h - 0.05) / 0.33) }, (_, i) => <Part key={i} g={G.box} c={i === 12 ? "#FFC832" : i % 2 ? "#C2502E" : "#D0603A"} s={[3.2, 0.3, 0.1]} p={[0, 0.17 + i * 0.33, 1.02]} />)}
    <group position={[0, h + 0.05, 1.12]} rotation={[-0.5, 0, 0]}><Part g={G.box} c="#2A6FD0" s={[3.7, 1.36, 0.14]} p={[0, 0.66, 0]} />{(!far || f > FREE) && <Label text="NEUPHORIA" s={[3.35, 0.95]} p={[0, 0.68, 0.085]} />}</group>
    <group position={[-0.62, 1.0, 1.28]} scale={(1 + 0.22 * hop) * big}><Board p={[0, 0, 0]} w={1.85} text={word} /></group>
  </group>; };
const nAt = (f: number) => f >= FREE ? 24 + 85 * k(f, FREE, 266, 0, 1, inn) : 15 + 3 * HIT.filter((h) => f >= h + 9).length;
const Build: React.FC<{ f: number }> = ({ f }) => { const work = f >= 184, ry = f < 156 ? lerp(RY, -0.4, k(f, 150, 156)) : f < 176 ? -0.4 + 0.34 * sin((f - 160) * 0.85) * k(f, 160, 162) * (1 - k(f, 172, 176)) : lerp(-0.4, 1.02, k(f, 176, 184)), next = HIT.find((h) => f <= h + 2) ?? 999;
  const swing = f >= FREE ? 0 : Math.max(k(f, next - 9, next - 4, 0, 1, io) * (1 - k(f, next - 3, next, 0, 1, inn)), 0), n = nAt(f), wow = k(f, FREE + 2, FREE + 9), p = mixV(YARD, WORK, k(f, 176, 186, 0, 1, lin)), top = topOf(Math.min(n, 24), ry, p);
  return <><Hammock f={f} /><Barn f={f} />
    <Carrier p={p} ry={ry} f={f} n={n} wob={0.05} pose={work ? { armR: [-1.45 - 1.25 * swing, 0, 0.05], armL: [-0.7 - 1.7 * wow, 0, -0.25], lean: [0.12 * (1 - swing) * (1 - wow), 0, 0], mouth: lerp(0.35, 1, wow), look: [0, wow], squash: 1 - 0.07 * bump(f, FREE, 10) } : { ...(f >= 176 ? walk(f, 0.9) : {}), mouth: f < 160 ? 0.5 : 0.05, look: [0, 0.2], armR: [-0.3, 0, 0.3], armL: [0, 0, -0.4] }} hold={f >= 176 ? <Hammer /> : undefined} />
    {f >= 186 && HIT.map((h, i) => { const from = i ? HIT[i - 1] + 7 : 186, gold = i === 3; if (f < from || f >= h + 6) return null; const u = k(f, h, h + 6, 0, 1, io), a: V3 = [0.62, 1.42, -0.32]; return <Part key={"b" + h} g={G.box} c={gold ? "#FFC832" : "#F0BE8A"} s={[lerp(gold ? 1.25 : 0.95, 3.2, u), 0.3, 0.12]} p={mixV(a, [BARN[0], TALL[i + 1] - 0.2, -0.5], u)} r={[0, 0.1 * (1 - u), 0.04 * (1 - u)]} />; })}
    {HIT.map((h) => <group key={h}>{[0, 1, 2].map((i) => { const a = add(HEAP, [i * 0.34 - 0.3, 0.2, 0]); return f < h + 1 + i ? null : <Fly key={i} f={f} ry={ry} t0={h + 1 + i} t1={h + 8 + i} a={a} b={[top[0], top[1] + 0.12 * i, top[2]]} h={1.7} />; })}<Puff f={f} at={h} p={[0.42, 1.3, -0.45]} s={0.45} c="#FFE36B" len={9} n={7} /></group>)}
    {f < FREE + 8 && Array.from({ length: Math.max(0, 14 - 3 * HIT.filter((h) => f >= h + 3).length) }, (_, i) => { const row = i < 6 ? 0 : i < 11 ? 1 : 2, j = i - [0, 6, 11][row]; return <group key={i} position={[HEAP[0] - 0.75 + j * 0.3 + row * 0.15, 0.15 + row * 0.26, HEAP[2]]} rotation={[PI / 2, 0, 0]}><Stick /></group>; })}
    {f >= FREE && <Puff f={f} at={FREE} p={[p[0] - 0.7, 0.2, p[2]]} s={1.5} len={18} />}</>; };

const STARS = Array.from({ length: 90 }, (_, i) => [((i * 73.7) % 100), ((i * 41.3) % 100), 2 + (i % 3) * 1.6]);
const Space: React.FC<{ cam: Cam; dark: number; children: React.ReactNode }> = ({ cam, dark, children }) => <AbsoluteFill style={{ background: `linear-gradient(${mixC("#4FB2FF", "#070B24", dark)}, ${mixC("#BFE6FF", "#1B2560", dark)})` }}>
  {dark > 0.4 && STARS.map(([x, y, r], i) => <div key={i} style={{ position: "absolute", left: `${x}%`, top: `${y}%`, width: r, height: r, borderRadius: r, background: "#fff", opacity: (dark - 0.4) * 1.5 }} />)}
  <ThreeCanvas width={W} height={H} shadows flat camera={{ fov: 40 }}><Rig cam={cam} /><Lights at={[0, 0, 0]} />{children}</ThreeCanvas></AbsoluteFill>;
const Bird: React.FC<{ p: V3; side: number; c: string; f: number; i: number }> = ({ p, side, c, f, i }) => <group position={p} rotation={[0, side * 0.35, 0]}>
  <Part g={G.ball} c={c} s={[0.42, 0.46, 0.4]} p={[0, 0.46, 0]} /><Part g={G.ball} c="#FFF7EA" s={[0.26, 0.3, 0.2]} p={[0, 0.38, 0.25]} o={0} /><Part g={G.ball} c={c} s={0.31} p={[0, 1.0, 0.05]} /><Part g={G.cone} c="#FFB02E" s={[0.1, 0.26, 0.1]} p={[0, 0.95, 0.42]} r={[PI / 2, 0, 0]} o={0.015} />
  {[-1, 1].map((q) => <Eye key={q} white p={[q * 0.14, 1.08, 0.24]} s={0.5} look={[-side, 0.4 * sin(f * 0.2 + i)]} />)}{[-1, 1].map((q) => <Part key={q} g={G.ball} c={c} s={[0.1, 0.3, 0.24]} p={[q * 0.42, 0.5 + 0.05 * abs(sin(f * 0.4 + i)), 0]} r={[0, 0, q * 0.35]} />)}{[-1, 1].map((q) => <Part key={q} g={G.cyl} c="#FFB02E" s={[0.035, 0.14, 0.035]} p={[q * 0.12, 0.03, 0.05]} o={0.01} />)}
  <group position={[side * 0.74, 0.26, 0.1]}><Part g={G.box} c={i % 2 ? "#8E44C8" : "#B5652F"} s={[0.5, 0.4, 0.22]} /><Part g={G.box} c="#FFC832" s={[0.52, 0.06, 0.23]} o={0} /><Part g={G.tor} c="#5B3417" s={[0.11, 0.1, 0.11]} p={[0, 0.23, 0]} o={0.008} /></group></group>;
const Plane: React.FC<{ f: number; y: number }> = ({ f, y }) => { if (f < 344 || f > 366) return null; const p = planeAt(f), u = k(f, 344, 366, 0, 1, lin); return <group position={[p[0], p[1] - y, p[2]]} rotation={[0.9 * sin(PI * u), 0.7 * cos(PI * u), -0.25 * cos(PI * u)]}>
  <Part g={G.cap} c="#FFFFFF" s={[0.62, 1.0, 0.62]} r={[0, 0, PI / 2]} /><Part g={G.box} c="#E5484D" s={[0.55, 0.07, 2.5]} p={[0.05, 0, 0]} /><Part g={G.box} c="#E5484D" s={[0.4, 0.55, 0.07]} p={[0.92, 0.36, 0]} /><Part g={G.box} c="#E5484D" s={[0.3, 0.06, 0.95]} p={[0.92, 0.14, 0]} />
  {[-1, 1].map((q) => <Eye key={q} white p={[-0.62, 0.16, q * 0.17 + 0.1]} s={0.75} look={[-0.6, 0]} />)}<Part g={G.ball} c="#4A0710" s={[0.07, 0.1, 0.07]} p={[-0.88, -0.1, 0.12]} o={0} /></group>; };
const Moon: React.FC<{ f: number; y: number }> = ({ f, y }) => <group position={[MOON[0] - 0.12 * k(f, 366, 372), MOON[1] - y, MOON[2]]}><Part g={G.ball} c="#E9E6D8" s={2.15} rough={0.9} o={0.05} glow="#E9E6D8" gi={0.18} />
  {([[-0.9, 1.1, 0.42], [-1.2, -0.7, 0.55], [0.2, -1.35, 0.34], [0.5, 1.45, 0.26]] as [number, number, number][]).map(([x, yy, r], i) => <Part key={i} g={G.ball} c="#C9C5B4" s={[r, r, 0.1]} p={[x, yy, Math.sqrt(Math.max(0, 4.62 - x * x - yy * yy)) - 0.03]} r={[-Math.asin(yy / 2.15), Math.asin(x / 2.15), 0]} o={0} shadow={false} />)}
  <Part g={G.ball} c="#8F8A78" s={[0.5, 0.72, 0.08]} p={[1.42, 0.1, 1.6]} r={[0, 0.72, 0]} o={0.02} shadow={false} /><Part g={G.ball} c="#5F5B4E" s={[0.34, 0.54, 0.08]} p={[1.47, 0.06, 1.62]} r={[0, 0.72, 0]} o={0} shadow={false} />
  {([[1.3, 1.02, 0.7], [1.3, -0.84, -0.7]] as [number, number, number][]).map(([x, yy, a], i) => <Part key={i} g={G.box} c="#6E6A5A" s={[0.5, 0.05, 0.05]} p={[x, yy, 1.52]} r={[0, 0.5, a]} o={0} shadow={false} />)}
  {[-1, 1].map((q) => <Eye key={q} white p={[0.42 + q * 0.38, 0.42, 1.98 - q * 0.12]} s={1.5} look={[1.1, -0.2]} />)}<Part g={G.ball} c="#5A3A40" s={[0.17, 0.13 + 0.07 * bump(f, 367, 10), 0.08]} p={[0.42, -0.35, 2.06]} o={0.01} /></group>;
const Climb: React.FC<{ f: number }> = ({ f }) => { const y = alt(f), S = 1.2, step = TH * S, i0 = Math.floor((y - 8) / step), fast = f < 320 || (f > 347 && f < 364) ? 1 : 0; return <Space cam={camAt(f)} dark={k(f, 340, 366)}>
  {Array.from({ length: Math.ceil(16 / step) }, (_, j) => { const i = i0 + j; return <group key={i} position={[sin(i * 7.3) * 0.04 + 0.12 * sin(i * 0.11 + f * 0.1), i * step - y, 0]} rotation={[0, sin(i * 3.1) * 0.06, 0]} scale={S}>{[-1, 1].map((q) => <group key={q} position={[0, 0, q * 0.13]} rotation={[0, 0, PI / 2]}><Part g={G.cyl} c={(i + (q > 0 ? 1 : 0)) % 2 ? "#8C5A38" : "#7D4E30"} s={[0.125, 1.3, 0.125]} rough={0.8} o={0.022} shadow={false} /><Part g={G.cyl} c="#F0BE8A" s={[0.1, 1.325, 0.1]} o={0} shadow={false} /></group>)}</group>; })}
  {f < 344 && [[-3.4, 14, 1.2], [3.2, 24, 1.5], [-3, 36, 1.4], [3.4, 47, 1.2], [-3.3, 58, 1.1], [3.5, 70, 1.3]].map(([x, h, s], i) => abs(h - y) < 9 && <group key={i} position={[x, h - y, -2]} scale={s}>{[-1, 0, 1].map((q) => <Part key={q} g={G.ball} c="#FFFFFF" s={[q ? 0.6 : 0.85, q ? 0.42 : 0.62, 0.5]} p={[q * 0.7, q ? -0.08 : 0, 0]} o={0} shadow={false} />)}</group>)}
  {BIRDS.map(([h, side, c], i) => abs(h - y) < 9 && <group key={i}><Part g={G.cyl} c="#8C5A38" s={[0.15, 1.5, 0.15]} p={[side * 1.1, h - y - 0.15, 0]} r={[0, 0, PI / 2]} /><Bird p={[side * 1.2, h - y, 0]} side={side} c={c} f={f} i={i} /></group>)}
  <Plane f={f} y={y} />{f > 355 && <Moon f={f} y={y} />}
  {fast > 0 && Array.from({ length: 9 }, (_, i) => <Part key={i} g={G.box} c="#FFFFFF" s={[0.04, 1.5, 0.02]} p={[(i % 2 ? 1 : -1) * (1.6 + (i % 4) * 0.5), ((i * 3.7 - f * 1.9) % 13 + 13) % 13 - 6.5, 0.5]} o={0} shadow={false} />)}</Space>; };

const LAND: [number, number, number][] = [[0.5, 0.35, 0.85], [-1.1, -0.5, 1.0], [0.9, -1.3, 0.7], [-0.7, 1.0, 0.6], [1.7, 0.3, 0.55], [-0.1, -1.9, 0.5]];
const Globe: React.FC<{ f: number }> = ({ f }) => { const R = 2.3, u = k(f, 387, 420, 0.02, 1, Easing.inOut(Easing.quad)), N = 96; return <Space cam={camAt(f)} dark={1}>
  <Part g={G.ball} c="#2F8CFF" s={R} rough={0.6} o={0.05} glow="#2F8CFF" gi={0.12} />{LAND.map(([x, y, r], i) => { const z = Math.sqrt(Math.max(0.05, R * R - x * x - y * y)); return <Part key={i} g={G.ball} c={i % 2 ? "#57B93A" : "#6FBF36"} s={[r, r * 0.8, 0.12]} p={[x, y, z - 0.04]} r={[-Math.asin(y / R), Math.asin(Math.max(-1, Math.min(1, x / R))), 0]} o={0} shadow={false} />; })}
  <Part g={G.ball} c="#EDB45C" s={[0.85, 0.2, 0.75]} p={[0, R - 0.1, 0]} o={0.02} /><Bob pos={[0, R + 0.06, 0.1]} s={0.3} ry={0.3} pose={{ mouth: 0.7 }} />
  {Array.from({ length: Math.floor(N * u) }, (_, i) => { const a = PI / 2 + 0.06 + (i / N) * (PI * 2 - 0.24), q = R + 0.32 + 0.35 * sin(PI * i / N) * 0.3; return <group key={i} position={[cos(a) * q, sin(a) * q, 0.12]} rotation={[0, 0, a]}><Part g={G.cyl} c={i % 2 ? "#8C5A38" : "#A8683A"} s={[0.075, 0.3, 0.075]} r={[PI / 2, 0, 0]} o={0.012} shadow={false} /><Part g={G.box} c="#C98A4E" s={[0.26, 0.13, 0.14]} o={0.014} shadow={false} /></group>; })}</Space>; };

/** the far end of his own tower, out of the sky behind him */
const Tail: React.FC<{ f: number }> = ({ f }) => { const t = add(tipAt(f), [0, 0.5 * k(f, DROP, DROP + 14), 0]); return <>{Array.from({ length: 84 }, (_, i) => { const u = Math.pow((i + 1) / 84, 1.35); return <group key={i} position={[t[0] + 0.45 + 2.6 * u + (0.05 + 0.22 * bump(f, DROP, 26)) * sin(f * 0.35 - i * 0.2), t[1] + 0.38 + 24 * u, t[2] - 0.35 - 26 * u * u]} scale={B * (1 + u)} rotation={[-0.3 * u, 0, 0]}>{[-1, 1].map((q) => <group key={q} position={[0, 0, q * 0.13]} rotation={[0, 0, PI / 2]}><Part g={G.cyl} c={(i + (q > 0 ? 1 : 0)) % 2 ? "#8C5A38" : "#7D4E30"} s={[0.125, 1.0, 0.125]} rough={0.8} o={0.022} shadow={i < 20} /><Part g={G.cyl} c="#F0BE8A" s={[0.1, 1.025, 0.1]} o={0} shadow={false} /></group>)}</group>; })}
  {f < DROP && <Stick p={[t[0] + 0.12, t[1] + 0.12, t[2]]} r={[0, 0, -PI / 4 - 0.15]} />}</>; };
const End: React.FC<{ f: number }> = ({ f }) => { const g = 516, turn = k(f, 474, 481, 0, 1, io) * (1 - k(f, 503, 510, 0, 1, io)), joy = k(f, 480, 484) * (1 - k(f, 503, 507)), hum = f < 463, hit = TAP.reduce((m, a) => Math.max(m, bump(f, a, 6)), 0), tip = tipAt(DROP);
  const pose: BobPose = f >= 507 ? pick(f, g) : { armL: [0, 0, -0.45 - 1.9 * joy], armR: [0, 0, 0.45 + 1.9 * joy], y: 0.03 * hit + 0.22 * joy * abs(sin((f - 482) * 0.42)), mouth: hum ? 0.35 + 0.2 * sin(f * 0.3) : lerp(f > 490 ? 0.6 : 0.08, 1, joy), look: hum ? [0.4 * sin(f * 0.12), 0.3] : [1, 0.5 * (1 - joy)], squash: 1 - 0.07 * hit, lean: [0, 0, 0.05 * sin(f * 0.18) * (hum ? 1 : 0)] };
  return <><Carrier p={HOME} ry={lerp(RY, 0.98, turn)} f={f} n={64} wob={0.04 + 0.1 * bump(f, 534, 20)} pose={pose} /><Tail f={f} />
    <Fly f={f} t0={DROP} t1={DROP + 11} a={tip} b={SPOT0} h={0.5} />{f >= DROP + 11 && f < g && <Stick p={SPOT0} r={[0, RY, PI / 2]} />}<Puff f={f} at={DROP + 11} p={SPOT0} s={0.4} n={7} len={9} />
    <Held f={f} at={g} /><Fly f={f} ry={RY} t0={g + 10} t1={g + 20} a={front(HOME, RY, 0.42, 2.72)} b={add(topOf(17, RY), [0, 0, 0.45])} h={0.9} /></>; };

export const EndlessLogs: React.FC = () => { const f = useCurrentFrame(), b = beat(f);
  const land = b < 3 || f >= EARTH; return <AbsoluteFill>
    {land ? <Stage cam={camAt(f)} grass={6.2} from={[0, 0, 0]} at={[0, 0, 0]}>{b !== 2 && <><Barn f={f} far /><Hammock f={f} far /></>}{b === 0 ? <Start f={f} /> : b === 1 ? <Heavy f={f} /> : b === 2 ? <Build f={f} /> : <End f={f} />}</Stage> : b === 3 ? <Climb f={f} /> : <Globe f={f} />}
    <AbsoluteFill style={{ transform: "scale(0.95)", transformOrigin: "540px 330px" }}><Caps list={voice.caps as any} /></AbsoluteFill></AbsoluteFill>; };
