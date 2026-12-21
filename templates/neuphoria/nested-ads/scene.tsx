const config = __CONFIG__
import React from "react";
import { AbsoluteFill, Easing, useCurrentFrame } from "remotion";
import { Bob, BobPose } from "./cast";
import { Cam, G, Part, V3, bump, k, lerp, mixV, pop } from "./core";
import { Label, Logs, Tree } from "./world";
import { TopText } from "./text";
import { YS, walk } from "./yt";
import { Sign } from "./signkit";

/** yt-01 "which X closes the ad?", 12 s at 30 fps. Beats: see plan.json. One scene, ads drawn over it. */
export const ADX_LEN = 360;
const TAP1 = 100, TAP2 = 140, TAP3 = 180, FOLD = 192, TILT = 210, BACK = 270, TINY = 280, SLAP = 288;
const SG: V3 = [-1.15, 1.6, 3.6], SRY = 0.25, STUMP: V3 = [-3.9, 0, 4.6];
const cam = (pos: V3, at: V3): Cam => ({ pos, at, fov: 40, fit: [0.86, 0.1] });
const HOME = cam([-1.2, 3.3, 19.5], [-1.2, 4.2, 2.5]);

/** the small wooden X nailed to the sign's corner: the real close button */
const WoodX: React.FC<{ p: V3; press: number; tag: number }> = ({ p, press, tag }) => (
  <group position={[p[0], p[1], p[2] - press * 0.05]}>
    {[-1, 1].map((i) => <Part key={i} g={G.box} c="#C98A4E" s={[0.16, 0.62, 0.08]} r={[0, 0, i * 0.78]} rough={0.6} o={0.02} />)}
    <Part g={G.ball} c="#7D4E30" s={0.06} p={[0, 0, 0.06]} o={0} />
    {tag > 0 && <group position={[0.05, 0.75, 0.1]} scale={tag * 1.5}><Part g={G.ball} c="#FFE36B" s={[0.3, 0.3, 0.04]} o={0.02} oc="#141414" /><Label text="3" s={[0.34, 0.34]} p={[0, 0, 0.05]} color="#141414" /></group>}
  </group>
);
const chop = (f: number, o = 0): BobPose => ({ ...walk(0), armR: [-1.6 + 1.4 * Math.abs(Math.sin(f * 0.25 + o)), 0, 0.3] });

/** the base, as it stands for the whole video; the stack grows while the ads cover it */
const Base: React.FC<{ f: number }> = ({ f }) => {
  const tall = f >= FOLD - 4, hop = k(f, 162, 172, 0, 1, Easing.out(Easing.quad)), up = k(f, 170, 178);
  const onStump = f >= 166, slap = bump(f, SLAP - 3, 10);
  const hero: BobPose = f < 150 ? chop(f, 2) : f < 162 ? { look: [0.6, 0.6], mouth: 0.1, squash: 1 - 0.06 * bump(f, 152, 10) }
    : f < BACK ? { look: [0.7, 0.5], mouth: f > TAP3 ? 0.7 : 0.2, y: 0.55 * Math.sin(Math.PI * Math.min(1, (f - 162) / 10)) * (f < 172 ? 1 : 0), armR: [0, 0, 2.7 * up * (1 - k(f, 196, 206))], armL: [0, 0, f > FOLD ? -2.4 * bump(f, 196, 30) : 0] }
    : f < SLAP + 10 ? { look: [0.6, 0.6], mouth: 0.2 + 0.6 * slap, armL: [0, 0, -1.2 - 1.5 * slap] } : { ...chop(f, 1), mouth: 0.5, armL: [0, 0, -2.2 - 0.6 * Math.abs(Math.sin(f * 0.35))] };
  return <>
    <group position={[0, 0, -3]}><Tree f={f} /></group>
    <Logs p={[2.3, 0, 0.6]} n={tall ? config.logs : 8} ry={0.2} />
    {tall && <Bob pos={[2.3, 0.2 + config.logs * 0.34, 0.6]} s={1.1} pose={{ mouth: 0.9, armR: [0, 0, 2.4 + 0.5 * Math.sin(f * 0.5)] }} />}
    {tall && [[0.5, 21.5, -0.5, 2.2], [4.1, 23.2, 0.4, 1.8], [1.5, 25.5, -1, 2.6], [4.9, 19.8, -1.6, 1.6]].map(([x, y, z, s], i) => <group key={i} position={[x, y, z]}>{[-1, 0, 1].map((j) => <Part key={j} g={G.ball} c="#FFFFFF" s={[s * (j ? 0.55 : 0.8), s * (j ? 0.45 : 0.6), s * 0.5]} p={[j * s * 0.7, 0, 0]} o={0} shadow={false} />)}</group>)}
    <group position={SG} rotation={[0, SRY, 0]}>
      <Sign p={[0, 0, 0]} slot="O" post={1.6} />
      <WoodX p={[-2.25, 0.62, 0.14]} press={bump(f, TAP3, 8)} tag={f >= 36 && f < FOLD ? pop(f, 44, 10) : 0} />
    </group>
    <Part g={G.cyl} c="#8C5A38" s={[0.42, 0.25, 0.42]} p={[STUMP[0], 0.25, STUMP[2]]} rough={0.85} />
    <Bob pos={[STUMP[0] + 0.25 * hop, onStump ? 0.5 * hop : 0, STUMP[2] + 0.1]} ry={onStump ? 0.6 : 0.2} pose={hero} />
    <Bob pos={[3.4, 0, 2.2]} ry={-0.4} pose={f < 36 || f >= BACK ? chop(f) : { look: [0, 1], mouth: 0.3 + 0.5 * bump(f, 40, 20) }} />
    {f >= 296 && (() => { const c = k(f, 296, 352, 0, 1, Easing.linear); return <Bob pos={[lerp(-2.4, 1.9, c), 0, 6.6]} ry={1.3} pose={{ ...walk(f, 0.7), mouth: 0.6, armL: [0, 0, -1.4], armR: [0, 0, 1.4] }} hold={<Part g={G.cyl} c="#8C5A38" s={[0.19, 1.5, 0.19]} r={[Math.PI / 2, 0, 0]} p={[0, 1.55, 0.35]} rough={0.8} />} />; })()}
  </>;
};

/** one fake ad card, nested: level 0 the biggest */
const CX = 540, CY = 610, CW = 700, CH = 540;
const SC = [1, 0.72, 0.5];
const btn = (l: number) => { const s = SC[l], w = CW * s, h = CH * s; return { gold: [CX + w / 2 - 24 * s, CY - h / 2 + 24 * s], red: [CX + w / 2 - 24 * s, CY + h / 2 - 24 * s], s }; };
const XBtn: React.FC<{ x: number; y: number; s: number; gold?: boolean; n: string }> = ({ x, y, s, gold, n }) => {
  const d = (gold ? 128 : 92) * s;
  return <div style={{ position: "absolute", left: x - d / 2, top: y - d / 2, width: d, height: d, borderRadius: d / 2, background: gold ? "radial-gradient(circle at 35% 30%, #FFF4A8, #FFC21F 45%, #C98200)" : "radial-gradient(circle at 35% 30%, #FF8A8A, #E5232E 55%, #9E0F18)", border: `${6 * s}px solid #141414`, boxShadow: gold ? `0 0 ${30 * s}px #FFD02E` : "none", display: "flex", alignItems: "center", justifyContent: "center", color: "#fff", fontFamily: "BalooL", fontWeight: 800, fontSize: d * 0.62, WebkitTextStroke: `${6 * s}px #141414`, paintOrder: "stroke fill" }}>
    X<div style={{ position: "absolute", left: -d * 0.42, top: -d * 0.18, width: 54 * s, height: 54 * s, borderRadius: 27 * s, background: "#fff", border: `${4 * s}px solid #141414`, color: "#141414", fontSize: 38 * s, WebkitTextStroke: "0px", display: "flex", alignItems: "center", justifyContent: "center" }}>{n}</div>
  </div>;
};
const Card: React.FC<{ l: number; on: number; fold: number }> = ({ l, on, fold }) => {
  if (on <= 0 || fold >= 1) return null;
  const s = SC[l], w = CW * s, h = CH * s, b = btn(l), z = on * (1 - fold);
  const word = config.panels[l];
  return <div style={{ position: "absolute", inset: 0, transform: `scale(${z}) rotate(${fold * -25}deg)`, transformOrigin: `${b.gold[0]}px ${b.gold[1]}px`, opacity: 1 - fold }}>
    <div style={{ position: "absolute", left: CX - w / 2, top: CY - h / 2, width: w, height: h, borderRadius: 40 * s, background: ["linear-gradient(160deg,#8E2DE2,#FF3CAC)", "linear-gradient(160deg,#1FA2FF,#12D8FA)", "linear-gradient(160deg,#FF7A18,#FFB800)"][l], border: `${12 * s}px solid #FFE36B`, boxShadow: `0 0 0 ${6 * s}px #141414, 0 ${20 * s}px ${40 * s}px rgba(0,0,0,0.4)`, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", fontFamily: "BalooL", fontWeight: 800, color: "#fff", WebkitTextStroke: `${10 * s}px #141414`, paintOrder: "stroke fill" }}>
      <div style={{ fontSize: 110 * s, lineHeight: 1 }}>{word}</div>
      <div style={{ fontSize: 120 * s, marginTop: 10 * s, letterSpacing: 8 * s }}>★★★</div>
    </div>
    <XBtn x={b.red[0]} y={b.red[1]} s={s} n="2" /><XBtn x={b.gold[0]} y={b.gold[1]} s={s} gold n="1" />
  </div>;
};
/** the player's hand: a white glove pointing up, fingertip at x, y */
const Glove: React.FC<{ x: number; y: number; press: number }> = ({ x, y, press }) => (
  <div style={{ position: "absolute", left: x - 30, top: y - 6, width: 220, height: 330, transform: `rotate(-14deg) scale(${1 - press * 0.1})`, transformOrigin: "30px 6px" }}>
    <div style={{ position: "absolute", left: 6, top: 0, width: 50, height: 170, borderRadius: 25, background: "#fff", border: "6px solid #141414" }} />
    <div style={{ position: "absolute", left: 0, top: 120, width: 170, height: 150, borderRadius: 50, background: "#fff", border: "6px solid #141414" }} />
    <div style={{ position: "absolute", left: 30, top: 250, width: 120, height: 70, borderRadius: 14, background: "#2660C8", border: "6px solid #141414" }} />
  </div>
);
const handAt = (f: number): [number, number] => {
  const g1 = btn(0).gold, r2 = btn(1).red, g3 = btn(2).gold, r3 = btn(2).red, off: [number, number] = [1040, 1500];
  const mv = (a: [number, number] | number[], b: [number, number] | number[], t: number): [number, number] => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
  if (f < 104) return mv(off, g1, k(f, 84, 98));
  if (f < 144) return mv(g1, r2, k(f, 116, 136));
  if (f < 186) return mv(mv(g3, r3, 0.5 + 0.5 * Math.sin((f - 144) * 0.25)), g3, 0);
  return mv(g3, off, k(f, 186, 200));
};

export const AdX: React.FC = () => {
  const f = useCurrentFrame();
  const CLOSE = cam([-2.3, 2.9, 11.2], [-3.2, 2.9, 4.3]), tilt0 = HOME;
  const view = f < 158 ? HOME : f < FOLD + 4 ? CLOSE : f < TILT ? HOME : f < BACK ? (() => { const t = k(f, TILT, TILT + 52, 0, 1, Easing.inOut(Easing.cubic)); return cam(mixV(tilt0.pos, [1.7, 21.5, 15.5], t), mixV(tilt0.at, [2.3, 23.8, 0.6], t)); })() : HOME;
  const fold = k(f, TAP3 + 1, FOLD, 0, 1, Easing.in(Easing.quad)), [hx, hy] = handAt(f);
  const top = f < 36 ? "No one:" : f < FOLD ? "Mobile game ads:" : f < BACK ? "" : config.last;
  const tiny = f >= TINY && f < SLAP + 8 ? pop(f, TINY, 8) * (1 - k(f, SLAP, SLAP + 6)) : 0;
  return <AbsoluteFill>
    <YS cam={view}><Base f={f} /></YS>
    <AbsoluteFill style={{ transform: `translateY(${f >= 36 && f < 44 ? -40 * (1 - k(f, 36, 44)) : 0}px)` }}>
      <Card l={0} on={f >= 36 ? pop(f, 36, 10) : 0} fold={fold} />
      <Card l={1} on={f >= TAP1 + 2 ? pop(f, TAP1 + 2, 9) : 0} fold={fold} />
      <Card l={2} on={f >= TAP2 + 2 ? pop(f, TAP2 + 2, 9) : 0} fold={fold} />
    </AbsoluteFill>
    {f >= 84 && f < 200 && <Glove x={hx} y={hy} press={bump(f, TAP1 - 2, 8) + bump(f, TAP2 - 2, 8)} />}
    {tiny > 0 && <div style={{ position: "absolute", left: 330 - 110 * tiny, top: 930 - 70 * tiny, width: 220 * tiny, height: 140 * tiny, borderRadius: 16, background: "linear-gradient(160deg,#8E2DE2,#FF3CAC)", border: "6px solid #FFE36B", fontFamily: "BalooL", fontWeight: 800, color: "#fff", fontSize: 40 * tiny, display: "flex", alignItems: "center", justifyContent: "center", WebkitTextStroke: "6px #141414", paintOrder: "stroke fill", transform: `scaleY(${1 - 0.6 * k(f, SLAP, SLAP + 4)})` }}>AD</div>}
    <TopText text={top} />
  </AbsoluteFill>;
};
