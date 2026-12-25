import React, { useMemo } from "react";
import * as THREE from "three";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { Cam, H, Lights, Rig, V3, W } from "./core";
import { BOX, CONE, CYL, Cloud, Fine as M, Flower, LOW, Lawn, SPH, Words, bark, grass, needles, rings, rnd, sand, wood } from "./fine";

/** An example of the fine grade: props and a living ground, built with fine.tsx. Learn how it is built, never copy what is in it. It has no character on purpose: see FINE.md.
 *  Wood has grain, a pile is held by stakes, a stump has roots, the ground is alive with what belongs there, and the far things are paler than the near ones. */
const PI = Math.PI, sin = Math.sin, cos = Math.cos;

// ---------------------------------------------------------------- wood
const Timber: React.FC<{ p: V3; r?: V3; len?: number; rad?: number; seed?: number }> = ({ p, r, len = 1.3, rad = 0.125, seed = 0 }) => <group position={p} rotation={r}>
  <M g={CYL} map={bark()} rep={[2, 1]} c={seed % 2 ? "#FFFFFF" : "#F1E2D0"} s={[rad, len, rad]} rough={0.9} o={0.016} />
  {[-1, 1].map((i) => <M key={i} g={CYL} map={rings()} s={[rad * 0.97, 0.012, rad * 0.97]} p={[0, i * (len / 2 + 0.004), 0]} o={0} rough={0.8} shadow={false} />)}</group>;
const Pile: React.FC<{ p: V3 }> = ({ p }) => <group position={p} rotation={[0, 0.5, 0]}>
  {[[-0.39, 0, 4], [-0.13, 0, 4], [0.13, 0, 4], [0.39, 0, 4], [-0.26, 1, 3], [0, 1, 3], [0.26, 1, 3], [-0.13, 2, 2], [0.13, 2, 2], [0, 3, 1]].map(([x, l], i) => <Timber key={i} seed={i} p={[x, 0.125 + l * 0.218, rnd(i + 5) * 0.08]} r={[PI / 2, 0, 0]} len={1.28 + rnd(i) * 0.12} rad={0.122 + rnd(i + 9) * 0.012} />)}
  {[-0.62, 0.62].map((x) => <M key={x} g={CYL} map={wood("post", "#7A4A26", "#4E2C14", "#93603A")} s={[0.045, 0.62, 0.045]} p={[x, 0.3, 0.2]} r={[0, 0, x * -0.12]} rough={0.9} />)}</group>;
const Stump: React.FC<{ p: V3 }> = ({ p }) => <group position={p}>
  <M g={CYL} map={bark()} rep={[3, 1]} s={[0.3, 0.36, 0.3]} p={[0, 0.18, 0]} rough={0.9} /><M g={CYL} map={rings()} s={[0.285, 0.012, 0.285]} p={[0, 0.366, 0]} o={0} rough={0.8} />
  {[0, 1, 2, 3, 4].map((i) => <M key={i} g={SPH} map={bark()} s={[0.16, 0.09, 0.2]} p={[sin(i * 1.26) * 0.3, 0.05, cos(i * 1.26) * 0.3]} r={[0, i * 1.26, 0]} rough={0.9} />)}
  {/* the axe, struck into the stump */}
  <group position={[0.02, 0.38, 0.02]} rotation={[0.15, 0.5, -0.5]}><M g={CYL} map={wood("handle", "#C98B4E", "#9A6230", "#E2AC70")} s={[0.028, 0.92, 0.028]} p={[0, 0.5, 0]} rough={0.6} o={0.012} />
    <M g={BOX} c="#B9C2CC" s={[0.3, 0.2, 0.05]} p={[0.1, 0.1, 0]} metal={0.85} rough={0.25} o={0.012} /><M g={BOX} c="#E8EEF4" s={[0.05, 0.22, 0.052]} p={[0.25, 0.1, 0]} metal={0.9} rough={0.15} o={0} /></group>
  {[[0.36, 0.1, 0.13], [-0.34, 0.16, 0.1], [0.3, 0.3, 0.08]].map(([x, z, s], i) => <group key={i} position={[x, 0, z]} scale={s * 8}><M g={CYL} c="#FFF3DC" s={[0.012, 0.05, 0.012]} p={[0, 0.025, 0]} o={0.003} /><M g={SPH} c="#E5412F" s={[0.035, 0.022, 0.035]} p={[0, 0.055, 0]} o={0.003} rough={0.35} />
    {[0, 1, 2].map((d) => <M key={d} g={SPH} c="#FFFFFF" s={0.006} p={[sin(d * 2.1) * 0.02, 0.07, cos(d * 2.1) * 0.02]} o={0} flat shadow={false} />)}</group>)}</group>;

// ---------------------------------------------------------------- a pine with scalloped skirts, bark and roots
const SKIRT = (() => { const g = new THREE.ConeGeometry(1, 1, 64, 6, true), pos = g.attributes.position; for (let i = 0; i < pos.count; i++) { const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i), a = Math.atan2(z, x), low = Math.max(0, 0.5 - y - 0.55) / 0.45, k = 1 + low * 0.13 * sin(a * 9);
  pos.setXYZ(i, x * k, y - low * 0.1 * Math.abs(sin(a * 4.5)), z * k); } g.computeVertexNormals(); return g; })();
const Pine: React.FC<{ p: V3; s?: number; seed?: number }> = ({ p, s = 1, seed = 0 }) => <group position={p} scale={s} rotation={[0, seed, 0]}>
  <M g={new THREE.CylinderGeometry(0.15, 0.24, 1.5, 24)} map={bark()} rep={[2, 2]} p={[0, 0.75, 0]} rough={0.95} />
  {[0, 1, 2, 3].map((i) => <M key={i} g={SPH} map={bark()} s={[0.2, 0.1, 0.32]} p={[sin(i * 1.57 + 0.4) * 0.26, 0.05, cos(i * 1.57 + 0.4) * 0.26]} r={[0, i * 1.57 + 0.4, 0]} rough={0.95} />)}
  {[0, 1, 2, 3].map((i) => <M key={i} g={SKIRT} map={needles()} rep={[5, 1]} c={["#D9F4F2", "#E6FAF8", "#F2FFFE", "#FFFFFF"][i]} s={[1.08 - i * 0.22, 1.22 - i * 0.1, 1.08 - i * 0.22]} p={[0, 1.45 + i * 0.72, 0]} r={[0, i * 0.7, 0]} rough={0.75} o={0.024} />)}
  {[[0.5, 1.25, 0.5], [-0.6, 1.3, 0.3], [0.2, 2.0, 0.6]].map(([x, y, z], i) => <M key={i} g={SPH} c="#8A5A32" s={[0.05, 0.085, 0.05]} p={[x, y, z]} rough={0.9} o={0.008} />)}</group>;

// ---------------------------------------------------------------- the sign: planks with grain, nails, a bird
const Sign: React.FC<{ p: V3; lines: string[] }> = ({ p, lines }) => { const w = 3, y = 3; return <group position={p}>
  {[-1, 1].map((i) => <group key={i}><M g={CYL} map={wood("post", "#7A4A26", "#4E2C14", "#93603A")} s={[0.11, y + 0.9, 0.11]} p={[i * w * 0.4, (y + 0.9) / 2, -0.16]} rough={0.9} /><M g={SPH} c="#63B838" s={[0.3, 0.1, 0.3]} p={[i * w * 0.4, 0.04, -0.16]} o={0} rough={1} shadow={false} /></group>)}
  {[0, 1, 2].map((i) => <M key={i} g={BOX} map={wood("board" + i, ["#B06B3A", "#A6622F", "#B87242"][i], "#7C4420", "#CE8B56")} s={[w + (i === 1 ? 0.06 : 0), 0.46, 0.14]} p={[(i - 1) * 0.02, y + (1 - i) * 0.48, 0]} r={[0, 0, (i - 1) * 0.008]} rough={0.75} />)}
  {[-1, 1].flatMap((i) => [0, 1, 2].map((j) => <M key={i + "" + j} g={SPH} c="#D7DCE2" s={0.028} p={[i * (w / 2 - 0.12), y + (1 - j) * 0.48, 0.075]} metal={0.9} rough={0.25} o={0.004} shadow={false} />))}
  {lines.map((t, i) => <Words key={t} text={t} s={[w * 0.9, w * 0.22]} p={[0, y + ((lines.length - 1) / 2 - i) * w * 0.225, 0.085]} />)}
  <group position={[0.9, y + 0.76, 0]} rotation={[0, -0.6, 0]}><M g={SPH} c="#E8503A" s={[0.085, 0.075, 0.11]} p={[0, 0.07, 0]} o={0.008} rough={0.5} /><M g={SPH} c="#E8503A" s={0.055} p={[0, 0.15, 0.07]} o={0.008} /><M g={CONE} c="#FFC532" s={[0.018, 0.05, 0.018]} p={[0, 0.145, 0.135]} r={[PI / 2, 0, 0]} o={0.004} />
    <M g={SPH} c="#1B1310" s={0.011} p={[0.03, 0.165, 0.105]} o={0} flat shadow={false} /><M g={BOX} c="#B93A28" s={[0.06, 0.012, 0.13]} p={[0, 0.08, -0.13]} r={[0.5, 0, 0]} o={0.006} /></group></group>; };

// ---------------------------------------------------------------- the ground: painted grass, blades, flowers, stones, chips; sand, dunes, clouds beyond
const KEEP: [number, number, number][] = [[0.2, 0, 1.4], [-1.75, 0.7, 0.95], [1.55, 0.9, 0.55], [1.7, -1.3, 0.5], [-3.7, -2.76, 0.3], [-1.3, -2.76, 0.3]];
const free = (x: number, z: number) => KEEP.every(([a, b, r]) => Math.hypot(x - a, z - b) > r);
const Land: React.FC = () => <>
  <mesh rotation={[-PI / 2, 0, 0]} position={[0, -0.05, 20]} receiveShadow><circleGeometry args={[220, 64]} /><meshStandardMaterial map={useMemo(() => { const t = sand().clone(); t.repeat.set(60, 60); t.needsUpdate = true; return t; }, [])} roughness={0.95} /></mesh>
  <mesh rotation={[-PI / 2, 0, 0]} position={[0, -0.02, -1]} receiveShadow><circleGeometry args={[9.9, 96]} /><meshStandardMaterial color="#B5EC62" roughness={0.9} /></mesh>
  <mesh rotation={[-PI / 2, 0, 0]} position={[0, 0, -1]} receiveShadow><circleGeometry args={[9.5, 96]} /><meshStandardMaterial map={useMemo(() => { const t = grass().clone(); t.repeat.set(5, 5); t.needsUpdate = true; return t; }, [])} roughness={0.95} /></mesh>
  <Lawn r={9.3} at={[0, 0, -1]} free={free} />
  {Array.from({ length: 46 }, (_, i) => { const a = rnd(i + 70) * PI * 2, d = 0.9 + Math.sqrt(rnd(i + 71)) * 7.6, x = sin(a) * d, z = cos(a) * d - 0.6; return free(x, z) ? <Flower key={i} p={[x, 0, z]} c={["#FF8FB8", "#FFFFFF", "#FFD23A", "#C89BFF", "#FF9A5C"][i % 5]} s={0.8 + rnd(i) * 0.6} /> : null; })}
  {Array.from({ length: 34 }, (_, i) => { const a = rnd(i + 170) * PI * 2, d = 1.2 + rnd(i + 171) * 8, x = sin(a) * d, z = cos(a) * d - 0.8, s = 0.05 + rnd(i + 3) * 0.09; return free(x, z) && z < 4 ? <M key={i} g={LOW} c={i % 2 ? "#C9C2B4" : "#AFA89B"} s={[s, s * 0.6, s * 0.8]} p={[x, s * 0.25, z]} r={[0, i, 0]} o={0.008} rough={0.9} /> : null; })}
  {Array.from({ length: 30 }, (_, i) => { const a = rnd(i + 270) * PI * 2, d = 0.42 + rnd(i + 271) * 0.75; return <M key={i} g={BOX} c={i % 2 ? "#F3C98C" : "#E0A862"} s={[0.07, 0.012, 0.035]} p={[1.55 + sin(a) * d, 0.012, 0.9 + cos(a) * d]} r={[0, i * 1.7, 0]} o={0} rough={0.8} />; })}
  {/* beyond the grove: more pines, bushes, dunes that fade with distance, clouds */}
  {([[-4.6, -4.2, 1.15], [4.7, -5.2, 1.3], [-7, -7.5, 1.4], [0.4, -6.4, 1.1], [7.4, -2, 1.2], [-6.6, -0.8, 1.0], [3.2, -8, 1.45]] as V3[]).map(([x, z, s], i) => <Pine key={i} p={[x, 0, z]} s={s} seed={i} />)}
  {([[-3.6, -3.3, 0.5], [3.4, -2.6, 0.45], [-0.6, -4.6, 0.6], [5.4, 0.4, 0.4], [-5, 1.6, 0.5]] as V3[]).map(([x, z, s], i) => <group key={i} position={[x, 0, z]} scale={s}>{[[0, 0.55, 0, 1], [0.7, 0.42, 0.1, 0.75], [-0.65, 0.4, 0.15, 0.7], [0.1, 0.4, 0.6, 0.65]].map(([a, b, c, r], j) => <M key={j} g={SPH} map={needles()} c={j % 2 ? "#C8F27A" : "#B2E866"} s={[r, r * 0.82, r]} p={[a, b, c]} rough={0.9} o={0.022} />)}
    {[0, 1, 2].map((j) => <M key={j} g={SPH} c="#E5412F" s={0.07} p={[sin(j * 2.2) * 0.75, 0.65 + j * 0.1, cos(j * 2.2) * 0.6 + 0.3]} o={0.01} rough={0.3} />)}</group>)}
  {Array.from({ length: 26 }, (_, i) => { const a = (i / 26) * PI * 2, far = 75 + (i % 3) * 45, t = (i % 3) / 2; return <M key={i} g={SPH} c={["#EFAE56", "#F3C078", "#F6D39C"][i % 3]} s={[26 + (i % 4) * 7, 3 + (i % 5) * 1.1 + t * 3.5, 10]} p={[sin(a) * far, -0.6, cos(a) * far + 10]} r={[0, a, 0]} o={0} rough={1} shadow={false} />; })}
  {([[-24, 13.5, -75, 4.2], [12, 16, -95, 5.5], [34, 11.5, -70, 3.6], [-46, 11, -60, 3.8], [-6, 19, -120, 6]] as [number, number, number, number][]).map(([x, y, z, s], i) => <Cloud key={i} p={[x, y, z]} s={s} />)}
  {[[-8.5, 8.3, -26], [-7.2, 8.8, -27], [-9.9, 9.0, -28]].map(([x, y, z], i) => <group key={i} position={[x, y, z]}>{[-1, 1].map((j) => <M key={j} g={BOX} c="#3A2A3A" s={[0.55, 0.05, 0.16]} p={[j * 0.26, 0.07, 0]} r={[0, 0, j * 0.35]} o={0} flat shadow={false} />)}</group>)}
  {[[-0.9, 0.55, 1.6, "#FF8FB8"], [2.5, 0.9, 0.2, "#FFFFFF"], [-2.6, 1.5, -0.6, "#FFD23A"]].map(([x, y, z, c], i) => <group key={i} position={[x as number, y as number, z as number]} rotation={[0.4, i * 1.3, 0]}>{[-1, 1].map((j) => <M key={j} g={SPH} c={c as string} s={[0.07, 0.004, 0.055]} p={[j * 0.055, 0, 0]} r={[0, 0, j * 0.7]} o={0.004} shadow={false} />)}<M g={SPH} c="#3A2114" s={[0.012, 0.012, 0.05]} o={0} shadow={false} /></group>)}
</>;

const CAM: Cam = { pos: [3.314229788665079, 4.696941090436654, 13.389582544371871], at: [-1.4296373903782333, 0.5223379728785398, -5.585886171801379], fov: 40 };
const Look: React.FC = () => { const near = Math.min(1, useCurrentFrame() / 300) * 0.16;  // the camera comes a little closer over ten seconds: a picture never stands quite still
  const cam: Cam = { ...CAM, pos: CAM.pos.map((v, i) => v + (CAM.at[i] - v) * near) as V3 };
  return <AbsoluteFill style={{ background: "linear-gradient(#3E9DF5 0%, #6FC0FF 22%, #A9DEFF 40%, #FFE9BE 52%, #FFD58F 60%)" }}>
  <AbsoluteFill style={{ background: "radial-gradient(circle at 78% 17%, rgba(255,250,220,0.95) 0%, rgba(255,240,190,0.55) 5%, rgba(255,235,180,0) 18%)" }} />
  <ThreeCanvas width={W} height={H} shadows flat camera={{ fov: 40 }}>
    <Rig cam={cam} /><Lights at={[0, 0, 0]} />
    <directionalLight position={[-7, 6, -9]} intensity={1.5} color="#BFE4FF" /><directionalLight position={[5, 2.5, 9]} intensity={0.45} color="#FFE3B8" />
    <fog attach="fog" args={["#FFE6BC", 26, 150]} />
    <Land />
    <Sign p={[-2.5, 0, -2.6]} lines={["THE LAST", "CLEARING"]} /><Pine p={[1.7, 0, -1.3]} s={1.22} seed={2} /><Pile p={[-1.75, 0, 0.7]} /><Stump p={[1.55, 0, 0.9]} />
  </ThreeCanvas></AbsoluteFill>; };
export default Look;
