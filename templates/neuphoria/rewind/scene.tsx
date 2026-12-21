const config = __CONFIG__
import React from "react";
import { AbsoluteFill, Sequence, useCurrentFrame } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { Bob } from "./cast";
import { Cam, G, H, Lights, Part, Rig, V3, W, bump, k, lerp, mixV, pop } from "./core";
import { Label, Pine, Tree } from "./world";
import { TopText } from "./text";
import { LogWall, walk } from "./yt";
import { PI } from "./reel";

/** ig-01 {config.hook}, 13.9 s at 30 fps, silent. g = frame of the whole video. Beats: see plan.json. */
export const UNDO_LEN = 417;
const FIT: [number, number] = [0.86, 0.1];
const BOB: V3 = [0, 0, 3], BTN: V3 = [-1.25, 0, 3.4], TREE: V3 = [1.3, 0, 0.2], STACK: V3 = [0.45, 0, 1.4], HUT: V3 = [-2.5, 0, -3.3], SIGN: V3 = [-2.5, 1.3, -1.9];
const PRESS = [66, 94, 136, 197, 207, 217, 227, 242, 303];
const pressed = (g: number) => PRESS.reduce((a, p) => a + bump(g, p - 3, 8), 0);
const fly = (g: number, at: number) => { const t = Math.max(0, g - at); return { y: t * t * 0.012 + t * 0.08, r: t * 0.25, on: g < at + 26 }; };
const LET = "NEUPHORIA".split(""), LX = (i: number) => (i - 4) * 0.38, LEAVE: Record<number, number> = { 8: 166, 7: 170, 6: 174, 5: 178 };

const Axe = () => <group rotation={[PI / 2, 0, 0]}><Part g={G.cyl} c="#7D4E30" s={[0.06, 0.9, 0.06]} p={[0, -0.25, 0]} /><Part g={G.box} c="#B9C2CC" metal={0.6} rough={0.3} s={[0.34, 0.24, 0.07]} p={[0.13, -0.62, 0]} /></group>;
const Button: React.FC<{ g: number }> = ({ g }) => {
  const s = pop(g, 50, 10), gone = k(g, 315, 327), down = pressed(g) * 0.06;
  if (s <= 0 || gone >= 1) return null;
  return <group position={BTN} scale={s}>
    <group position={[0, gone * 3, 0]} rotation={[0, 0, gone * 2]}><Part g={G.cyl} c="#7D4E30" s={[0.12, 1.1, 0.12]} p={[0, 0.55, 0]} /></group>
    <group position={[0, 1.15 + gone * 4.5, 0.05]} rotation={[0.5 + gone * 3, 0, 0]}>
      <Part g={G.cyl} c="#A8622F" s={[0.42, 0.14, 0.42]} />
      <Part g={G.cyl} c={config.color} s={[0.32, 0.12, 0.32]} p={[0, 0.1 - down, 0]} glow="#FF3B3B" gi={0.25 * pressed(g)} />
      <Label text={config.button} s={[0.5, 0.16]} p={[0, 0.17 - down, 0.02]} r={[-PI / 2, 0, 0]} />
    </group>
  </group>;
};
const Stack: React.FC<{ g: number }> = ({ g }) => <group position={STACK} rotation={[0, 0.3, 0]}>{Array.from({ length: config.logs }, (_, i) => {
  const F = fly(g, 98 + i * 3); return F.on && <group key={i} position={[0, 0.2 + i * 0.34 + F.y, 0]} rotation={[F.r * 0.3, 0, PI / 2 + F.r]}>
    <Part g={G.cyl} c={i % 2 ? "#8C5A38" : "#7D4E30"} s={[0.19, 1.5, 0.19]} rough={0.8} /><Part g={G.cyl} c="#F0BE8A" s={[0.15, 1.54, 0.15]} o={0} /></group>;
})}</group>;
const Hut: React.FC<{ g: number }> = ({ g }) => <group position={HUT} rotation={[0, -0.3, 0]}>
  {Array.from({ length: 7 }, (_, i) => { const F = fly(g, 140 + i * 2); return F.on && <Part key={i} g={G.box} c={i % 2 ? "#A8683A" : "#97592F"} s={[0.44, 2.0, 0.14]} p={[(i - 3) * 0.46, 1.0 + F.y, 0.8]} r={[0, 0, F.r * (i % 2 ? 1 : -1)]} />; })}
  {[-1, 1].map((i) => { const F = fly(g, 154 + (i + 1) * 2); return F.on && <Part key={i} g={G.box} c="#7D4E30" s={[1.9, 0.14, 2.0]} p={[i * 0.8, 2.45 + F.y, 0]} r={[0, 0, -i * 0.6 + F.r]} />; })}
  {[-1, 1].map((i) => { const F = fly(g, 160 + (i + 1)); return F.on && <Part key={i} g={G.box} c="#97592F" s={[0.14, 2.0, 1.6]} p={[i * 1.55, 1.0 + F.y, 0]} r={[F.r, 0, 0]} />; })}
</group>;
const SignBoard: React.FC<{ g: number }> = ({ g }) => { const sink = k(g, 198, 212); return sink >= 1 ? null : <group position={[SIGN[0], SIGN[1] - sink * 2.6, SIGN[2]]} rotation={[0, -0.3, 0]}>
  {[-1, 1].map((i) => <Part key={i} g={G.cyl} c="#7D4E30" s={[0.1, 1.4, 0.1]} p={[i * 1.6, -0.7, -0.1]} />)}
  <Part g={G.box} c="#A8622F" s={[3.6, 0.72, 0.14]} /><Part g={G.box} c="#8E5530" s={[3.7, 0.1, 0.18]} p={[0, 0.4, 0]} />
  {LET.map((ch, i) => { const F = LEAVE[i] ? fly(g, LEAVE[i]) : { y: 0, r: 0, on: true }; return F.on && <Label key={i} text={ch} s={[0.46, 0.6]} p={[LX(i), F.y, 0.08 + (F.y > 0 ? 0.1 : 0)]} r={[0, 0, F.r]} />; })}
</group>; };
const Chips: React.FC<{ g: number }> = ({ g }) => { const c = k(g, 24, 34) - k(g, 66, 80); return c <= 0.01 ? null : <>{Array.from({ length: 7 }, (_, i) => <Part key={i} g={G.box} c="#F0BE8A" s={0.09} p={[TREE[0] - 0.4 + Math.cos(i) * c * 1.2, 1.3 + Math.sin(i * 2) * c * 0.8 + c * 0.4, TREE[2] + 0.5 + c * 0.6]} r={[i, i * 2, 0]} o={0} />)}</>; };
const Others: React.FC<{ g: number }> = ({ g }) => { const back = Math.max(0, g - 212); return back > 30 ? null : <>{([[3.9, -1.6], [5.2, 0.4]] as [number, number][]).map(([x, z], i) =>
  <Bob key={i} pos={[x, 0, z - back * 0.22]} ry={-0.6} pose={back > 0 ? walk(g, 0.9) : { armR: [-1.6 + 1.4 * Math.abs(Math.sin(g * 0.22 + i)), 0, 0.3] }} s={0.95} />)}</>; };
const World: React.FC<{ g: number; cam: Cam }> = ({ g, cam }) => {
  const r = lerp(lerp(9.5, 3.6, k(g, 214, 240)), 1.35, k(g, 248, 280)), sinkP = k(g, 210, 236) * 4;
  const tip = k(g, 24, 42) - k(g, 66, 86), grow = 1 - 0.78 * k(g, 244, 262) - 0.22 * k(g, 262, 272);
  return <ThreeCanvas width={W} height={H} shadows flat camera={{ fov: 40 }}><Rig cam={{ ...cam, fit: FIT }} /><Lights at={[0, 0, 3]} />
    <mesh rotation={[-PI / 2, 0, 0]} position={[0, -0.06, 0]} receiveShadow><circleGeometry args={[110, 48]} /><meshStandardMaterial color="#E39F45" roughness={0.95} /></mesh>
    <mesh rotation={[-PI / 2, 0, 0]} position={[0, -0.035, 1.5]} receiveShadow><circleGeometry args={[r, 72]} /><meshStandardMaterial color="#B8EE5A" roughness={0.9} /></mesh>
    {[[-5.6, -2], [-6.4, 1.5], [5.8, -1], [6.6, 2.5], [-4.8, -6], [5, -6.5]].map(([x, z], i) => <Pine key={i} p={[x, -sinkP, z]} s={1.1 + (i % 3) * 0.2} />)}
    <LogWall n={22} h={2.4 * (1 - k(g, 204, 222))} p={[0, 0, -6.5]} />
    {grow > 0.01 && <group position={TREE} rotation={[0, 0, -tip * 1.35]}><Tree f={g} grow={grow} /></group>}
    {g >= 268 && <Part g={G.ball} c="#7A4A26" s={[0.12, 0.09, 0.1]} p={[-0.85, 0.06, 3.6]} />}
    <Chips g={g} /><Stack g={g} /><Hut g={g} /><SignBoard g={g} /><Others g={g} /><Button g={g} />
    <Hero g={g} />
    {g >= 285 && g < 330 && <group position={[lerp(4.5, -5, k(g, 288, 326, 0, 1, (t) => t)), 0.38, 2.2]} rotation={[0, 0, (g - 288) * 0.25]}>{[0, 1, 2].map((i) => <Part key={i} g={G.tor} c="#B98A4E" s={[0.32, 0.32, 0.4]} r={[i, i * 1.3, 0]} o={0.01} />)}</group>}
    {g >= 336 && <group position={[-0.85, 0, 3.6]} scale={1.6 * pop(g, 336, 10) * (1 + 0.25 * k(g, 360, 410))}><Part g={G.cyl} c="#3DBE52" s={[0.03, 0.3, 0.03]} p={[0, 0.15, 0]} />{[-1, 1].map((i) => <Part key={i} g={G.ball} c="#4ED667" s={[0.12, 0.05, 0.07]} p={[i * 0.1, 0.32, 0]} r={[0, 0, i * 0.5]} />)}</group>}
  </ThreeCanvas>;
};
/** our Bob: chops, misses, then lives at the button */
const Hero: React.FC<{ g: number }> = ({ g }) => {
  const swing = g < 46 ? Math.max(bump(g, 2, 12), bump(g, 14, 12)) : 0, turn = k(g, 46, 58), p = pressed(g), sit = k(g, 327, 335);
  const armR: V3 = g < 46 ? [-2.8 + 2.3 * swing, 0, 0.2] : [0, 0, 0.5], wave = g > 362 ? k(g, 362, 370) : 0, armL: V3 = wave > 0 ? [0, 0, -2.4 * wave + 0.35 * Math.sin((g - 362) * 0.5) * wave] : [-0.9 * p - 0.3 * turn, 0, -0.5 - 0.7 * p];
  const mouth = g < 24 ? 0.6 : g < 46 ? 0.1 : g < 90 ? 0.7 : g < 300 ? 0.15 + 0.5 * k(g, 90, 100) * (1 - k(g, 200, 260)) : 0.05 + 0.85 * k(g, 346, 354);
  return <Bob pos={[BOB[0], -0.32 * sit, BOB[2]]} ry={lerp(0.7, -0.25, turn)} pose={{ armR, armL, mouth, squash: 1 - 0.14 * sit, look: g > 336 ? [-0.8, -0.4] : [0, 0] }} hold={g < 46 ? <Axe /> : undefined} />;
};
const Rew: React.FC<{ g: number }> = ({ g }) => { const a = PRESS.reduce((m, p) => Math.max(m, bump(g, p, 14)), 0); return a <= 0.02 || g > 310 ? null : <div style={{ position: "absolute", left: 96, top: 330, display: "flex", opacity: a }}>
  {[0, 1].map((i) => <div key={i} style={{ width: 0, height: 0, borderTop: "34px solid transparent", borderBottom: "34px solid transparent", borderRight: "50px solid #fff", filter: "drop-shadow(0 0 4px #000) drop-shadow(0 0 2px #000)" }} />)}</div>; };

const CAMS: [number, (f: number) => Cam][] = [
  [0, (f) => ({ pos: mixV([0.3, 4.2, 18], [0.2, 3.8, 16.5], k(f, 0, 90)), at: [0.6, 3.0, 0.8] })],
  [90, (f) => ({ pos: [0.2, 3.8, 16.5], at: mixV([0.6, 3.0, 0.8], [0.5, 4.2, 0.8], k(f, 4, 40)) })],
  [135, (f) => ({ pos: mixV([-6.2, 3.2, 11.5], [-5.8, 3.0, 10.5], k(f, 0, 60)), at: [-2.9, 1.5, -2.4] })],
  [195, (f) => ({ pos: mixV([0, 5, 14], [0, 6.5, 17], k(f, 0, 40)), at: [0, 1.2, 0.5] })],
  [285, (f) => ({ pos: mixV([-0.3, 2.4, 11], [-0.3, 2.0, 9.8], k(f, 0, 132, 0, 1, (t) => 1 - (1 - t) * (1 - t))), at: [-0.2, 0.5, 3] })],
];
const Shot: React.FC<{ from: number; c: (f: number) => Cam }> = ({ from, c }) => { const f = useCurrentFrame(); return <World g={f + from} cam={c(f)} />; };
export const UndoReel: React.FC = () => {
  const g = useCurrentFrame();
  return <AbsoluteFill style={{ background: "linear-gradient(#58B8FF 0%, #A9DEFF 46%, #FFE7BC 66%)" }}>
    {CAMS.map(([from, c], i) => <Sequence key={i} from={from} durationInFrames={(CAMS[i + 1]?.[0] ?? UNDO_LEN) - from}><Shot from={from} c={c} /></Sequence>)}
    <Rew g={g} />
    <TopText text={config.hook} />
  </AbsoluteFill>;
};
