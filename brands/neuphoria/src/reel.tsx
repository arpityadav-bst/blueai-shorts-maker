import React from "react";
import { AbsoluteFill, Easing } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { Cactus, CactusPose } from "./cast";
import { Cam, Fit, G, H, Lights, Part, Rig, V3, W, bump } from "./core";
import { Ground, Label, Pine } from "./world";
import { TopText } from "./text";

/** shared stage for the silent Instagram reels: desert, path, one still line of text, camera kept out of the button area */
export const PI = Math.PI, out = Easing.out(Easing.cubic), inn = Easing.in(Easing.cubic), lin = Easing.linear;
export const Reel: React.FC<{ cam: Cam; fit?: Fit; text: string; sky?: string; night?: number; children: React.ReactNode }> = ({ cam, fit = [0.86, 0.1], text, sky = "linear-gradient(#58B8FF 0%, #A9DEFF 46%, #FFE7BC 66%)", night = 0, children }) => (
  <AbsoluteFill style={{ background: sky }}>
    <ThreeCanvas width={W} height={H} shadows flat camera={{ fov: 40 }}><Rig cam={{ ...cam, fit }} /><Lights at={[0, 0, 5]} night={night} /><Ground />
      {[[-5.6, 4], [-6.4, 7.5], [5.8, 5], [6.6, 8.5], [-5, 12], [5.4, 13], [-4.8, -4], [5, -4.5]].map(([x, z], i) => <Pine key={i} p={[x, 0, z]} s={1.1 + (i % 3) * 0.2} />)}{children}</ThreeCanvas>
    <TopText text={text} />
  </AbsoluteFill>
);
export const SPOTS: [number, number][] = [[0, 0], [-1.15, 0.7], [1.15, 0.8], [-0.1, 1.5], [-1.6, 2], [1.5, 2.1], [0.6, 2.8], [-0.8, 3], [1.7, 3.6], [-1.8, 3.8], [0.2, 4.2]];
/** pose of a charging monster */
export const charge = (f: number, i: number): CactusPose => { const t = f * 0.85 + i * 1.7; return { step: Math.sin(t), y: Math.abs(Math.sin(t)) * 0.22, mouth: 0.9, arms: 0.85, lean: [0.18, 0, 0] }; };
/** an army that charges from z0 and screeches to a halt at `stop`, frame `at` for the leader */
export const Mob: React.FC<{ f: number; at: number; stop: number; n?: number; v?: number; skip?: number; after?: (i: number) => CactusPose; ry?: (i: number) => number }> = ({ f, at, stop, n = 11, v = 0.2, skip = -1, after, ry }) => <>{SPOTS.slice(0, n).map(([x, dz], i) => {
  if (i === skip) return null; const hit = at + dz * 2.5, ran = f < hit, z = stop + dz + (ran ? (hit - f) * v : 0);
  const p = ran ? charge(f, i) : { squash: 1 - 0.3 * bump(f, hit, 9), y: 0.3 * bump(f, hit + 3, 9), mouth: 0.2, arms: 0.3, awe: 0.5, ...after?.(i) };
  return <Cactus key={i} pos={[x, 0, z]} ry={ran ? PI : (ry?.(i) ?? PI)} s={i ? 0.92 + (i % 3) * 0.08 : 1.12} pose={p} />; })}</>;
export const Dust: React.FC<{ f: number; at: number; p: V3; n?: number; c?: string; s?: number }> = ({ f, at, p, n = 10, c = "#F6DDA8", s = 0.4 }) => f < at || f > at + 16 ? null : <>{Array.from({ length: n }, (_, i) => { const t = (f - at) / 16; return <Part key={i} g={G.low} c={c} s={s * Math.sin(PI * Math.sqrt(t))} p={[p[0] + (i - n / 2) * 0.3 * (1 + t), p[1] + 0.2 + t * 0.7, p[2] + Math.sin(i * 3) * 0.4]} o={0} shadow={false} />; })}</>;
/** wooden name board; s = width */
export const Board: React.FC<{ p: V3; r?: V3; w?: number; text?: string; post?: boolean }> = ({ p, r, w = 2.8, text = "NEUPHORIA", post }) => <group position={p} rotation={r}><Part g={G.box} c="#A8622F" s={[w, w * 0.27, 0.14]} /><Label text={text} s={[w * 0.93, w * 0.23]} p={[0, 0, 0.08]} />{post && <Part g={G.cyl} c="#7D4E30" s={[0.1, p[1], 0.1]} p={[0, -p[1] / 2, -0.12]} />}</group>;
export const Hen: React.FC<{ p?: V3; ry?: number; s?: number; y?: number; open?: number }> = ({ p = [0, 0, 0], ry = 0, s = 1, y = 0, open = 0 }) => <group position={[p[0], p[1] + y, p[2]]} rotation={[0, ry, 0]} scale={s}>
  {[-1, 1].map((i) => <Part key={i} g={G.cyl} c="#FF9A2E" s={[0.05, 0.3, 0.05]} p={[0.16 * i, 0.14, 0]} o={0.012} />)}<Part g={G.ball} c="#FFF7EA" s={[0.46, 0.44, 0.52]} p={[0, 0.62, 0]} /><Part g={G.ball} c="#FFF7EA" s={[0.3, 0.34, 0.3]} p={[0, 1.08, 0.2]} /><Part g={G.ball} c="#FFF7EA" s={[0.2, 0.3, 0.14]} p={[0, 0.86, -0.52]} r={[-0.6, 0, 0]} />
  {[-1, 0, 1].map((i) => <Part key={i} g={G.ball} c="#E5232E" s={[0.06, 0.12, 0.1]} p={[0, 1.42 - Math.abs(i) * 0.04, 0.2 + i * 0.12]} o={0.014} />)}{[0, 1].map((i) => <Part key={i} g={G.cone} c="#FF9A2E" s={[0.1, 0.22, 0.06]} p={[0, 1.07 - i * 0.05 - i * open * 0.06, 0.55]} r={[PI / 2 + i * open * 0.5, 0, 0]} o={0.012} />)}
  {[-1, 1].map((i) => <Part key={i} g={G.ball} c="#1B1014" s={0.05} p={[0.15 * i, 1.16, 0.45]} o={0} />)}{[-1, 1].map((i) => <Part key={i} g={G.ball} c="#F3E6D2" s={[0.1, 0.24, 0.32]} p={[0.44 * i, 0.64, -0.03]} r={[0, 0, i * (0.2 + open * 0.9)]} />)}</group>;
export const Egg: React.FC<{ p: V3; r?: V3; s?: number }> = ({ p, r, s = 1 }) => <Part g={G.ball} c="#FFF3DC" s={[0.2 * s, 0.26 * s, 0.2 * s]} p={p} r={r} rough={0.25} />;
/** life bar over a monster, so the world reads as a game. Faces the way ry says. */
export const Bar: React.FC<{ p: V3; v: number; ry?: number; lv?: string }> = ({ p, v, ry = PI, lv = "LV 9" }) => <group position={p} rotation={[0, ry, 0]}><Part g={G.box} c="#1B1420" s={[1.2, 0.2, 0.04]} o={0.02} shadow={false} />{v > 0 && <Part g={G.box} c="#FF4B4B" s={[1.12 * v, 0.13, 0.05]} p={[-0.56 * (1 - v), 0, 0.01]} o={0} glow="#FF4B4B" shadow={false} />}<Label text={lv} s={[0.8, 0.28]} p={[-0.2, 0.26, 0.02]} /></group>;
