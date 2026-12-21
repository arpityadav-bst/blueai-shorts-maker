import React from "react";
import { AbsoluteFill } from "remotion";
import { G, Part, V3, bump } from "./core";
import { Label } from "./world";
import { PI } from "./reel";

/** the sign, letter by letter, so one letter can drop out and another go in. slot: "O" | "gap" | "Z" */
export const LET = "NEUPHORIA".split(""), SLOT = 5, LW = 0.52;
export const letterX = (i: number) => (i - (LET.length - 1) / 2) * LW;
export const Sign: React.FC<{ p: V3; ry?: number; slot: "O" | "gap" | "Z"; drop?: number; post?: number; gone?: number; zTilt?: number; zSwing?: number }> = ({ p, ry = 0, slot, drop = 0, post = 2.3, gone = 0, zSwing = 0 }) => (
  <group position={p} rotation={[0, ry, 0]}>
    {[-1, 1].map((i) => <Part key={i} g={G.cyl} c="#7D4E30" s={[0.1, post, 0.1]} p={[i * 2.1, -post / 2, -0.1]} />)}
    <Part g={G.box} c="#A8622F" s={[4.9, 0.95, 0.14]} />
    <Part g={G.box} c="#8E5530" s={[5.0, 0.12, 0.18]} p={[0, 0.5, 0]} />
    {LET.map((ch, i) => i === SLOT ? null : i >= LET.length - gone ? null : <Label key={i} text={ch} s={[0.62, 0.8]} p={[letterX(i), 0, 0.08]} />)}
    {slot !== "Z" && <group position={[letterX(SLOT), 0, 0.075]}>
      <Part g={G.cyl} c="#3A2010" s={[0.27, 0.02, 0.27]} r={[PI / 2, 0, 0]} o={0} />
      <Part g={G.box} c="#3A2010" s={[0.1, 0.1, 0.02]} p={[0, 0.3, 0]} o={0} />
    </group>}
    {slot === "O" && <group position={[letterX(SLOT), -drop * 3, 0.09 + drop * 0.6]} rotation={[0, 0, drop * 2.2]}><Label text="O" s={[0.62, 0.8]} /></group>}
    {slot === "Z" && <group position={[letterX(SLOT), 0, 0.1]} rotation={[0, 0, zSwing]}><Part g={G.box} c="#FFC21F" s={[0.5, 0.66, 0.05]} metal={0.8} rough={0.2} glow="#FFB000" gi={0.25} o={0.015} /><Label text="Z" s={[0.62, 0.8]} p={[0, 0, 0.04]} color="#FFE36B" /></group>}
  </group>
);

/** the three pieces: 1 gold Z, 2 wooden ring with the notch, 3 oval */
export const Pieces: React.FC<{ p: V3; f: number; rise: number; take?: number; zAt?: V3 }> = ({ p, f, rise, take = 0, zAt }) => {
  const bob = (i: number) => Math.sin(f * 0.12 + i * 1.7) * 0.06;
  return <group position={p}>
    {[0, 1, 2].map((i) => {
      const x = (i - 1) * 1.15, y = (1 - rise) * -1.6 + bob(i), at: V3 = i === 0 && zAt && take > 0 ? [zAt[0] - p[0], zAt[1] - p[1], zAt[2] - p[2]] : [x, y, 0];
      return <group key={i} position={at} scale={rise * (i === 0 && take > 0 ? 1 : 1.05)}>
        {i === 0 && <><Part g={G.box} c="#FFC21F" s={[0.5, 0.66, 0.05]} metal={0.8} rough={0.2} glow="#FFB000" gi={0.3 + 0.3 * Math.sin(f * 0.4)} o={0.015} /><Label text="Z" s={[0.62, 0.8]} p={[0, 0, 0.04]} color="#FFE36B" /></>}
        {i === 1 && <><Part g={G.tor} c="#C98A4E" s={[0.25, 0.3, 0.6]} rough={0.6} o={0.015} /><Part g={G.box} c="#C98A4E" s={[0.1, 0.1, 0.09]} p={[0, 0.3, 0]} o={0.012} /></>}
        {i === 2 && <Part g={G.tor} c="#B97B42" s={[0.36, 0.24, 0.6]} rough={0.6} o={0.015} />}
        {take <= 0 || i > 0 ? <Label text={String(i + 1)} s={[0.36, 0.36]} p={[0, 0.66, 0.05]} color="#FFFFFF" /> : null}
      </group>;
    })}
  </group>;
};

/** the monster's crumpled map: a tree and the name with an X */
export const MapSheet: React.FC<{ p: V3; r?: V3; s?: number }> = ({ p, r, s = 1 }) => (
  <group position={p} rotation={r} scale={s}>
    <Part g={G.box} c="#F4E3BC" s={[1.7, 1.15, 0.02]} rough={0.9} o={0.012} />
    <Part g={G.cone} c="#2FA84E" s={[0.22, 0.34, 0.02]} p={[-0.45, 0.18, 0.02]} o={0} />
    <Part g={G.box} c="#8A5328" s={[0.05, 0.12, 0.02]} p={[-0.45, -0.04, 0.02]} o={0} />
    <Label text="NEUPHORIA" s={[1.3, 0.3]} p={[0.12, -0.3, 0.025]} color="#5A3010" />
    <Label text="X" s={[0.32, 0.32]} p={[0.3, 0.16, 0.025]} color="#E5232E" />
  </group>
);

/** sparkles that burst out at frame `at` */
export const Spark: React.FC<{ f: number; at: number; p: V3 }> = ({ f, at, p }) => f < at || f > at + 18 ? null : <>{Array.from({ length: 9 }, (_, i) => {
  const t = (f - at) / 18, a = i * 0.7; return <Part key={i} g={G.low} c="#FFE36B" glow="#FFD02E" gi={2} s={0.09 * Math.sin(PI * t)} p={[p[0] + Math.cos(a) * t * 0.9, p[1] + Math.sin(a) * t * 0.9, p[2] + 0.2]} o={0} shadow={false} />;
})}</>;

/** the fake ad's frame: gold border, a level pill, a timer */
export const AdFrame: React.FC<{ f: number; on: number }> = ({ f, on }) => on <= 0 ? null : <AbsoluteFill style={{ opacity: on, pointerEvents: "none" }}>
  <div style={{ position: "absolute", inset: 34, border: "14px solid #FFC21F", borderRadius: 46, boxShadow: "0 0 0 6px #7A3B00, inset 0 0 0 6px #7A3B00" }} />
  <div style={{ position: "absolute", top: 512, right: 120, padding: "8px 26px", borderRadius: 30, background: "#1B1420", border: "5px solid #FFC21F", color: "#FFE36B", fontFamily: "BalooL", fontWeight: 800, fontSize: 46 }}>LEVEL 1</div>
  <div style={{ position: "absolute", top: 512, left: 120, width: 96, height: 96, borderRadius: 48, background: "#1B1420", border: "5px solid #FFC21F", color: "#fff", fontFamily: "BalooL", fontWeight: 800, fontSize: 44, display: "flex", alignItems: "center", justifyContent: "center" }}>{Math.max(1, 9 - Math.floor(f / 30))}</div>
</AbsoluteFill>;

/** the ad player's hand, a pointing finger, in screen pixels */
export const Hand: React.FC<{ x: number; y: number; press?: number; on?: number }> = ({ x, y, press = 0, on = 1 }) => on <= 0 ? null : <div style={{ position: "absolute", left: x - 70, top: y - 20, fontSize: 190, transform: `scale(${1 - press * 0.12}) rotate(-12deg)`, opacity: on, filter: "drop-shadow(0 8px 0 rgba(0,0,0,0.35))" }}>👆</div>;

export const nod = (f: number, at: number) => 0.06 * bump(f, at, 10) + 0.06 * bump(f, at + 12, 10);
