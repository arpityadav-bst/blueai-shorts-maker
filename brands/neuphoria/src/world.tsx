import React, { useMemo } from "react";
import * as THREE from "three";
import { G, Part, V3 } from "./core";
import { Ornament } from "./cast";

/** Neuphoria's world: orange desert, the round green patch, the Tree of Life in its Christmas skin. */
const rand = (n: number) => { const x = Math.sin(n * 127.1 + 3.7) * 43758.5453; return x - Math.floor(x); };
const tier = (r: number, h: number) => {
  const pts = [[0.02, h], [r * 0.22, h * 0.78], [r * 0.52, h * 0.4], [r * 0.9, h * 0.06], [r, -h * 0.05], [r * 0.82, -h * 0.13], [0.02, -h * 0.05]] as [number, number][];
  const g = new THREE.LatheGeometry(new THREE.SplineCurve(pts.map(([x, y]) => new THREE.Vector2(x, y))).getPoints(22).reverse().map((v) => new THREE.Vector2(Math.max(0.01, v.x), v.y)), 40);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), y = p.getY(i), a = Math.atan2(z, x), q = Math.hypot(x, z) / r; p.setY(i, y - Math.abs(Math.sin(a * 5)) * 0.2 * q * q * h * 0.5); }
  g.computeVertexNormals(); return g;
};
const pine = tier(1, 1);
export const TIERS = [{ y: 2.7, r: 3.1, h: 2.7 }, { y: 4.5, r: 2.5, h: 2.4 }, { y: 6.1, r: 1.9, h: 2.1 }, { y: 7.6, r: 1.3, h: 1.8 }];
export const TOP = 9.35;
const tiers = TIERS.map((t) => tier(t.r, t.h));
/** where ornament i of a ring hangs, world space, tree at the origin */
export const hang = (t: number, a: number): V3 => { const T = TIERS[t]; return [Math.sin(a) * T.r * 0.93, T.y - 0.3, Math.cos(a) * T.r * 0.93]; };
const ORN: [number, number, string][] = [];
TIERS.forEach((_, t) => { const n = [9, 8, 6, 5][t]; for (let i = 0; i < n; i++) ORN.push([t, (i / n) * Math.PI * 2 + t * 0.5 + 0.3, ["#E8121F", "#FFC832", "#2F8CFF"][(i + t) % 3]]); });

export const Tree: React.FC<{ f: number; lights?: number; grow?: number; sway?: number; bare?: boolean; clear?: [number, number] }> = ({ f, lights = 1, grow = 1, sway = 0, bare, clear }) => (
  <group scale={grow} rotation={[0, 0, sway]}>
    <Part g={G.cyl} c="#8A5328" s={[0.62, 3.2, 0.62]} p={[0, 1.3, 0]} rough={0.8} />
    {[0, 1, 2, 3, 4, 5].map((i) => <Part key={i} g={G.ball} c="#8A5328" s={[0.34, 0.24, 0.7]} p={[Math.sin(i * 1.05) * 0.75, 0.1, Math.cos(i * 1.05) * 0.75]} r={[0, i * 1.05, 0]} rough={0.8} />)}
    {tiers.map((g, i) => <Part key={i} g={g} c={["#1FA84E", "#27B659", "#31C463", "#40D272"][i]} p={[0, TIERS[i].y, 0]} rough={0.7} o={0.045} oc="#0E3B22" />)}
    {!bare && ORN.map(([t, a, c], i) => {
      if (clear && t === 0 && Math.cos(a - clear[0]) > Math.cos(clear[1])) return null;
      const p = hang(t, a); return <Ornament key={i} p={[p[0], p[1] - 0.3, p[2]]} s={0.85} c={c} />;
    })}
    {!bare && TIERS.map((T, t) => Array.from({ length: 16 - t * 2 }, (_, i) => {
      const a = (i / (16 - t * 2)) * Math.PI * 2, on = lights * (0.55 + 0.45 * Math.sin(f * 0.25 + i * 2.1 + t));
      return <Part key={`${t}-${i}`} g={G.low} c="#FFE9A0" s={0.075} p={[Math.sin(a) * T.r * 0.66, T.y + T.h * 0.3 + Math.sin(a * 4) * 0.09, Math.cos(a) * T.r * 0.66]} o={0} glow="#FFD75A" gi={on * 1.6} shadow={false} />;
    }))}
  </group>
);

export const Pine: React.FC<{ p: V3; s?: number }> = ({ p, s = 1 }) => (
  <group position={p} scale={s}><Part g={G.cyl} c="#7A4A26" s={[0.2, 0.7, 0.2]} p={[0, 0.3, 0]} />
    {[0, 1, 2].map((i) => <Part key={i} g={pine} c={["#2C7F86", "#34929A", "#3FA6AC"][i]} s={[1 - i * 0.24, 1.15 - i * 0.12, 1 - i * 0.24]} p={[0, 0.8 + i * 0.72, 0]} rough={0.7} oc="#123C42" />)}</group>
);
export const Logs: React.FC<{ p: V3; n?: number; ry?: number; s?: number }> = ({ p, n = 14, ry = 0, s = 1 }) => (
  <group position={p} rotation={[0, ry, 0]} scale={s}>{Array.from({ length: n }, (_, i) => <group key={i} position={[(rand(i) - 0.5) * 0.06, 0.2 + i * 0.34, 0]} rotation={[0, (rand(i + 9) - 0.5) * 0.1, Math.PI / 2]}>
    <Part g={G.cyl} c={i % 2 ? "#8C5A38" : "#7D4E30"} s={[0.19, 1.7, 0.19]} rough={0.8} /><Part g={G.cyl} c="#F0BE8A" s={[0.15, 1.74, 0.15]} o={0} /></group>)}</group>
);
export const Tower: React.FC<{ p: V3; s?: number }> = ({ p, s = 1 }) => (
  <group position={p} scale={s}><Part g={G.cyl} c="#E9E4DA" s={[0.85, 2.6, 0.85]} p={[0, 1.3, 0]} /><Part g={G.cyl} c="#D5CDBE" s={[1.1, 0.4, 1.1]} p={[0, 2.7, 0]} />
    <Part g={G.cone} c="#2A7BEA" s={[1.3, 1.5, 1.3]} p={[0, 3.7, 0]} /><Part g={G.box} c="#5A3A22" s={[0.5, 0.9, 0.1]} p={[0, 0.5, 0.84]} /></group>
);
export const Fence: React.FC<{ r: number; a0: number; a1: number; step?: number }> = ({ r, a0, a1, step = 0.085 }) => (
  <group>{Array.from({ length: Math.floor((a1 - a0) / step) }, (_, i) => { const a = a0 + i * step; return <group key={i} position={[Math.sin(a) * r, 0, Math.cos(a) * r]} rotation={[0, a, 0]}>
    <Part g={G.box} c="#A8683A" s={[0.34, 1.05 + rand(i) * 0.2, 0.14]} p={[0, 0.5, 0]} r={[0, 0, (rand(i + 5) - 0.5) * 0.12]} />{i % 2 === 0 && <Part g={G.box} c="#8E5530" s={[1.7, 0.16, 0.1]} p={[0, 0.62, -0.1]} />}</group>; })}</group>
);

/** painted words on a wooden face; the plane is unlit so it always reads */
export const useLabel = (text: string, w = 1024, h = 256, color = "#FFF6DF") => useMemo(() => {
  const c = document.createElement("canvas"); c.width = w; c.height = h; const x = c.getContext("2d")!;
  let size = h * 0.8; x.font = `800 ${size}px BalooL`;
  while (x.measureText(text).width > w * 0.92) { size -= 4; x.font = `800 ${size}px BalooL`; }
  x.textAlign = "center"; x.textBaseline = "middle"; x.lineJoin = "round"; x.lineWidth = size * 0.2; x.strokeStyle = "#4A2810"; x.strokeText(text, w / 2, h * 0.56); x.fillStyle = color; x.fillText(text, w / 2, h * 0.56);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}, [text, w, h, color]);
export const Label: React.FC<{ text: string; s: [number, number]; p?: V3; r?: V3; color?: string }> = ({ text, s, p, r, color }) => {
  const map = useLabel(text, 1024, Math.round((1024 * s[1]) / s[0]), color);
  return <mesh userData={{ words: true }} position={p} rotation={r}><planeGeometry args={s} /><meshBasicMaterial map={map} transparent toneMapped={false} /></mesh>;
};
/** open wooden crate, the name painted on both long sides, ornaments inside */
export const Crate: React.FC<{ p?: V3; r?: V3; s?: number; fill?: number; name?: boolean }> = ({ p = [0, 0, 0], r, s = 1, fill = 1, name = true }) => (
  <group position={p} rotation={r} scale={s}>
    <Part g={G.box} c="#8E5530" s={[1.9, 0.08, 1.1]} p={[0, 0.04, 0]} />
    {[-1, 1].map((i) => <group key={i}><Part g={G.box} c="#B87442" s={[1.9, 0.72, 0.09]} p={[0, 0.4, 0.52 * i]} /><Part g={G.box} c="#A8683A" s={[0.09, 0.72, 1.1]} p={[0.92 * i, 0.4, 0]} />
      {name && <Label text="NEUPHORIA" s={[1.74, 0.46]} p={[0, 0.4, 0.575 * i]} r={[0, i === 1 ? 0 : Math.PI, 0]} />}</group>)}
    {fill > 0 && [[-0.6, -0.2], [0, -0.2], [0.6, -0.2], [-0.35, 0.2], [0.3, 0.2], [0, 0]].map(([x, z], i) => <Ornament key={i} p={[x, 0.42 + (i === 5 ? 0.34 : i % 2 ? 0.14 : 0.08) * fill, z]} s={0.95} c={i === 2 ? "#FFC832" : "#E8121F"} r={[0.3 * i, 0, 0.5 - i * 0.2]} />)}
  </group>
);

export const Ground: React.FC<{ r?: number; snow?: boolean }> = ({ r = 9.5 }) => {
  const rocks = useMemo(() => Array.from({ length: 34 }, (_, i) => { const a = rand(i) * Math.PI * 2, d = r + 2 + rand(i + 50) * 24; return { p: [Math.sin(a) * d, 0.05, Math.cos(a) * d] as V3, s: 0.2 + rand(i + 90) * 0.55 }; }), [r]);
  const tufts = useMemo(() => Array.from({ length: 46 }, (_, i) => { const a = rand(i + 7) * Math.PI * 2, d = 3.4 + rand(i + 31) * (r - 3.8); return [Math.sin(a) * d, 0.05, Math.cos(a) * d] as V3; }), [r]);
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.06, 0]} receiveShadow><circleGeometry args={[110, 48]} /><meshStandardMaterial color="#E39F45" roughness={0.95} /></mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.035, 0]} receiveShadow><circleGeometry args={[r + 0.35, 72]} /><meshStandardMaterial color="#B8EE5A" roughness={0.9} /></mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.01, 0]} receiveShadow><circleGeometry args={[r, 72]} /><meshStandardMaterial color="#6FBF36" roughness={0.9} /></mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.004, r / 2 + 12]} receiveShadow><planeGeometry args={[4.4, r + 24]} /><meshStandardMaterial color="#E9BC72" roughness={0.95} /></mesh>
      {rocks.map((q, i) => Math.abs(q.p[0]) > 3 && <Part key={i} g={G.low} c={i % 2 ? "#C9803C" : "#B9713A"} s={[q.s, q.s * 0.7, q.s]} p={q.p} rough={0.9} />)}
      {tufts.map((p, i) => Math.abs(p[0]) > 2.6 && <Part key={i} g={G.cone} c="#9BE04E" s={[0.1, 0.3, 0.1]} p={p} o={0} shadow={false} />)}
      {[0, 1, 2, 3, 4, 5, 6].map((i) => { const a = -1.5 + i * 0.5; return <group key={i} position={[Math.sin(a) * 46, 0, Math.cos(a) * 46]}><Part g={G.cyl} c={i % 2 ? "#C97A3E" : "#D68A4A"} s={[5 + i % 3, 7 + (i % 3) * 3, 5]} p={[0, 3, 0]} o={0} rough={0.95} /></group>; })}
    </group>
  );
};
