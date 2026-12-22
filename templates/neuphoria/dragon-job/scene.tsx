const config = __CONFIG__
import React from "react";
import { AbsoluteFill, Easing, useCurrentFrame } from "remotion";
import { Bob, BobPose, Eye, grin, smooth } from "./cast";
import { Cam, G, Part, V3, bump, k, lerp, mixV, pop } from "./core";
import { Label, Logs, Pine } from "./world";
import { YS, view, walk } from "./yt";
import { Board, Dust, PI } from "./reel";
import { Axe, Chalk, Count, Hire, House, Log, Meadow, PriceSign, Reach, TallPine } from "./village";

/** "The dragon wants the job", 13 s at 30 fps. Three offers for one forest: a dragon, a giant saw and an empty square.
 *  config.tail "yes" = the dragon hides the empty square under his tail, "" = he only stands there. */
export const DJ_LEN = 390;
const TAIL = config.tail === "yes";
const B = 1.25, DR = 1.3;
const DRAGON: V3 = [-2.0, 0, -0.5], BURN: V3 = [-0.12, 0, -1.1], SAW: V3 = [1.05, 0, -1.5], PLOT: V3 = [2.35, 0, 0], HEAP: V3 = [-0.8, 0, 1.2], HOME: V3 = [0.25, 0, 1.2], NAME: V3 = [4.75, 1.45, -1.0], TREE1: V3 = [7.4, 0, -0.6];
const HIDE = 34, S2 = 75, SNEEZE = 94, SAWCUT = 112, TIP = 121, DOWN = 138, S3 = 150, LIFT = 163, DROP = 184, S4 = 210, DOOR = 238, RUN = 258, CHOP = 288, FALL = 300, S5 = 315, BEND = 326, NEAR = 346, TURN = 366;
const inOut = Easing.inOut(Easing.cubic), out = Easing.out(Easing.cubic), inn = Easing.in(Easing.quad), lin = Easing.linear;
const blend = (a: Cam, b: Cam, t: number): Cam => ({ pos: mixV(a.pos, b.pos, t), at: mixV(a.at, b.at, t), fov: 40 });

const WIDE = view([0.17, 2.0, 0], 6.6, [0.03, 0.26, 1]), WIDE2 = view([0.17, 2.0, 0], 6.45, [0.03, 0.26, 1]), BURNS = view([-0.72, 2.05, -0.5], 4.7, [0.12, 0.18, 1]), SAWS = view([0.55, 2.0, 0.2], 4.9, [-0.18, 0.24, 1]),
  PAY = view([0.32, 1.95, 0], 6.1, [0.05, 0.26, 1]), HUT = view([1.75, 1.35, 0], 3.5, [0.1, 0.22, 1]), WOODS = view([5.5, 1.5, 0], 3.8, [-0.05, 0.22, 1]), FELL = view([7.05, 1.6, 0], 4.5, [-0.05, 0.22, 1]), ASK = view([6.85, 1.7, 0.4], 4.6, [0.02, 0.24, 1]);
export const camAt = (f: number): Cam => f < S2 ? blend(WIDE, WIDE2, k(f, 0, S2, 0, 1, lin)) : f < SAWCUT ? BURNS : f < S3 ? SAWS : f < S4 ? PAY : f < RUN ? HUT : f < CHOP - 4 ? blend(HUT, WOODS, k(f, RUN, CHOP - 6, 0, 1, inOut)) : f < S5 ? blend(WOODS, FELL, k(f, CHOP - 4, FALL + 2, 0, 1, inOut)) : f < NEAR ? ASK : blend(view([7.12, 1.42, 0.5], 3.05, [0.02, 0.2, 1]), view([7.17, 1.38, 0.5], 2.9, [0.02, 0.2, 1]), k(f, NEAR, DJ_LEN, 0, 1, lin));

const bobAt = (f: number): V3 => f < S2 ? HOME : f < SAWCUT ? [1.3, 0, 0.0] : f < S3 ? [SAW[0], 0, SAW[2] + 0.55] : f < S4 ? [lerp(-0.55, 1.15, k(f, LIFT - 8, LIFT + 6, 0, 1, inOut)), 0, 0.35] : [0.95, 0, 0.1];
const hireAt = (f: number): V3 => f < DOOR + 6 ? [PLOT[0], 0, 0.3] : f < RUN ? mixV([PLOT[0], 0, 0.3], [2.0, 0, 0.8], k(f, DOOR + 4, DOOR + 15, 0, 1, inOut)) : f < S5 ? mixV([2.0, 0, 0.8], [TREE1[0] - 0.98, 0, TREE1[2] + 0.36], k(f, RUN, CHOP, 0, 1, lin)) : [7.95, 0, 0.95];
const dragonAt = (f: number): V3 => f < S5 ? DRAGON : [lerp(4.4, 5.3, k(f, S5, BEND, 0, 1, out)), 0, 0.1];
type Spot = { id: string; kind: "action" | "face" | "product"; c: V3; w: number; h: number };
/** boxes [centre, width, height] of what the viewer must see, frame by frame */
export const spots = (f: number): Spot[] => {
  const r: Spot[] = [], b = bobAt(f), d = dragonAt(f);
  if (f < SAWCUT || (f >= S3 && f < S4)) r.push({ id: "dragon", kind: "face", c: [d[0] + 0.15, 2.9, d[2] + 0.5], w: 1.3, h: 1.1 });
  if (f >= BEND + 9) r.push({ id: "dragon", kind: "face", c: [d[0] + 0.95, 2.4, d[2] + 0.5], w: 0.8, h: 0.7 });
  if (f < S2 || (f >= S3 && f < RUN + 4)) r.push({ id: "bob", kind: "face", c: [b[0], 1.75, b[2] + 0.3], w: 1.0, h: 0.8 });
  if (f < S2 || (f >= S3 && f < RUN + 2)) r.push({ id: "plot", kind: "action", c: [PLOT[0], 0.45, 0], w: 0.95, h: 0.9 });
  if (f >= SAWCUT && f < S3) { const a = (f < TIP ? 0 : k(f, TIP, DOWN, 0, 1, inn)) * PI * 0.47, y = 3.2 * Math.cos(a), z = SAW[2] + 0.4 + 3.2 * Math.sin(a); r.push(f < DOWN ? { id: "bob", kind: "face", c: [SAW[0], Math.max(0, y - 2.35) + 1.75, z], w: 1.0, h: 0.8 } : { id: "bob", kind: "face", c: [SAW[0], 0.4, z + 0.65], w: 1.2, h: 0.7 }); }
  if (f >= SNEEZE && f < SAWCUT) r.push({ id: "burnt", kind: "action", c: [BURN[0], 1.3, BURN[2]], w: 0.8, h: 2.2 });
  if (f >= DOOR + 12) { const p = hireAt(f); r.push({ id: "hire", kind: "action", c: [p[0], 0.45, p[2]], w: 0.6, h: 0.9 }); }
  if (f >= RUN + 15 && f < RUN + 27) r.push({ id: "name", kind: "product", c: NAME, w: 2.0, h: 0.55 });
  return r;
};

const GREEN = "#38B36A", DARK = "#1F7F4C", CREAM = "#FFE9A8";
const dBody = smooth([[0, 0.12], [0.5, 0.14], [0.86, 0.6], [0.78, 1.15], [0.5, 1.65], [0.36, 2.0], [0, 2.1]]);
type DragonPose = { lean?: V3; armL?: V3; armR?: V3; mouth?: number; look?: [number, number]; step?: number; y?: number; squash?: number; brow?: number; wing?: number; head?: V3; shut?: number; cover?: number };
/** a proud dragon in a necktie. Feet on y = 0, face to +z, about 2.75 tall */
const Dragon: React.FC<{ pos: V3; ry?: number; s?: number; pose?: DragonPose; holdR?: React.ReactNode; holdL?: React.ReactNode }> = ({ pos, ry = 0, s = 1, pose = {}, holdR, holdL }) => {
  const { lean = [0, 0, 0], armL = [0, 0, -0.5], armR = [0, 0, 0.5], mouth = 0.3, look = [0, 0], step = 0, y = 0, squash = 1, brow = 0, wing = 0, head = [0, 0, 0], shut = 0, cover = 0 } = pose, w = 1 / Math.sqrt(squash);
  return <group position={[pos[0], pos[1] + y, pos[2]]} rotation={[0, ry, 0]} scale={s}>
    {[-1, 1].map((i) => <group key={i}><Part g={G.ball} c={DARK} s={[0.3, 0.18, 0.42]} p={[0.38 * i, 0.16 + Math.max(0, step * i) * 0.16, 0.16 + step * i * 0.3]} />{[-1, 0, 1].map((j) => <Part key={j} g={G.cone} c="#fff" s={[0.06, 0.16, 0.06]} p={[0.38 * i + j * 0.14, 0.12, 0.56 + step * i * 0.3]} r={[1.4, 0, 0]} o={0.012} />)}</group>)}
    <group scale={[w, squash, w]} rotation={lean}>
      {[-1, 1].map((i) => <group key={i} position={[0.45 * i, 1.35, -0.42]} rotation={[0, i * -0.35, i * (-0.55 - wing)]}>{[0, 1, 2].map((j) => <Part key={j} g={G.cone} c={j % 2 ? "#FFB03A" : "#FF9326"} s={[0.32, 1.05 - j * 0.2, 0.06]} p={[i * (0.26 + j * 0.27), 0.42 - j * 0.17, 0]} r={[0, 0, i * (-0.5 - j * 0.42)]} />)}</group>)}
      <Part g={dBody} c={GREEN} rough={0.5} /><Part g={G.ball} c={CREAM} s={[0.58, 0.66, 0.34]} p={[0, 0.82, 0.56]} o={0} rough={0.7} />
      {[0.5, 0.75, 1.0].map((h) => <Part key={h} g={G.box} c="#EFCF7C" s={[0.7, 0.03, 0.03]} p={[0, h, 0.885 - Math.abs(h - 0.8) * 0.16]} o={0} shadow={false} />)}
      <group position={[0, 1.5, 0.66]} rotation={[-0.12, 0, 0]}><Part g={G.box} c="#E5232E" s={[0.2, 0.15, 0.1]} o={0.02} /><Part g={G.box} c="#E5232E" s={[0.17, 0.44, 0.06]} p={[0, -0.28, 0.06]} o={0.02} /><Part g={G.cone} c="#E5232E" s={[0.15, 0.2, 0.05]} p={[0, -0.58, 0.06]} r={[PI, 0, 0]} o={0.02} />{[-0.18, -0.36].map((h) => <Part key={h} g={G.box} c="#fff" s={[0.17, 0.04, 0.065]} p={[0, h, 0.063]} r={[0, 0, 0.5]} o={0} shadow={false} />)}</group>
      <group position={[0, 2.1, 0.08]} rotation={head}>
        <Part g={G.ball} c={GREEN} s={[0.52, 0.5, 0.5]} p={[0, 0.12, 0]} /><Part g={G.ball} c={GREEN} s={[0.43, 0.28, 0.42]} p={[0, -0.06, 0.46]} /><Part g={G.ball} c={CREAM} s={[0.36, 0.13, 0.36]} p={[0, -0.23 - mouth * 0.13, 0.47]} />
        {mouth > 0.25 && <Part g={grin} c="#8A2135" s={[0.27, 0.24 * mouth, 0.9]} p={[0, -0.12, 0.76]} o={0.014} oc="#4A1620" shadow={false} />}{[-1, 1].map((i) => <Part key={i} g={G.cone} c="#fff" s={[0.05, 0.14, 0.05]} p={[0.2 * i, -0.19, 0.78]} r={[PI, 0, 0]} o={0.01} shadow={false} />)}
        {[-1, 1].map((i) => <group key={i}><Part g={G.ball} c={DARK} s={[0.055, 0.04, 0.04]} p={[0.15 * i, 0.08, 0.83]} o={0} shadow={false} /><Part g={G.cone} c={CREAM} s={[0.1, 0.42, 0.1]} p={[0.27 * i, 0.68, -0.08]} r={[-0.3, 0, -i * 0.3]} /><Part g={G.cone} c={DARK} s={[0.12, 0.4, 0.05]} p={[0.58 * i, 0.16, -0.08]} r={[0, 0, -i * 1.3]} />
          {shut > 0.5 ? <Part g={G.box} c="#10351F" s={[0.2, 0.04, 0.04]} p={[0.2 * i, 0.3, 0.46]} r={[0, 0, i * 0.35]} o={0} shadow={false} /> : <Eye white p={[0.2 * i, 0.3, 0.36]} s={1.0} look={look} />}
          <Part g={G.cap} c={DARK} s={[0.08, 0.18, 0.08]} p={[0.21 * i, 0.56 + brow * 0.06, 0.4]} r={[0, 0, i * (PI / 2 - brow * 0.45)]} o={0.01} shadow={false} /></group>)}
      </group>
      {[0, 1, 2, 3].map((j) => <Part key={j} g={G.cone} c="#FFB03A" s={[0.12, 0.32, 0.07]} p={[0, 1.95 - j * 0.42, -0.42 - [0, 0.14, 0.32, 0.42][j]]} r={[-0.9, 0, 0]} />)}
      {([[-1, armL, holdL], [1, armR, holdR]] as [number, V3, React.ReactNode][]).map(([i, r, h]) => <group key={i} position={[0.58 * i, 1.38, 0.14]} rotation={cover ? [lerp(r[0], -2.59, cover), 0, lerp(r[2], -0.311 * i, cover)] : r}><Part g={G.cap} c={GREEN} s={[0.26, 0.4 + 0.27 * cover, 0.26]} p={[0, -0.34 - 0.2 * cover, 0]} /><Part g={G.ball} c={DARK} s={0.17 + 0.12 * cover} p={[0, -0.74 - 0.5 * cover, 0]} />{h && <group position={[0, -0.86, 0]}>{h}</group>}</group>)}
    </group></group>;
};
/** the long tail along the ground. t = how far it has grown, up = how far Bob has lifted the tip */
const Tail: React.FC<{ from: V3; to: V3; t: number; up?: number; wag?: number }> = ({ from, to, t, up = 0, wag = 0 }) => { const n = 30, m = Math.round(n * t); return <>{Array.from({ length: m }, (_, i) => { const u = i / (n - 1), e = i / Math.max(1, m - 1), r = lerp(0.4, 0.17, u), c = 4 * u * (1 - u), x = lerp(from[0], to[0], u), z = lerp(from[2], to[2], u) + 0.42 * c + wag * Math.sin(u * 7) * 0.12, y = r * 0.92 + up * Math.pow(u, 3) * 1.5;
  return <group key={i}><Part g={G.low} c={GREEN} s={r} p={[x, y, z]} o={0.03} />{i % 4 === 2 && e < 0.92 && <Part g={G.cone} c="#FFB03A" s={[0.09, 0.24, 0.06]} p={[x, y + r + 0.05, z]} o={0.02} />}{i === m - 1 && <Part g={G.cone} c="#FFB03A" s={[0.46, 0.6, 0.18]} p={[x + 0.16, y + 0.06, z]} r={[0, 0, -PI / 2]} />}</group>; })}</>; };
/** a saw as big as a house, stuck in the ground by its tip, handle on top */
const Saw: React.FC<{ tip: number; wob?: number; children?: React.ReactNode }> = ({ tip, wob = 0, children }) => <group position={SAW} rotation={[tip * PI * 0.47, 0, wob]}><Part g={G.box} c="#D5DEE8" s={[0.85, 3.1, 0.08]} p={[0, 1.55, 0]} metal={0.35} rough={0.3} />{Array.from({ length: 12 }, (_, i) => <Part key={i} g={G.cone} c="#EEF3F8" s={[0.13, 0.22, 0.05]} p={[-0.47, 0.25 + i * 0.25, 0]} r={[0, 0, PI / 2]} o={0.018} metal={0.3} />)}
  <Part g={G.box} c="#E8552B" s={[1.0, 0.24, 0.24]} p={[0, 3.2, 0]} /><Part g={G.box} c="#E8552B" s={[0.22, 0.8, 0.24]} p={[-0.4, 3.6, 0]} /><Part g={G.box} c="#E8552B" s={[0.22, 0.8, 0.24]} p={[0.4, 3.6, 0]} /><Part g={G.box} c="#E8552B" s={[1.0, 0.24, 0.24]} p={[0, 4.0, 0]} />{children}</group>;
const Stick: React.FC<{ f: number; p?: V3; r?: V3; s?: number }> = ({ f, p, r, s = 1 }) => <group position={p} rotation={r} scale={s}><Part g={G.cyl} c="#241C1C" s={[0.11, 2.1, 0.11]} p={[0, 1.05, 0]} rough={0.95} />{[[0.9, 1], [1.35, -1], [1.7, 1]].map(([h, i]) => <Part key={h} g={G.cyl} c="#241C1C" s={[0.045, 0.5, 0.045]} p={[0.2 * i, h, 0]} r={[0, 0, -i * 0.95]} rough={0.95} />)}<Part g={G.ball} c="#5A3A22" s={[0.13, 0.18, 0.13]} p={[0.44, 1.78, 0]} glow="#FF5A1E" gi={0.6} />
  {!r && [0, 1, 2].map((i) => { const t = ((f + i * 9) % 27) / 27; return <Part key={i} g={G.low} c="#6B6468" s={0.05 + 0.14 * t} p={[0.1 + 0.18 * Math.sin(t * 5 + i), 2.15 + t * 0.8, 0]} o={0} shadow={false} />; })}</group>;
const Flame: React.FC<{ f: number }> = ({ f }) => { if (f < SNEEZE || f > SNEEZE + 12) return null; const u = k(f, SNEEZE, SNEEZE + 5, 0, 1, out), a = 1 - k(f, SNEEZE + 8, SNEEZE + 12, 0, 1, lin), from: V3 = [-1.15, 2.65, -0.35], to: V3 = [BURN[0], 1.4, BURN[2] + 0.2];
  return <>{Array.from({ length: 11 }, (_, i) => { const t = (i / 10) * u; return <Part key={i} g={G.low} c={i % 3 ? "#FF7A1A" : "#FFD23B"} s={(0.12 + 0.62 * t) * a * (0.85 + 0.2 * Math.sin(f * 2 + i * 2))} p={mixV(from, to, t)} glow={i % 3 ? "#FF6A10" : "#FFC21F"} gi={1.3} o={0.02} oc="#A32A08" shadow={false} />; })}</>; };
const Resume: React.FC<{ s?: number }> = ({ s = 1 }) => <group scale={s}><Part g={G.box} c="#FFFDF4" s={[0.86, 1.06, 0.03]} o={0.018} />{[0.1, -0.06, -0.22, -0.38].map((y, i) => <Part key={y} g={G.box} c="#9AA5B1" s={[i === 3 ? 0.4 : 0.62, 0.05, 0.01]} p={[i === 3 ? -0.11 : 0, y, 0.022]} o={0} shadow={false} />)}<Part g={G.ball} c={GREEN} s={[0.13, 0.13, 0.03]} p={[-0.22, 0.34, 0.02]} o={0.01} shadow={false} /><Label text="JOB" s={[0.5, 0.26]} p={[0.16, 0.34, 0.03]} color="#E5232E" /></group>;
const Pointer: React.FC<{ y: number }> = ({ y }) => <group position={[PLOT[0], 2.35 + y, 0]}><Part g={G.box} c="#FF3D3D" s={[0.24, 0.62, 0.16]} p={[0, 0.4, 0]} /><Part g={G.cone} c="#FF3D3D" s={[0.36, 0.46, 0.14]} r={[PI, 0, 0]} p={[0, -0.05, 0]} /></group>;
const Num: React.FC<{ n: string; p: V3; f: number; at: number }> = ({ n, p, f, at }) => <group position={p} scale={pop(f, at, 8)}><Part g={G.cyl} c="#FFD23B" s={[0.36, 0.1, 0.36]} r={[PI / 2, 0, 0]} /><Label text={n} s={[0.62, 0.5]} p={[0, 0, 0.09]} color="#FFFFFF" /></group>;

const World: React.FC<{ f: number }> = ({ f }) => {
  const burnt = f >= SNEEZE + 6, tip = f < TIP ? 0 : k(f, TIP, DOWN, 0, 1, inn), late = f >= S5, d = dragonAt(f), b = bobAt(f), h = hireAt(f), sneeze = f >= SNEEZE - 14 && f < SAWCUT;
  const heave = Math.sin(f * 0.9) * k(f, SAWCUT, SAWCUT + 4) * (f < TIP ? 1 : 0);
  const lift = k(f, LIFT, LIFT + 9, 0, 1, out), hide = f < S2 ? k(f, HIDE, HIDE + 22, 0, 1, inOut) : 1, drop = k(f, DROP, DROP + 10, 0, 1, inn);
  const dragon: DragonPose = f < S2 ? { wing: 0.12 * Math.sin(f * 0.25), mouth: f < HIDE ? 0.8 : 0.1, look: f < HIDE ? [0.4, 0] : TAIL ? [f % 40 < 20 ? 0.9 : -0.5, 0.9] : [0.7, -0.2], brow: f < HIDE ? -0.2 : 0.9, armL: [0, 0, -1.1], armR: [0, 0, 1.1], squash: 1 + 0.02 * Math.sin(f * 0.25), head: [0, 0.2, 0] }
    : f < SAWCUT ? { lean: [f < SNEEZE ? -0.26 * k(f, SNEEZE - 14, SNEEZE - 2) : 0.24 * (1 - k(f, SNEEZE + 9, SNEEZE + 15)), 0, 0], mouth: f < SNEEZE - 2 ? 0.45 : f < SNEEZE + 11 ? 1.4 : 0.08, look: f > SNEEZE + 12 ? [-0.6, 0.6] : [0.6, 0], shut: f >= SNEEZE - 9 && f < SNEEZE + 11 ? 1 : 0, brow: f > SNEEZE + 12 ? 1 : 0, wing: 0.5 * bump(f, SNEEZE - 2, 14), armL: [0, 0, -0.6], armR: [0, 0, f > SNEEZE + 12 ? 0.4 : 0.8] }
    : f < S4 ? (TAIL ? { look: [0.9, -0.3], brow: 1, mouth: f < LIFT ? 0.35 : f < DROP - 4 ? 0.95 : 0.1, cover: k(f, DROP - 7, DROP - 1), armL: [0, 0, -0.7], armR: [0, 0, 0.7], y: 0.09 * Math.abs(Math.sin(f * 0.5)) * (f < DROP ? 1 : 0.4) }
      : { look: [0.7, -0.2], mouth: 0.5, armR: [-1.5, 0, -0.75 + 0.1 * Math.sin(f * 0.6)], armL: [0, 0, -0.4], brow: f > DROP ? 1 : 0.2 })
    : { step: f < BEND ? Math.sin(f * 0.6) : 0, lean: [0.46 * k(f, BEND - 3, BEND + 9), 0, 0], head: [0.1 * k(f, BEND, BEND + 9), 0, 0], mouth: 0.35 + 0.12 * Math.sin(f * 0.5), look: [0, -0.8], brow: 1, armR: [-1.6 * k(f, BEND, BEND + 9), 0, 0.1], armL: [-1.0, 0, 0.1] };
  const bob: BobPose = f < S2 ? { look: [f % 50 < 25 ? -0.9 : 0.9, 0.6], mouth: 0.1, armR: [-2.6 + 0.25 * Math.sin(f * 0.8), 0, -0.25], squash: 1 + 0.015 * Math.sin(f * 0.3) }
    : f < SAWCUT ? { look: [-1.1, f < SNEEZE ? 0.6 : 0.2], mouth: f < SNEEZE ? 0.12 : 0.1, lean: [-0.16 * k(f, SNEEZE, SNEEZE + 4), 0, 0], armL: [0, 0, -0.5 - 1.7 * k(f, SNEEZE, SNEEZE + 4)], armR: [0, 0, 0.5 + 1.7 * k(f, SNEEZE, SNEEZE + 4)] }
    : f < S3 ? (f < DOWN ? { armL: [0, 0, -2.7], armR: [0, 0, 2.7], step: Math.sin(f * 1.1), mouth: 0.6 + 0.4 * tip, look: [0, 1] } : { squash: 0.36 + 0.05 * Math.sin((f - DOWN) * 1.3) * (1 - k(f, DOWN, DOWN + 12)), mouth: 0.12, armL: [0, 0, -1.4], armR: [0, 0, 1.4], look: [0, 0.4] })
    : f < S4 ? { ...(f < LIFT + 6 && f > LIFT - 8 ? walk(f, 0.9) : {}), look: [f < LIFT - 8 ? -1.2 : 0.9, f < LIFT - 8 ? 0.9 : -0.6], mouth: f < DROP ? 0.12 : 0.7, armL: [-0.9 * drop, 0, -2.6 + 1.7 * drop], armR: TAIL && f >= LIFT - 4 && f < DROP - 5 ? [-0.8, 0, 1.3] : [-0.9 * drop, 0, 2.6 - 1.7 * drop] }
    : { look: [0.9, -1.1], mouth: f < DOOR ? 0.12 : 0.85, y: 0.25 * bump(f, DOOR + 1, 10), armL: [0, 0, -0.5 - 0.9 * k(f, DOOR, DOOR + 6)], armR: [0, 0, 0.5 + 0.9 * k(f, DOOR, DOOR + 6)] };
  const chopAt = k(f, CHOP + 1, CHOP + 6, 0, 1, inn) * (1 - 0.8 * k(f, FALL + 2, FALL + 9)), onRun = f >= RUN && f < CHOP, fall = k(f, FALL, FALL + 11, 0, 1, inn), axe = <Axe s={1.45} p={[0, -0.55, 0.05]} r={[0, onRun ? PI / 2 : f >= CHOP ? -PI / 2 : 0, PI]} />;
  const hire: BobPose = f < RUN ? { ...(f < DOOR + 15 ? walk(f, 0.9) : {}), mouth: 0.6, armR: [0, 0, 2.3] } : onRun ? { ...walk(f, 1.3), mouth: 0.6, armR: [-2.15, 0, 0.1], armL: [0, 0, -0.9] } : late ? { mouth: 0.1, look: f < TURN ? [-1.0, 1.0] : [-0.5, 0.9], armR: [0, 0, 0.35], armL: [0, 0, -0.35], y: 0 }
    : { mouth: 0.4, armR: [-2.7 + 0.98 * chopAt, 0, 0.12], armL: [-2.5 + 1.1 * chopAt, 0, -0.12], lean: [0.1 + 0.16 * chopAt, 0, 0] };
  const hang = f >= SAWCUT && f < S3, top: V3 = [SAW[0] + 0.0, 3.2 * Math.cos(tip * PI * 0.47), SAW[2] + 0.3 + 3.2 * Math.sin(tip * PI * 0.47)], bobPos: V3 = hang ? (f < DOWN ? [top[0], Math.max(0, top[1] - 2.35), top[2] + 0.1] : [top[0], 0, top[2] + 0.75]) : b;
  const overhead: V3 = [b[0], 2.12 + 0.05 * Math.abs(Math.sin(f * 0.45)), b[2]], pile: V3 = f < S2 ? HEAP : f < S3 ? HEAP : f < DROP ? overhead : [lerp(overhead[0], PLOT[0], drop), lerp(overhead[1], 0.02, drop) + 0.7 * Math.sin(PI * drop), lerp(overhead[2], 0, drop)], left = 10;
  return <>
    {([[-5.4, -4.6, 1.4], [-3.4, -7.0, 1.5], [-0.8, -6.4, 1.5], [2.0, -7.2, 1.6], [4.0, -5.4, 1.4], [6.0, -7.6, 1.6], [9.4, -4.4, 1.5], [9.0, -1.8, 1.2]] as V3[]).map(([x, z, s], i) => <Pine key={i} p={[x, 0, z]} s={s} />)}
    <mesh rotation={[-PI / 2, 0, 0]} position={[1.5, 0.008, 4]} receiveShadow><circleGeometry args={[10, 48]} /><meshStandardMaterial color="#6FBF36" roughness={0.9} /></mesh><Meadow x={0.2} /><group position={[0, 0, 1.6]}><Meadow x={-1.2} /></group>
    {!burnt ? <group position={BURN}><Pine p={[0, 0, 0]} s={0.95} /></group> : !late && <Stick f={f} p={BURN} />}<Flame f={f} /><Dust f={f} at={SNEEZE + 5} p={[BURN[0], 0.6, BURN[2] + 0.4]} n={10} s={0.5} c="#5B5358" />
    <Saw tip={tip} wob={0.05 * heave}>{hang && f < DOWN && <><Bob pos={[0, 0.85, 0.75]} s={B} pose={bob} />{[-1, 1].map((i) => <Reach key={i} a={[0.52 * i, 2.35, 0.8]} b={[0.4 * i, 3.55, 0.12]} />)}</>}</Saw><Dust f={f} at={DOWN} p={[SAW[0], 0, SAW[2] + 3.2]} n={10} s={0.2} />
    <Chalk p={PLOT} glow={f < S3 || f > S4 + 6 ? 0 : k(f, DROP + 10, DROP + 16)} /><PriceSign p={PLOT} now={config.price} />{f < S4 && <Pointer y={0.14 * Math.sin(f * 0.3)} />}
    {f < DROP && <><Num n="1" p={[DRAGON[0] + 0.15, 4.15, 0]} f={f} at={-9} />{(f < TIP || f >= DOWN) && <Num n="2" p={f < TIP ? [SAW[0], 4.45, SAW[2] + 0.35] : f < S3 ? [SAW[0], 1.35, 2.5] : [SAW[0], 0.42, 2.95]} f={f} at={-6} />}<Num n="3" p={[PLOT[0] + 0.02, 3.65, 0]} f={f} at={-3} /></>}
    {TAIL && f >= HIDE && !late && f < S4 && <Tail from={[DRAGON[0] + 0.55, 0, DRAGON[2] - 0.1]} to={[PLOT[0] + 0.08, 0, 0.08]} t={hide * (1 - 0.55 * k(f, DROP - 3, DROP + 7, 0, 1, inOut))} up={f >= S3 ? lift * (1 - k(f, DROP + 4, DROP + 14)) : 0} wag={f < S3 ? 0.35 * Math.sin(f * 0.3) : 0} />}
    {!sneeze || f < S2 ? <Dragon pos={d} s={DR} ry={late ? 1.2 : f < S2 ? 0.2 : f < SAWCUT ? 0.75 : 0.65} pose={dragon} holdR={late ? <group rotation={[1.35, -0.75, 0]} position={[0, -0.24, 0.1]}><Resume s={0.85} /></group> : undefined} holdL={late ? <Stick f={f} p={[0, -0.3, 0.05]} r={[1.0 - 0.4 * k(f, BEND - 3, BEND + 9), 0, 0]} s={0.55} /> : undefined} />
      : <Dragon pos={[d[0] + (f < SNEEZE ? 0 : 0.05), 0, d[2]]} s={DR} ry={0.95} pose={dragon} />}
    {f < S5 && !(hang && f < DOWN) && <Bob pos={bobPos} s={B} ry={f < S2 ? 0 : f < SAWCUT ? -0.55 : f < S3 ? 0.1 : f < LIFT - 8 ? -0.5 : f < S4 ? 0.85 : 0.75} pose={bob} />}
    {f < S3 && <><Logs p={pile} n={10} s={0.42} ry={0.15} /><Count p={[pile[0], pile[1] + 1.75, pile[2] + 0.1]} n={config.price} s={pop(f, -6, 8)} /></>}
    {f >= S3 && f < S4 + 5 && <Logs p={pile} n={left} s={0.42 - 0.17 * drop} ry={0.15 + drop * 0.6} />}
    {TAIL && f >= LIFT - 4 && f < DROP - 5 && <Reach a={[b[0] + 0.45, 1.25, b[2] + 0.3]} b={[PLOT[0] - 0.12, 0.3 + 1.2 * lift, 0.2]} />}
    <House p={PLOT} s={pop(f, S4 + 1, 11)} door={k(f, DOOR, DOOR + 6, 0, 1, out)} shiver={0.05 * Math.sin(f * 2) * (f >= DOOR - 8 && f < DOOR ? 1 : 0)} /><Dust f={f} at={S4} p={[PLOT[0], 0, 0.4]} n={8} s={0.24} />
    <Board p={NAME} w={2.15} post /><group position={TREE1} rotation={[0.3 * fall, 0, -1.5 * fall]}>{!late && <TallPine s={1.2} />}</group>{late && <Part g={G.cyl} c="#7D4E30" s={[0.24, 0.34, 0.24]} p={[TREE1[0], 0.17, TREE1[2]]} />}<Dust f={f} at={CHOP + 6} p={[TREE1[0] - 0.25, 0.5, TREE1[2] + 0.3]} n={6} s={0.13} c="#E2B27A" /><Dust f={f} at={FALL + 10} p={[TREE1[0] + 1.4, 0, TREE1[2] + 0.4]} n={10} s={0.4} />
    {late && ([[8.75, 0.1, -0.75, 0.08], [8.75, 0.1, -0.45, 0.08], [8.75, 0.1, -0.15, 0.08], [8.75, 0.29, -0.6, 0.08], [8.75, 0.29, -0.3, 0.08]]).map(([x, y, z, r], i) => { const t = k(f, S5 - 7 + i * 2, S5 + 1 + i * 2, 0, 1, inn); return t <= 0 ? null : <Log key={i} p={[x, y + (1 - t) * 1.6, z]} r={[0, r, PI / 2 + (1 - t) * 3]} />; })}
    {f >= DOOR + 2 && <Hire p={h} ry={f < RUN ? -0.2 : late ? lerp(-1.15, -0.25, k(f, TURN, TURN + 7, 0, 1, inOut)) : onRun ? 1.5 : 1.25} pose={hire} axe={axe} s={0.4 * k(f, DOOR + 2, DOOR + 10, 0.55, 1, out)} />}
  </>;
};

/** the words, one line at a time, inside 160 to 920 px */
const LINES: [number, number, string][] = [[0, S2, config.l1], [S2, S3, config.l2], [S3, S4, config.l3], [S4, S5, config.l4], [S5 + 6, DJ_LEN, config.l5]];
const Say: React.FC<{ f: number }> = ({ f }) => { const c = LINES.find(([a, b]) => f >= a && f < b); if (!c || !c[2]) return null; const s = f < S2 ? 1 : 0.9 + 0.1 * Math.min(1, (f - c[0] + 1) / 4);
  return <AbsoluteFill style={{ top: 225, left: 160, width: 760, height: 200, textAlign: "center", fontFamily: "BalooL", fontWeight: 800, fontSize: 78, lineHeight: 1.0, color: "#fff", WebkitTextStroke: "16px #141414", paintOrder: "stroke fill", letterSpacing: -1, whiteSpace: "pre-line", transform: `scale(${s})`, transformOrigin: "50% 40%", display: "block" }}>{c[2]}</AbsoluteFill>; };
export const DragonJob: React.FC = () => { const f = useCurrentFrame(); return <AbsoluteFill><YS cam={camAt(f)} at={[1.5, 0, 0]} pines={false}><World f={f} /></YS><Say f={f} /></AbsoluteFill>; };
