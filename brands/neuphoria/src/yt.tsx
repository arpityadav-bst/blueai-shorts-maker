import React from "react";
import { AbsoluteFill, Sequence, useCurrentFrame } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { Bob, BobPose, Cactus, CactusPose } from "./cast";
import { Eye } from "./cast";
import { Cam, G, H, Lights, Part, Rig, V3, W, add } from "./core";
import { Ground, Label, Pine } from "./world";
import { Caps } from "./text";
import { PI } from "./reel";

/** shared kit for the batch Shorts. Framing rule: content of height h sits between y 0.27 and 0.75 when the camera is 3h away at fov 40. */
export const DAY = "linear-gradient(#58B8FF 0%, #A9DEFF 46%, #FFE7BC 66%)", NIGHT = "linear-gradient(#0B1440 0%, #22307A 45%, #5A4C93 66%)", DAWN = "linear-gradient(#FF9E7A 0%, #FFD08A 45%, #FFF0C2 66%)";
/** camera on point c, content height h, seen from direction dir */
export const view = (c: V3, h: number, dir: V3 = [0.1, 0.25, 1], sh: V3 = [0, 0, 0]): Cam => { const l = Math.hypot(...dir); return { pos: add([c[0] + (dir[0] / l) * h * 3, c[1] + (dir[1] / l) * h * 3, c[2] + (dir[2] / l) * h * 3], sh), at: c, fov: 40 }; };
export const YS: React.FC<{ cam: Cam; sky?: string; night?: number; at?: V3; pines?: boolean; children: React.ReactNode }> = ({ cam, sky = DAY, night = 0, at = [0, 0, 2], pines = true, children }) => (
  <AbsoluteFill style={{ background: sky }}><ThreeCanvas width={W} height={H} shadows flat camera={{ fov: 40 }}><Rig cam={cam} /><Lights night={night} at={at} /><Ground />
    {pines && [[-6.5, -3], [-5.2, -6.5], [5.8, -5], [7.2, -1.5], [4.4, -8], [-3.6, -8.4]].map(([x, z], i) => <Pine key={i} p={[x, 0, z]} s={1.1 + (i % 3) * 0.2} />)}{children}</ThreeCanvas></AbsoluteFill>
);
export type Shot = [number, React.FC<{ f: number }>];
type VO = { at: Record<string, number>; end: number; caps: { a: number; b: number; w: (string | number)[][]; who: string }[] };
const One: React.FC<{ C: React.FC<{ f: number }> }> = ({ C }) => <C f={useCurrentFrame()} />;
/** hard cuts: each shot starts at its frame and runs to the next; f starts at 0 in each */
export const Show: React.FC<{ V: VO; cuts: Shot[]; top?: React.ReactNode }> = ({ V, cuts, top }) => <AbsoluteFill style={{ background: "#58B8FF" }}>{cuts.map(([from, C], i) => <Sequence key={i} from={from} durationInFrames={(cuts[i + 1]?.[0] ?? V.end) - from}><One C={C} /></Sequence>)}{top}<Caps list={V.caps} /></AbsoluteFill>;

export const talk = (f: number, a: number, b: number) => (f > a && f < b ? 0.2 + 0.7 * Math.abs(Math.sin(f * 0.55)) : 0.06);
/** the night guard's cap */
export const Cap: React.FC<{ p?: V3; s?: number; r?: V3 }> = ({ p, s = 1, r }) => <group position={p} scale={s} rotation={r}><Part g={G.cyl} c="#1E4FA8" s={[0.38, 0.2, 0.38]} /><Part g={G.ball} c="#2660C8" s={[0.47, 0.15, 0.47]} p={[0, 0.13, 0]} /><Part g={G.ball} c="#14213D" s={[0.34, 0.05, 0.26]} p={[0, -0.07, 0.32]} /><Part g={G.ball} c="#FFC832" s={[0.09, 0.1, 0.04]} p={[0, 0.02, 0.38]} o={0.012} /></group>;
/** "you": the monster who becomes a guard */
export const Hero: React.FC<{ pos?: V3; ry?: number; s?: number; pose?: CactusPose; cap?: number; capY?: number; tag?: boolean }> = ({ pos = [0, 0, 0], ry = 0, s = 1, pose = {}, cap = 1, capY = 0, tag }) => <group position={pos} rotation={[0, ry, 0]} scale={s}><Cactus pose={pose} /><group position={[0, pose.y ?? 0, 0]}>{cap > 0 && <Cap p={[0, 1.27 * (pose.squash ?? 1) + capY, 0.04]} s={cap * 1.02} />}{tag && <><Part g={G.box} c="#fff" s={[0.3, 0.17, 0.04]} p={[0.25, 0.42, 0.53]} o={0.012} /><Part g={G.box} c="#2660C8" s={[0.3, 0.05, 0.045]} p={[0.25, 0.48, 0.53]} o={0} /></>}</group></group>;
export const Mom: React.FC<{ pos?: V3; ry?: number; s?: number; pose?: CactusPose }> = ({ pos = [0, 0, 0], ry = 0, s = 1.5, pose = {} }) => <group position={pos} rotation={[0, ry, 0]} scale={s}><Cactus pose={pose} />
  {[-1, 0, 1].map((i) => <Part key={i} g={G.cap} c="#FF9BC4" s={[0.2, 0.2, 0.2]} p={[i * 0.27, 1.22 - Math.abs(i) * 0.09, 0.1]} r={[0, 0, PI / 2]} />)}{Array.from({ length: 9 }, (_, i) => { const a = -1.1 + i * 0.275; return <Part key={i} g={G.ball} c="#fff" s={0.06} p={[Math.sin(a) * 0.47, 0.36, Math.cos(a) * 0.47]} o={0.012} />; })}
  <group position={[-0.62, 0.45, 0.1]}><Part g={G.box} c="#8E44C8" s={[0.2, 0.3, 0.4]} /><Part g={G.tor} c="#FFC832" s={[0.13, 0.15, 0.13]} p={[0, 0.22, 0]} r={[0, PI / 2, 0]} o={0.01} /></group></group>;
export const Zs: React.FC<{ f: number; p: V3; s?: number }> = ({ f, p, s = 1 }) => <>{[0, 1, 2].map((i) => { const t = ((f + i * 14) % 42) / 42; return <group key={i} scale={s * (0.4 + t * 0.8) * Math.min(1, (1 - t) * 4)} position={[p[0] + t * 0.5 + Math.sin(t * 6) * 0.1, p[1] + t * 1.0, p[2]]}><Label text="Z" s={[0.5, 0.5]} color="#FFFFFF" /></group>; })}</>;
/** floating tag over a head */
export const Tag: React.FC<{ p: V3; text: string; s?: number; ry?: number; color?: string }> = ({ p, text, s = 1, ry = 0, color = "#FFD83F" }) => s <= 0 ? null : <group position={p} rotation={[0, ry, 0]} scale={s}><Label text={text} s={[1.5, 0.5]} color={color} /></group>;
export const Glasses: React.FC<{ p?: V3; s?: number }> = ({ p = [0, 1.42, 0.4], s = 1 }) => <group position={p} scale={s}>{[-1, 1].map((i) => <Part key={i} g={G.tor} c="#22262E" s={[0.17, 0.17, 0.14]} p={[0.2 * i, 0, 0]} o={0.006} shadow={false} />)}<Part g={G.box} c="#22262E" s={[0.1, 0.04, 0.04]} o={0} /></group>;
export const Torch: React.FC<{ f: number; p: V3 }> = ({ f, p }) => <group position={p}><Part g={G.cyl} c="#7D4E30" s={[0.06, 0.8, 0.06]} /><Part g={G.ball} c="#FF8A1E" s={[0.16, 0.26 + 0.05 * Math.sin(f * 0.9 + p[0] * 5), 0.16]} p={[0, 0.55, 0]} glow="#FF8A1E" gi={1.6} o={0} shadow={false} /><Part g={G.ball} c="#FFE36B" s={[0.08, 0.14, 0.08]} p={[0, 0.5, 0.1]} glow="#FFE36B" gi={2} o={0} shadow={false} /></group>;
export const Chair: React.FC<{ p?: V3; ry?: number; s?: number; c?: string }> = ({ p, ry = 0, s = 1, c = "#B87442" }) => <group position={p} rotation={[0, ry, 0]} scale={s}><Part g={G.box} c={c} s={[0.9, 0.1, 0.8]} p={[0, 0.45, 0]} /><Part g={G.box} c={c} s={[0.9, 0.9, 0.1]} p={[0, 0.9, -0.38]} />{[[-1, -1], [1, -1], [-1, 1], [1, 1]].map(([a, b], i) => <Part key={i} g={G.cyl} c="#7D4E30" s={[0.05, 0.45, 0.05]} p={[a * 0.38, 0.22, b * 0.33]} />)}</group>;
export const LogWall: React.FC<{ n?: number; h?: number; p?: V3 }> = ({ n = 17, h = 2.4, p = [0, 0, 0] }) => h < 0.05 ? null : <group position={p}>{Array.from({ length: n }, (_, i) => <Part key={i} g={G.cyl} c={i % 2 ? "#8C5A38" : "#7D4E30"} s={[0.29, h + Math.sin(i * 5) * 0.1, 0.29]} p={[(i - (n - 1) / 2) * 0.56, h / 2, 0]} rough={0.85} />)}</group>;
/** a running or standing group */
export const Pack: React.FC<{ at: V3[]; ry?: number; s?: number; run?: number; f: number; pose?: (i: number) => CactusPose }> = ({ at, ry = 0, s = 1, run = 0, f, pose }) => <>{at.map((p, i) => { const t = f * 0.85 + i * 1.7; return <Cactus key={i} pos={p} ry={ry} s={s * (0.94 + (i % 3) * 0.06)} pose={{ ...(run ? { step: Math.sin(t), y: Math.abs(Math.sin(t)) * 0.2, arms: 0.9, mouth: 0.9, lean: [0.15, 0, 0] as V3 } : { arms: 0.2, mouth: 0.2 }), ...pose?.(i) }} />; })}</>;
/** Bob walking: give speed */
export const walk = (f: number, v = 0.8): BobPose => ({ step: Math.sin(f * v), y: 0.1 * Math.abs(Math.sin(f * v)) });
export const Flash: React.FC<{ a: number }> = ({ a }) => a <= 0 ? null : <AbsoluteFill style={{ background: "#fff", opacity: a }} />;
void Bob; void Eye;
