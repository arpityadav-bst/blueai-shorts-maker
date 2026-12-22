import React from "react";
import * as THREE from "three";
import { Bob, BobPose } from "./cast";
import { G, Part, V3, mixV } from "./core";
import { Label, Pine } from "./world";
import { PI } from "./reel";

/** Small things every Neuphoria story needs: the knee high minion house, the worker who moves out of it, prices, logs, a tree with a trunk to chop. */
export const Axe: React.FC<{ s?: number; p?: V3; r?: V3 }> = ({ s = 1, p, r }) => <group position={p} rotation={r} scale={s}><Part g={G.cyl} c="#8C5A38" s={[0.05, 1.05, 0.05]} rough={0.8} />
  <Part g={G.box} c="#C9D2DC" s={[0.34, 0.26, 0.07]} p={[0.17, 0.42, 0]} metal={0.4} rough={0.3} /><Part g={G.box} c="#F2F6FA" s={[0.06, 0.32, 0.05]} p={[0.35, 0.42, 0]} o={0.012} metal={0.3} rough={0.2} /></group>;
/** a stretched arm between two points: his own is too short to reach round his belly */
export const Reach: React.FC<{ a: V3; b: V3 }> = ({ a, b }) => { const d = new THREE.Vector3(b[0] - a[0], b[1] - a[1], b[2] - a[2]), e = new THREE.Euler().setFromQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize()));
  return <><Part g={G.cap} c="#FFC93C" s={[0.27, d.length() / 2, 0.27]} p={mixV(a, b, 0.5)} r={[e.x, e.y, e.z]} /><Part g={G.ball} c="#FFC93C" s={0.17} p={b} /></>; };
export const HardHat: React.FC = () => <group position={[0, 1.66, 0.02]}><Part g={G.ball} c="#FF7A1A" s={[0.37, 0.27, 0.37]} rough={0.25} /><Part g={G.cyl} c="#FF7A1A" s={[0.47, 0.05, 0.5]} p={[0, -0.02, 0.05]} rough={0.25} /><Part g={G.box} c="#FFB36B" s={[0.1, 0.06, 0.62]} p={[0, 0.25, 0]} o={0.01} /></group>;
/** the hire: the same bean as Bob, knee high, in a hard hat */
export const Hire: React.FC<{ p: V3; ry: number; pose: BobPose; axe?: React.ReactNode; s?: number }> = ({ p, ry, pose, axe, s = 0.4 }) => <group position={[p[0], (pose.y ?? 0) * s + p[1], p[2]]} rotation={[0, ry, 0]} scale={s}><Bob pose={{ ...pose, y: 0 }} hold={axe} /><HardHat /></group>;
export const Bean: React.FC<{ p: V3 }> = ({ p }) => <group position={p} scale={0.15}><Part g={G.cap} c="#FFD83F" s={[0.9, 0.7, 0.3]} o={0.05} /><Part g={G.ball} c="#FF7A1A" s={[0.55, 0.35, 0.25]} p={[0, 0.62, 0.05]} o={0.05} /></group>;
/** the small price sign behind the plot. turn 0 = first price, 1 = the next one with two workers */
export const PriceSign: React.FC<{ p: V3; now: string; next?: string; turn?: number; hop?: number }> = ({ p, now, next = "", turn = 0, hop = 0 }) => <group position={[p[0], hop, p[2] - 0.62]}><Part g={G.cyl} c="#7D4E30" s={[0.05, 1.1, 0.05]} p={[0, 0.55, -0.05]} />
  <group position={[-0.3 * turn, 1.3 + 0.34 * turn, 0.1 + 0.5 * turn]} rotation={[0, turn * PI * 2, 0]} scale={1 + 0.65 * turn}><Part g={G.box} c="#B87442" s={[1.0, 0.56, 0.1]} />{turn < 0.5 ? <Label text={now} s={[0.8, 0.46]} p={[0, 0, 0.06]} color="#FFD83F" />
    : <><Label text={next} s={[0.56, 0.4]} p={[-0.2, 0, 0.06]} color="#FFD83F" /><Bean p={[0.2, -0.02, 0.09]} /><Bean p={[0.37, -0.02, 0.09]} /></>}</group></group>;
export const Chalk: React.FC<{ p: V3; glow?: number }> = ({ p, glow = 0 }) => <group position={[p[0], 0.02, p[2]]}>{[[0, 0.46, 0.96, 0.07], [0, -0.46, 0.96, 0.07], [0.46, 0, 0.07, 0.96], [-0.46, 0, 0.07, 0.96]].map(([x, z, w, d], i) => <Part key={i} g={G.box} c="#FFFFFF" s={[w, 0.03, d]} p={[x, 0.05 * glow, z]} o={0} rough={1} shadow={false} glow="#FFE36B" gi={glow * 1.6} />)}</group>;
export const House: React.FC<{ p: V3; s: number; door?: number; shiver?: number }> = ({ p, s, door = 0, shiver = 0 }) => s <= 0 ? null : <group position={[p[0], 0, p[2]]} scale={[s, s, s]} rotation={[0, 0, shiver]}>
  <Part g={G.box} c="#F3E3C2" s={[0.8, 0.56, 0.7]} p={[0, 0.28, 0]} /><mesh position={[0, 0.76, 0]} rotation={[0, PI / 4, 0]} castShadow><coneGeometry args={[0.68, 0.46, 4]} /><meshStandardMaterial color="#2A7BEA" roughness={0.5} /></mesh>
  <Part g={G.box} c="#8E5530" s={[0.12, 0.26, 0.12]} p={[0.2, 0.9, -0.05]} /><Part g={G.box} c="#2B1A10" s={[0.32, 0.42, 0.02]} p={[0, 0.22, 0.35]} o={0} />
  <group position={[-0.16, 0.22, 0.365]} rotation={[0, -door * 1.9, 0]}><Part g={G.box} c="#B5652F" s={[0.32, 0.42, 0.04]} p={[0.16, 0, 0]} o={0.018} /><Part g={G.ball} c="#FFD23B" s={0.03} p={[0.27, 0, 0.04]} o={0.008} /></group></group>;
export const Count: React.FC<{ p: V3; n: string; s: number }> = ({ p, n, s }) => s <= 0 ? null : <group position={p} scale={s}><Label text={n} s={[1.0, 0.62]} color="#FFFFFF" /></group>;

export const Log: React.FC<{ p: V3; r: V3 }> = ({ p, r }) => <group position={p} rotation={r}><Part g={G.cyl} c="#8C5A38" s={[0.1, 0.85, 0.1]} rough={0.8} /><Part g={G.cyl} c="#F0BE8A" s={[0.078, 0.87, 0.078]} o={0} /></group>;
const FRONT: [number, number, string][] = [[-2.6, 0.9, "#FFFFFF"], [-1.7, 2.1, ""], [-0.6, 1.2, ""], [0.3, 2.4, "#FF8FB8"], [1.1, 1.0, ""], [2.0, 2.0, ""], [2.9, 1.1, "#FFFFFF"], [3.8, 2.3, ""], [4.6, 1.0, "#FF8FB8"], [5.6, 1.9, ""], [6.6, 1.0, ""], [7.3, 2.0, "#FFFFFF"], [-1.2, 3.3, "#FF8FB8"], [1.6, 3.4, ""], [3.2, 3.2, "#FFFFFF"], [5.0, 3.1, ""]];
/** flowers and grass tufts in front of the action */
export const Meadow: React.FC<{ x?: number }> = ({ x: dx = 0 }) => <group position={[dx, 0, 0]}>
    {FRONT.map(([x, z, c], i) => c ? <group key={i} position={[x, 0, z]}><Part g={G.cyl} c="#3F8F2A" s={[0.025, 0.3, 0.025]} p={[0, 0.15, 0]} o={0} />{[0, 1, 2, 3, 4].map((j) => <Part key={j} g={G.ball} c={c} s={[0.07, 0.04, 0.07]} p={[Math.sin(j * 1.26) * 0.08, 0.31, Math.cos(j * 1.26) * 0.08]} o={0.01} shadow={false} />)}<Part g={G.ball} c="#FFD83F" s={0.05} p={[0, 0.33, 0]} o={0} shadow={false} /></group>
      : <group key={i} position={[x, 0, z]}>{[-1, 0, 1].map((j) => <Part key={j} g={G.cone} c="#9BE04E" s={[0.09, 0.34 - Math.abs(j) * 0.08, 0.09]} p={[j * 0.11, 0.13, 0]} r={[0, 0, -j * 0.3]} o={0} shadow={false} />)}</group>)}
</group>;
/** a pine on a tall trunk, so the axe can be seen landing */
export const TallPine: React.FC<{ s?: number }> = ({ s = 1.05 }) => <><Part g={G.cyl} c="#7D4E30" s={[0.2, 1.3, 0.2]} p={[0, 0.65, 0]} rough={0.8} /><Pine p={[0, 0.95, -0.1]} s={s} /></>;
