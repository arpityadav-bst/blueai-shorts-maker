import React from "react";
import { AbsoluteFill } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { Eye } from "./cast";
import { Cam, G, H, Lights, Part, Rig, V3, W } from "./core";
import { Label, Pine } from "./world";
import { DAY } from "./yt";

/** Desert that turns green, ghosts with HELP signs, the porter's cart, the summoning altar, the human hero, a dinner table. Feet on y = 0, faces to +z. */
const PI = Math.PI, rnd = (n: number) => { const x = Math.sin(n * 91.7 + 1.3) * 43758.5453; return x - Math.floor(x); };
const DUSK = "linear-gradient(#4B459E 0%, #E8705E 44%, #FFC56B 66%)";
const ROCKS = Array.from({ length: 40 }, (_, i) => { const a = rnd(i) * PI * 2, d = 12 + rnd(i + 50) * 26; return { p: [Math.sin(a) * d, 0.05, Math.cos(a) * d] as V3, s: 0.2 + rnd(i + 90) * 0.55 }; });
const TUFTS = Array.from({ length: 90 }, (_, i) => { const a = rnd(i + 7) * PI * 2, d = 0.8 + rnd(i + 31) * 9; return { x: Math.sin(a) * d, z: Math.cos(a) * d, d, c: i % 5 }; }).filter((t) => t.z < -1.2 || Math.abs(t.x) > 2.4 || t.z > 2.4);
const PEBBLES = Array.from({ length: 26 }, (_, i) => [-9 + rnd(i + 3) * 22, 2.6 + rnd(i + 17) * 3.4, 0.05 + rnd(i + 71) * 0.08]);
/** a round puff that bursts outward at frame `at`: smoke, never a row of balls */
export const Puff: React.FC<{ f: number; at: number; p: V3; s?: number; n?: number; c?: string; len?: number }> = ({ f, at, p, s = 1, n = 11, c = "#FFF0CC", len = 15 }) => { const t = (f - at) / len; if (t < 0 || t >= 1) return null; const q = 1 - (1 - t) ** 3;
  return <group position={p} scale={s}>{Array.from({ length: n }, (_, i) => { const a = i * 2.4, r = (0.35 + (i % 3) * 0.22) * (0.5 + q * 1.3); return <Part key={i} g={G.ball} c={i % 3 ? c : "#FFFFFF"} s={(0.16 + (i % 4) * 0.06) * (1 - t)} p={[Math.cos(a) * r, 0.18 + Math.abs(Math.sin(a)) * r * 0.75 + q * 0.2, Math.sin(a) * 0.35]} o={0} rough={1} shadow={false} />; })}</group>; };
/** sand all round, and a green patch of radius `grass` that spreads from `from` */
export const Desert: React.FC<{ grass?: number; from?: V3 }> = ({ grass = 0, from = [0, 0, 0] }) => <group>
  <mesh rotation={[-PI / 2, 0, 0]} position={[0, -0.03, 0]} receiveShadow><circleGeometry args={[120, 48]} /><meshStandardMaterial color="#EDB45C" roughness={0.95} /></mesh>
  {ROCKS.map((q, i) => <Part key={i} g={G.low} c={i % 2 ? "#C9803C" : "#B9713A"} s={[q.s, q.s * 0.7, q.s]} p={q.p} rough={0.9} />)}
  {Array.from({ length: 13 }, (_, i) => { const a = -2.3 + i * 0.38; return <Part key={i} g={G.ball} c={i % 2 ? "#E3A452" : "#DB9848"} s={[11 + (i % 3) * 3, 2.6 + (i % 4) * 0.8, 6]} p={[Math.sin(a) * 50, 0, -Math.cos(a) * 50]} o={0} rough={0.95} shadow={false} />; })}
  {PEBBLES.map((q, i) => <Part key={i} g={G.low} c={i % 2 ? "#D9A050" : "#CF9244"} s={[q[2], q[2] * 0.45, q[2]]} p={[q[0], 0.02, q[1]]} o={0.012} rough={0.9} />)}
  {[[-9, -9, 1.3], [-6.5, -13, 1.7], [15, -17, 1.8], [11.5, -10, 1.4], [15, -4, 1.3], [-11, -3, 1.4]].map(([x, z, s], i) => <Pine key={i} p={[x, 0, z]} s={s} />)}
  {grass > 0 && <group position={from}>
    <mesh rotation={[-PI / 2, 0, 0]} position={[0, -0.012, 0]} receiveShadow><circleGeometry args={[grass + 0.25, 72]} /><meshStandardMaterial color="#B8EE5A" roughness={0.9} /></mesh>
    <mesh rotation={[-PI / 2, 0, 0]} position={[0, 0.004, 0]} receiveShadow><circleGeometry args={[grass, 72]} /><meshStandardMaterial color="#6FBF36" roughness={0.9} /></mesh>
    {TUFTS.map((t, i) => { const up = Math.min(1, Math.max(0, (grass - t.d) / 0.7)); if (up <= 0) return null;
      return t.c ? <Part key={i} g={G.cone} c="#9BE04E" s={[0.1, 0.32 * up, 0.1]} p={[t.x, 0.12 * up, t.z]} o={0} shadow={false} /> : <group key={i} position={[t.x, 0, t.z]} scale={up}><Part g={G.cyl} c="#3F8F2A" s={[0.03, 0.3, 0.03]} p={[0, 0.15, 0]} o={0} /><Part g={G.ball} c={i % 2 ? "#FF8FB8" : "#FFFFFF"} s={[0.13, 0.05, 0.13]} p={[0, 0.31, 0]} o={0.01} shadow={false} /><Part g={G.ball} c="#FFD83F" s={0.05} p={[0, 0.35, 0]} o={0} shadow={false} /></group>; })}
  </group>}
</group>;
/** sky, light and ground in one. dusk 0 = noon, 1 = sunset */
export const Stage: React.FC<{ cam: Cam; dusk?: number; grass?: number; from?: V3; at?: V3; children: React.ReactNode }> = ({ cam, dusk = 0, grass = 0, from, at = [0, 0, 0], children }) => <AbsoluteFill style={{ background: DAY }}>
  <AbsoluteFill style={{ background: DUSK, opacity: dusk }} />
  <ThreeCanvas width={W} height={H} shadows flat camera={{ fov: 40 }}><Rig cam={cam} /><Lights night={dusk * 0.28} at={at} /><Desert grass={grass} from={from} />{children}</ThreeCanvas>
</AbsoluteFill>;

export const HelpSign: React.FC<{ p: V3; s?: number; r?: number }> = ({ p, s = 1, r = 0 }) => s <= 0 ? null : <group position={p} scale={s} rotation={[0, 0, r]}><Part g={G.box} c="#E5232E" s={[1.06, 0.46, 0.07]} /><Label text="HELP!" s={[1.0, 0.42]} p={[0, 0, 0.05]} color="#FFFFFF" /></group>;
/** a beaten worker, about 1.4 tall */
export const Ghost: React.FC<{ f: number; p: V3; s?: number; i?: number; sign?: number }> = ({ f, p, s = 1, i = 0, sign = 1 }) => s <= 0 ? null : <group position={[p[0], p[1] + 0.12 + 0.07 * Math.sin(f * 0.16 + i * 2), p[2]]} scale={s} rotation={[0, 0.12 * Math.sin(f * 0.09 + i), 0]}>
  <Part g={G.ball} c="#FFFFFF" s={[0.42, 0.46, 0.38]} p={[0, 0.92, 0]} glow="#BFDcFF" gi={0.3} /><Part g={G.cyl} c="#FFFFFF" s={[0.42, 0.6, 0.38]} p={[0, 0.62, 0]} glow="#BFDcFF" gi={0.3} />
  {[-1, 0, 1].map((j) => <Part key={j} g={G.ball} c="#FFFFFF" s={[0.15, 0.2, 0.22]} p={[j * 0.27, 0.32 + 0.03 * Math.sin(f * 0.3 + j * 2), 0]} glow="#BFDcFF" gi={0.3} />)}
  {[-1, 1].map((j) => <group key={j}><Part g={G.ball} c="#1B1014" s={[0.06, 0.085, 0.04]} p={[j * 0.15, 0.98, 0.35]} o={0} shadow={false} /><Part g={G.ball} c="#FFFFFF" s={[0.12, 0.2, 0.12]} p={[j * 0.46, 0.86 + 0.05 * Math.sin(f * 0.3 + j), 0.12]} r={[0, 0, j * 0.9]} glow="#BFDcFF" gi={0.3} /></group>)}
  <Part g={G.ball} c="#1B1014" s={[0.075, 0.1, 0.04]} p={[0, 0.76, 0.36]} o={0} shadow={false} /><HelpSign p={[0, 1.78, 0.1]} s={sign} r={0.05 * Math.sin(f * 0.3 + i)} />
</group>;
/** the golden ring that fills on the ground, 0 to 1 */
export const FillRing: React.FC<{ p: V3; v: number; r?: number }> = ({ p, v, r = 0.85 }) => <group position={p}>{Array.from({ length: 30 }, (_, i) => { const a = (i / 30) * PI * 2, on = v * 30 > i; return <Part key={i} g={G.box} c={on ? "#FFC21F" : "#FFF4D0"} s={[0.17, on ? 0.09 : 0.03, 0.13]} p={[Math.sin(a) * r, on ? 0.05 : 0.02, Math.cos(a) * r]} r={[0, a, 0]} o={on ? 0.012 : 0} glow="#FFB000" gi={on ? 0.9 : 0} shadow={false} />; })}</group>;
export const Coin: React.FC<{ p: V3; r?: V3; s?: number }> = ({ p, r = [PI / 2 - 0.35, 0, 0], s = 1 }) => <group position={p} rotation={r} scale={s}><Part g={G.cyl} c="#FFC21F" s={[0.17, 0.05, 0.17]} metal={0.35} rough={0.25} glow="#FFB000" gi={0.25} /><Part g={G.cyl} c="#FFE36B" s={[0.11, 0.06, 0.11]} o={0} glow="#FFD02E" gi={0.3} /></group>;
/** wooden handcart rolling to +x, the name on the side that faces the camera. handles end at x = -1.1, y = 0.62 */
export const HandCart: React.FC<{ p: V3; roll?: number; logs?: number; tilt?: number; children?: React.ReactNode }> = ({ p, roll = 0, logs = 0, tilt = 0, children }) => <group position={p} rotation={[0, 0, tilt]}>
  <Part g={G.box} c="#8E5530" s={[1.5, 0.08, 0.74]} p={[0, 0.42, 0]} />{[-1, 1].map((i) => <Part key={i} g={G.box} c="#B87442" s={[1.5, 0.46, 0.07]} p={[0, 0.66, 0.36 * i]} />)}{[-1, 1].map((i) => <Part key={i} g={G.box} c="#A8683A" s={[0.07, 0.46, 0.74]} p={[0.74 * i, 0.66, 0]} />)}
  <Label text="NEUPHORIA" s={[1.42, 0.42]} p={[0, 0.67, 0.405]} />
  {[-1, 1].map((i) => <group key={i} position={[0.1, 0.28, 0.44 * i]} rotation={[0, 0, -roll]}><Part g={G.tor} c="#5E3A20" s={[0.25, 0.25, 0.3]} /><Part g={G.box} c="#8C5A38" s={[0.46, 0.05, 0.04]} o={0.01} /><Part g={G.box} c="#8C5A38" s={[0.05, 0.46, 0.04]} o={0.01} /><Part g={G.ball} c="#FFC21F" s={0.06} o={0.01} /></group>)}
  {[-1, 1].map((i) => <Part key={i} g={G.cyl} c="#7D4E30" s={[0.04, 0.5, 0.04]} p={[-0.95, 0.6, 0.28 * i]} r={[0, 0, PI / 2]} />)}
  {Array.from({ length: logs }, (_, i) => <group key={i} position={[(i % 2) * 0.08 - 0.04, 0.84 + Math.floor(i / 3) * 0.17, ((i % 3) - 1) * 0.2]} rotation={[0, 0, PI / 2]}><Part g={G.cyl} c={i % 2 ? "#8C5A38" : "#7D4E30"} s={[0.1, 1.2, 0.1]} rough={0.8} /><Part g={G.cyl} c="#F0BE8A" s={[0.078, 1.22, 0.078]} o={0} /></group>)}{children}
</group>;
/** stone altar with an upright gate. lit 0 to 1 */
export const Altar: React.FC<{ p: V3; lit?: number; f?: number }> = ({ p, lit = 0, f = 0 }) => <group position={p}>
  <Part g={G.box} c="#8D93A3" s={[4.2, 0.22, 2.4]} p={[0, 0.11, 0]} rough={0.85} /><Part g={G.box} c="#A6ACBC" s={[3.4, 0.22, 1.7]} p={[0, 0.32, -0.2]} rough={0.85} />
  {Array.from({ length: 13 }, (_, i) => { const a = -0.35 + (i / 12) * (PI + 0.7), on = lit * 13 > i; return <group key={i} position={[Math.cos(a) * 1.6, 2.1 + Math.sin(a) * 1.75, -0.5]} rotation={[0, 0, a]}><Part g={G.box} c={i % 2 ? "#9AA1B2" : "#B4BAC9"} s={[0.5, 0.52, 0.5]} rough={0.85} /><Part g={G.box} c={on ? "#8FF3FF" : "#6C7384"} s={[0.2, 0.2, 0.06]} p={[0, 0, 0.26]} r={[0, 0, PI / 4]} o={0.01} glow="#38DDF5" gi={on ? 1.8 : 0} /></group>; })}
  {[-1, 1].map((i) => <group key={i}><Part g={G.box} c="#A6ACBC" s={[0.62, 1.3, 0.62]} p={[1.52 * i, 0.98, -0.5]} rough={0.85} /><Part g={G.box} c="#8D93A3" s={[0.8, 0.2, 0.8]} p={[1.52 * i, 0.5, -0.5]} rough={0.85} /></group>)}
  {lit >= 1 && <mesh position={[0, 2.0, -0.5]}><circleGeometry args={[1.4, 40]} /><meshBasicMaterial color={f % 8 < 4 ? "#BDF8FF" : "#9DF0FF"} toneMapped={false} /></mesh>}
</group>;
export type GiantPose = { step?: number; y?: number; head?: number; stern?: number; mouth?: number; armL?: V3; armR?: V3; sit?: number; lean?: number };
/** the human hero, 3 tall: brown hair, blue coat, red cape */
export const Giant: React.FC<{ p: V3; ry?: number; s?: number; pose?: GiantPose; hold?: React.ReactNode; holdL?: React.ReactNode }> = ({ p, ry = 0, s = 1, pose = {}, hold, holdL }) => { const { step = 0, y = 0, head = 0, stern = 0, mouth = 0, armL = [0, 0, -0.22], armR = [0, 0, 0.22], sit = 0, lean = 0 } = pose;
  return <group position={[p[0], p[1] + y - 0.72 * sit, p[2]]} rotation={[0, ry, 0]} scale={s}>
    {[-1, 1].map((i) => <group key={i} position={[0.26 * i, 0.95, 0]} rotation={[-step * i * 0.6 - 1.45 * sit, 0, i * 0.25 * sit]}><Part g={G.cap} c="#4A3A6E" s={[0.4, 0.44, 0.4]} p={[0, -0.36, 0]} /><Part g={G.ball} c="#7A4526" s={[0.24, 0.17, 0.34]} p={[0, -0.8, 0.1]} /><Part g={G.cyl} c="#8E5530" s={[0.23, 0.26, 0.23]} p={[0, -0.62, 0]} /></group>)}
    <group rotation={[lean, 0, 0]}>
      <Part g={G.cone} c="#D92B3A" s={[0.86, 2.0, 0.4]} p={[0, 1.3, -0.38]} rough={0.8} /><Part g={G.cap} c="#2F6FE0" s={[1.12, 0.6, 0.86]} p={[0, 1.5, 0]} /><Part g={G.cyl} c="#7A4526" s={[0.565, 0.15, 0.44]} p={[0, 1.18, 0]} /><Part g={G.box} c="#FFC832" s={[0.24, 0.2, 0.08]} p={[0, 1.18, 0.44]} metal={0.3} /><Part g={G.tor} c="#D92B3A" s={[0.36, 0.34, 0.7]} p={[0, 2.02, 0.02]} r={[PI / 2, 0, 0]} />
      {([[-1, armL], [1, armR]] as [number, V3][]).map(([i, r]) => <group key={i} position={[0.6 * i, 1.86, 0.02]} rotation={r}><Part g={G.ball} c="#FFC832" s={[0.24, 0.18, 0.24]} metal={0.3} rough={0.3} /><Part g={G.cap} c="#2F6FE0" s={[0.32, 0.36, 0.32]} p={[0, -0.38, 0]} /><Part g={G.ball} c="#F4BE92" s={0.18} p={[0, -0.86, 0]} />{i === 1 && hold && <group position={[0, -0.92, 0]}>{hold}</group>}{i === -1 && holdL && <group position={[0, -0.92, 0]}>{holdL}</group>}</group>)}
      <group position={[0, 2.12, 0]} rotation={[0, head, 0]}><Part g={G.ball} c="#F4BE92" s={[0.44, 0.45, 0.42]} p={[0, 0.36, 0]} /><Part g={G.ball} c="#6B3B1E" s={[0.49, 0.36, 0.46]} p={[0, 0.62, -0.08]} />{[-0.26, 0, 0.26].map((x, i) => <Part key={i} g={G.cone} c="#6B3B1E" s={[0.16, 0.26, 0.12]} p={[x, 0.6, 0.33]} r={[PI, 0, x]} o={0.012} />)}{[-1, 1].map((i) => <Part key={i} g={G.ball} c="#F4BE92" s={[0.09, 0.12, 0.08]} p={[0.44 * i, 0.34, 0]} />)}
        {[-1, 1].map((i) => <Eye key={i} p={[0.16 * i, 0.36, 0.39]} s={1.25} />)}{[-1, 1].map((i) => <Part key={i} g={G.cap} c="#4A2510" s={[0.07, 0.11, 0.06]} p={[0.17 * i, 0.5 - 0.05 * stern, 0.41]} r={[0, 0, i * (PI / 2 + 0.45 * stern)]} o={0.008} shadow={false} />)}<Part g={G.ball} c="#E9A87C" s={[0.07, 0.08, 0.08]} p={[0, 0.27, 0.43]} o={0.012} />
        {mouth > 0.2 ? <Part g={G.ball} c="#8A2135" s={[0.15, 0.09 * mouth, 0.05]} p={[0, 0.12, 0.38]} o={0.012} shadow={false} /> : <Part g={G.box} c="#8A3A2A" s={[0.17, 0.03, 0.03]} p={[0, 0.12, 0.41]} o={0} shadow={false} />}</group>
    </group></group>; };
/** dinner table made from a log crate, top at 0.8 */
export const CrateTable: React.FC<{ p?: V3; hop?: number }> = ({ p = [0, 0, 0], hop = 0 }) => <group position={[p[0], p[1] + hop, p[2]]}><Part g={G.box} c="#A8683A" s={[1.24, 0.7, 0.8]} p={[0, 0.35, 0]} />{[0.14, 0.36, 0.58].map((y) => <Part key={y} g={G.box} c="#C98A52" s={[1.28, 0.15, 0.84]} p={[0, y, 0]} o={0.015} />)}<Part g={G.box} c="#8E5530" s={[1.6, 0.1, 1.06]} p={[0, 0.75, 0]} /></group>;
/** a full plate: roast, tomato, leaf */
export const Dinner: React.FC<{ p?: V3; s?: number }> = ({ p = [0, 0.8, 0], s = 1 }) => <group position={p} scale={s}><Part g={G.cyl} c="#FFFFFF" s={[0.3, 0.05, 0.3]} p={[0, 0.03, 0]} o={0.016} /><Part g={G.cyl} c="#DDE9F5" s={[0.21, 0.06, 0.21]} p={[0, 0.03, 0]} o={0} /><Part g={G.ball} c="#B5642E" s={[0.16, 0.12, 0.13]} p={[-0.04, 0.13, 0]} o={0.014} rough={0.3} /><Part g={G.cyl} c="#FFF3DC" s={[0.028, 0.2, 0.028]} p={[-0.2, 0.19, 0]} r={[0, 0, 1]} o={0.012} /><Part g={G.ball} c="#E5232E" s={0.075} p={[0.14, 0.11, 0.08]} o={0.012} rough={0.2} /><Part g={G.ball} c="#57B93A" s={[0.1, 0.03, 0.06]} p={[0.11, 0.08, -0.1]} o={0.01} /></group>;
export const Fork: React.FC<{ p?: V3; r?: V3; s?: number }> = ({ p, r, s = 1 }) => <group position={p} rotation={r} scale={s}><Part g={G.cyl} c="#DDE6EE" s={[0.03, 0.4, 0.03]} metal={0.4} rough={0.25} o={0.014} /><Part g={G.box} c="#DDE6EE" s={[0.17, 0.05, 0.04]} p={[0, 0.21, 0]} o={0.014} />{[-1, 0, 1].map((i) => <Part key={i} g={G.box} c="#DDE6EE" s={[0.035, 0.16, 0.035]} p={[i * 0.066, 0.3, 0]} o={0.01} />)}</group>;
