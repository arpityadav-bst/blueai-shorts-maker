import React from "react";
import * as THREE from "three";
import { G, Part, V3, lerp, mixC } from "./core";

/** Everyone stands on y = 0 and faces +z. */
const lathe = (pts: [number, number][], seg = 32) => new THREE.LatheGeometry(pts.map(([x, y]) => new THREE.Vector2(x, y)), seg);
export const smooth = (pts: [number, number][], n = 26) => lathe(new THREE.SplineCurve(pts.map(([x, y]) => new THREE.Vector2(x, y))).getPoints(n).map((v) => [Math.max(0.001, v.x), v.y] as [number, number]));
const tint = (g: THREE.BufferGeometry, stops: [number, string][]) => {
  const p = g.attributes.position, c = new Float32Array(p.count * 3), col = new THREE.Color();
  for (let i = 0; i < p.count; i++) {
    const y = p.getY(i); let a = stops[0], b = stops[stops.length - 1];
    for (let j = 0; j < stops.length - 1; j++) if (y >= stops[j][0] && y <= stops[j + 1][0]) { a = stops[j]; b = stops[j + 1]; }
    const t = Math.min(1, Math.max(0, (y - a[0]) / (b[0] - a[0] || 1)));
    col.set(a[1]).lerp(new THREE.Color(b[1]), t); c.set([col.r, col.g, col.b], i * 3);
  }
  g.setAttribute("color", new THREE.BufferAttribute(c, 3)); return g;
};
export const grin = (() => { const s = new THREE.Shape(); s.moveTo(-1, 0); s.quadraticCurveTo(0, -0.16, 1, 0); s.absarc(0, 0, 1, 0, -Math.PI, true); return new THREE.ExtrudeGeometry(s, { depth: 0.14, bevelEnabled: false, curveSegments: 18 }); })();
const bobBody = tint(smooth([[0, 0.28], [0.36, 0.3], [0.5, 0.55], [0.5, 0.9], [0.42, 1.3], [0.36, 1.55], [0.2, 1.76], [0, 1.82]]), [[0.28, "#FF8A1E"], [0.75, "#FFB52E"], [1.1, "#FFD83F"], [1.82, "#FFE95C"]]);

export const Eye: React.FC<{ p: V3; s?: number; look?: [number, number]; white?: boolean; lid?: number; skin?: string }> = ({ p, s = 1, look = [0, 0], white, lid = 0, skin = "#fff" }) => white ? (
  <group position={p} scale={s}>
    <Part g={G.ball} c="#fff" s={0.2} o={0.018} rough={0.2} />
    <Part g={G.ball} c="#1B1014" s={[0.1, 0.1, 0.06]} p={[look[0] * 0.09, look[1] * 0.09, 0.16]} o={0} rough={0.2} shadow={false} />
    <Part g={G.ball} c="#fff" s={0.028} p={[look[0] * 0.09 + 0.035, look[1] * 0.09 + 0.045, 0.215]} o={0} glow="#fff" shadow={false} />
    {lid > 0 && <Part g={G.ball} c={skin} s={[0.22, 0.22, 0.22]} p={[0, 0.2 * (1 - lid) + 0.03, -0.02 + 0.05 * lid]} o={0} />}
  </group>
) : (
  <group position={p} scale={s}>
    <Part g={G.ball} c="#24160F" s={[0.058, 0.066, 0.035]} o={0} rough={0.2} shadow={false} />
    <Part g={G.ball} c="#fff" s={0.017} p={[0.018, 0.026, 0.03]} o={0} glow="#fff" shadow={false} />
  </group>
);

export type BobPose = { sit?:number; armL?: V3; armR?: V3; step?: number; squash?: number; lean?: V3; y?: number; mouth?: number; look?: [number, number] };
/** Bob: the game's yellow villager. mouth 0 = closed smile, 1 = wide open. step swings the legs. */
export const Bob: React.FC<{ pos?: V3; ry?: number; s?: number; pose?: BobPose; hat?: "red" | "none"; bow?: boolean; hold?: React.ReactNode }> = ({ pos = [0, 0, 0], ry = 0, s = 1, pose = {}, hat = "none", bow, hold }) => {
  const { armL = [0, 0, -0.5], armR = [0, 0, 0.5], step = 0, squash = 1, lean = [0, 0, 0], y = 0, mouth = 0.5, look = [0, 0] } = pose;
  const w = 1 / Math.sqrt(squash);
  return (
    <group position={[pos[0], pos[1] + y, pos[2]]} rotation={[0, ry, 0]} scale={s}>
      {[-1, 1].map((i) => <Part key={i} g={G.cap} c="#FF8A1E" s={[0.26, 0.2, 0.28]} p={[0.2 * i, 0.2+.12*(pose.sit||0), step * i * 0.28+.46*(pose.sit||0)]} r={[-step * i * 0.7-1.21*(pose.sit||0), 0, 0]} />)}
      <group scale={[w, squash, w]} rotation={lean}>
        <Part g={bobBody} vc o={0.032} rough={0.35} />
        {[-1, 1].map((i) => <Eye key={i} p={[0.21 * i + look[0] * 0.03, 1.42 + look[1] * 0.03, 0.31]} />)}
        {mouth < 0.2 ? <Part g={G.ball} c="#7A2433" s={[0.15 - mouth * 0.3, 0.03 + Math.max(0, mouth - 0.1) * 0.6, 0.06]} p={[0, 1.18, 0.42]} o={0.012} oc="#4A1620" shadow={false} /> : <>
          <Part g={grin} c="#8A2135" s={[0.25, 0.1 + 0.2 * mouth, 1]} p={[0, 1.25, 0.33]} o={0.016} oc="#4A1620" shadow={false} />
          <Part g={grin} c="#FF7E8A" s={[0.15, 0.09 * mouth, 1]} p={[0, 1.19 - 0.12 * mouth, 0.34]} o={0} shadow={false} /></>}
        {([[-1, armL], [1, armR]] as [number, V3][]).map(([i, r]) => (
          <group key={i} position={[0.42 * i, 0.98, 0.04]} rotation={r}>
            <Part g={G.cap} c="#FFC93C" s={[0.2, 0.3, 0.2]} p={[0, -0.26, 0]} />
            {i === 1 && hold && <group position={[0, -0.56, 0]}>{hold}</group>}
          </group>
        ))}
        {hat === "red" && (<group position={[0, 1.72, 0]}>
          <Part g={G.cyl} c="#fff" s={[0.34, 0.12, 0.34]} /><Part g={G.cone} c="#E5232E" s={[0.31, 0.5, 0.31]} p={[0, 0.28, 0]} /><Part g={G.ball} c="#fff" s={0.1} p={[0, 0.56, 0]} />
        </group>)}
        {bow && <group position={[0.2, 1.74, 0.1]} rotation={[0, 0, -0.3]}>{[-1, 1].map((i) => <Part key={i} g={G.ball} c="#FF5C9A" s={[0.15, 0.11, 0.08]} p={[0.13 * i, 0, 0]} />)}<Part g={G.ball} c="#E03A7C" s={0.07} /></group>}
      </group>
    </group>
  );
};

const spikes: [V3, V3][] = [];
for (let j = 0; j < 4; j++) for (let i = 0; i < 9; i++) {
  const a = (i / 9) * Math.PI * 2 + j * 0.35, y = -0.6 + j * 0.42, rr = Math.sqrt(1 - y * y);
  if (Math.cos(a) > 0.55 && j > 0) continue;
  spikes.push([[Math.sin(a) * rr, y, Math.cos(a) * rr], [Math.PI / 2 - Math.asin(y), a, 0]]);
}
export type CactusPose = { step?: number; y?: number; squash?: number; lean?: V3; mouth?: number; look?: [number, number]; arms?: number; awe?: number; fat?: number; happy?: number; egg?: number; sleep?: number };
/** the game's red cactus monsters: round, grumpy, white prickles. arms: 0 down, 1 up. awe: 0 cross, 1 wide-eyed. */
export const Cactus: React.FC<{ pos?: V3; ry?: number; s?: number; pose?: CactusPose; sal?: number }> = ({ pos = [0, 0, 0], ry = 0, s = 1, pose = {}, sal = 0 }) => {
  const { step = 0, y = 0, squash = 1, lean = [0, 0, 0], mouth = 0.5, look = [0, 0], arms = 0.4, awe = 0, fat = 0, happy = 0, egg = 0, sleep = 0 } = pose;
  const w = 1 / Math.sqrt(squash), b = 0.52 + fat * 0.16;
  return (
    <group position={[pos[0], pos[1] + y, pos[2]]} rotation={[0, ry, 0]} scale={s}>
      {[-1, 1].map((i) => <Part key={i} g={G.ball} c="#A3121F" s={[0.17, 0.13, 0.22]} p={[0.22 * i, 0.12, 0.05 + step * i * 0.22]} />)}
      <group position={[0, 0.2, 0]} scale={[w, squash, w]} rotation={lean}>
        <group position={[0, 0.5, 0]}>
          <Part g={G.ball} c="#E22D36" s={[b, 0.56 + fat * 0.06, b]} rough={0.42} />
          {spikes.map(([p, r], i) => (
            <group key={i} position={[p[0] * b, p[1] * 0.56, p[2] * b]} rotation={[0, r[1], 0]}><group rotation={[r[0], 0, 0]}><Part g={G.cone} c="#FFF1DC" s={[0.035, 0.14, 0.035]} o={0.01} shadow={false} p={[0, 0.05, 0]} /></group></group>
          ))}
          {egg > 0 ? <group position={[0, 0.5, 0.06]} scale={egg}><Part g={G.ball} c="#FFFDF5" s={[0.42, 0.09, 0.42]} o={0.015} rough={0.2} /><Part g={G.ball} c="#FFFDF5" s={[0.14, 0.2, 0.07]} p={[0.24, -0.1, 0.36]} o={0} rough={0.2} /><Part g={G.ball} c="#FFC21F" s={[0.17, 0.13, 0.17]} p={[0, 0.1, 0]} o={0.015} rough={0.15} /></group> : <Part g={G.cone} c="#FF7B52" s={[0.1, 0.22, 0.1]} p={[0, 0.62, 0]} r={[0.2, 0, 0.2]} />}
          <group position={[0, 0, b - 0.52]}>
            {[-1, 1].map((i) => <Eye key={i} white p={[0.18 * i, 0.16, 0.42]} s={0.72 + awe * 0.2} look={look} lid={sleep} skin="#B8141F" />)}
            {[-1, 1].map((i) => <Part key={i} g={G.cap} c="#5E0A14" s={[0.065, 0.13, 0.065]} p={[0.19 * i, 0.33 + awe * 0.12, 0.5]} r={[0, 0, i * (Math.PI / 2 + lerp(0.5, -0.25, Math.max(awe, happy)))]} o={0.01} shadow={false} />)}
            {happy > 0.5 ? <Part g={grin} c="#4A0710" s={[0.24, 0.2, 0.8]} p={[0, -0.07, 0.43]} o={0.014} shadow={false} /> : <Part g={G.ball} c="#4A0710" s={[lerp(0.17, 0.09, awe), 0.04 + 0.11 * mouth, 0.06]} p={[0, -0.13, 0.5]} o={0.014} shadow={false} />}
            {happy < 0.5 && awe < 0.5 && mouth > 0.2 && [-1, 1].map((i) => <Part key={i} g={G.cone} c="#fff" s={[0.035, 0.08, 0.03]} p={[0.08 * i, -0.13 + 0.07 * mouth, 0.55]} r={[Math.PI, 0, 0]} o={0} shadow={false} />)}
          </group>
          {[-1, 1].map((i) => {
            const up = i === 1 && sal > 0 ? sal : 0;
            return <group key={i} position={[b * 0.86 * i, 0, 0.05]} rotation={[-up * 1.1, 0, i * lerp(0.5, 2.5, Math.max(arms, up * 0.86))]}><Part g={G.cap} c="#C71F2B" s={[0.17, 0.2, 0.17]} p={[0, -0.16, 0]} /></group>;
          })}
        </group>
      </group>
    </group>
  );
};

export const Ornament: React.FC<{ p?: V3; s?: number; c?: string; r?: V3 }> = ({ p = [0, 0, 0], s = 1, c = "#E8121F", r }) => (
  <group position={p} scale={s} rotation={r}>
    <Part g={G.ball} c={c} s={0.3} rough={0.12} glow={c} gi={0.18} />
    <Part g={G.ball} c="#fff" s={[0.045, 0.07, 0.02]} p={[-0.11, 0.13, 0.245]} r={[0, 0, 0.6]} o={0} glow="#fff" shadow={false} />
    <Part g={G.cyl} c="#FFC832" s={[0.085, 0.1, 0.085]} p={[0, 0.32, 0]} metal={0.4} rough={0.25} /><Part g={G.tor} c="#FFC832" s={0.06} p={[0, 0.41, 0]} o={0.01} />
  </group>
);
export const Apple: React.FC<{ p?: V3; s?: number; r?: V3 }> = ({ p, s = 1, r }) => (
  <group position={p} scale={s} rotation={r}>
    <Part g={G.ball} c="#E8121F" s={[0.31, 0.28, 0.31]} rough={0.2} /><Part g={G.ball} c="#FFF3C9" s={[0.15, 0.15, 0.08]} p={[0.17, 0, 0.21]} r={[0, 0.7, 0]} o={0.01} />
    <Part g={G.cyl} c="#5B3417" s={[0.025, 0.17, 0.025]} p={[0, 0.33, 0]} o={0.01} /><Part g={G.ball} c="#57B93A" s={[0.13, 0.03, 0.07]} p={[0.12, 0.37, 0]} r={[0, 0, 0.4]} o={0.012} />
  </group>
);
export const Crown: React.FC<{ p?: V3; s?: number; r?: V3; hook?: number }> = ({ p, s = 1, r, hook = 0 }) => (
  <group position={p} scale={s} rotation={r}>
    <Part g={G.cyl} c="#FFC21F" s={[0.4, 0.22, 0.4]} metal={0.35} rough={0.25} />
    {[0, 1, 2, 3, 4, 5].map((i) => { const a = (i / 6) * Math.PI * 2; return <group key={i}><Part g={G.cone} c="#FFC21F" s={[0.14, 0.34, 0.14]} p={[Math.sin(a) * 0.31, 0.24, Math.cos(a) * 0.31]} metal={0.35} rough={0.25} /><Part g={G.ball} c="#2FA8FF" s={0.06} p={[Math.sin(a) * 0.31, 0.43, Math.cos(a) * 0.31]} o={0.012} /></group>; })}
    {hook > 0 && <group position={[0, 0.5, 0]} scale={hook}><Part g={G.tor} c="#C9D2DC" s={0.2} p={[0, 0.12, 0]} metal={0.5} rough={0.25} /></group>}
  </group>
);

export type KingPose = { fat?: number; red?: number; step?: number; y?: number; lean?: V3; mouth?: number; look?: [number, number]; armL?: V3; armR?: V3; cross?: number; kick?: number; squash?: number; head?: V3; tongue?: number; hook?: number };
const k01 = (n: number) => Math.min(1, Math.max(0, n));
const GREEN = "#4CC23A", DARK = "#2F8F2C";
/** our own Fruit Lizard King. fat 0 = tall lizard, 1 = a perfect ball. red 0 = green, 1 = ornament red. */
export const King: React.FC<{ pos?: V3; ry?: number; s?: number; pose?: KingPose; rot?: V3; hold?: React.ReactNode }> = ({ pos = [0, 0, 0], ry = 0, s = 1, pose = {}, rot, hold }) => {
  const { fat = 0, red = 0, step = 0, y = 0, lean = [0, 0, 0], mouth = 0.3, look = [0, 0], armL = [0, 0, -0.5], armR = [0, 0, 0.5], cross = 0, kick = 0, squash = 1, head = [0, 0, 0], tongue = 0, hook = 0 } = pose;
  const c = mixC(GREEN, "#E8121F", red), d = mixC(DARK, "#B50D18", red), belly = mixC("#E9F2A0", "#F0303A", red);
  const R: V3 = [lerp(0.78, 1.55, fat), lerp(0.95, 1.55, fat), lerp(0.72, 1.55, fat)], cy = lerp(1.35, 1.75, fat), w = 1 / Math.sqrt(squash);
  const hs = lerp(1, 0.86, fat), hp: V3 = [0, lerp(cy + 1.25, cy + 0.5, fat), lerp(0.3, 1.0, fat)];
  return (
    <group position={[pos[0], pos[1] + y, pos[2]]} rotation={rot ?? [0, ry, 0]} scale={s}>
      {[-1, 1].map((i) => <group key={i} position={[lerp(0.42, 0.5, fat) * i, lerp(0.5, 0.42, fat), 0]} rotation={[-step * i * 0.8 + kick * i * 0.5, 0, 0]}>
        <Part g={G.cap} c={c} s={[0.42, lerp(0.34, 0.2, fat), 0.42]} p={[0, -0.12, 0]} /><Part g={G.ball} c={d} s={[0.28, 0.14, 0.4]} p={[0, -0.36, 0.14]} /></group>)}
      <group scale={[w, squash, w]} rotation={lean}>
        {[0, 1, 2, 3, 4].map((i) => <Part key={i} g={G.ball} c={c} s={lerp(0.5 - i * 0.095, 0.3 - i * 0.05, fat)} p={[0, lerp(0.85 - i * 0.1, 1.0, fat), -R[2] * lerp(0.8, 0.95, fat) - i * lerp(0.36, 0.14, fat)]} />)}
        <Part g={G.ball} c={c} s={R} p={[0, cy, 0]} rough={lerp(0.45, 0.1, red)} glow={c} gi={0.16 * red} o={0.04} />
        {fat < 0.98 && <Part g={G.ball} c={belly} s={[R[0] * 0.74, R[1] * 0.78, R[2] * 0.5]} p={[0, cy - 0.08, R[2] * 0.56]} o={0} rough={0.5} />}
        {[0.75, 0.3, -0.2, -0.65].map((v, i) => <Part key={`b${i}`} g={G.cone} c={mixC("#FFB13B", "#E8121F", k01(fat * 1.1))} s={[0.14, 0.5, 0.24].map((q) => q * (1 - fat)) as V3} p={[0, cy + v * R[1], -R[2] * Math.sqrt(1 - v * v) - 0.12]} r={[-Math.PI / 2 + v * 0.9, 0, 0]} />)}
        {red > 0.3 && <Part g={G.ball} c="#fff" s={[0.2 * red, 0.34 * red, 0.06]} p={[-0.86, cy + 0.82, 0.95]} r={[-0.5, -0.7, 0.6]} o={0} glow="#fff" gi={0.9} shadow={false} />}
        {([[-1, armL], [1, armR]] as [number, V3][]).map(([i, r]) => <group key={i} position={[R[0] * lerp(0.86, 0.96, fat) * i, cy + lerp(0.42, 0.1, fat), 0.12]} rotation={r} scale={lerp(1, 0.72, fat)}>
          <Part g={G.cap} c={c} s={[0.3, 0.46, 0.3]} p={[0, -0.36, 0]} /><Part g={G.ball} c={d} s={0.2} p={[0, -0.78, 0]} />{i === -1 && hold && <group position={[0, -0.98, 0.1]}>{hold}</group>}</group>)}
        <group position={hp} scale={hs} rotation={head}>
          <Part g={G.ball} c={c} s={[0.66, 0.56, 0.6]} o={fat > 0.9 ? 0 : 0.04} rough={lerp(0.45, 0.12, red)} />
          <Part g={G.ball} c={c} s={[lerp(0.4, 0.54, fat), lerp(0.25, 0.3, fat), lerp(0.78, 0.52, fat)]} p={[0, -0.04, lerp(0.66, 0.48, fat)]} />
          <group position={[0, -0.2, 0.3]} rotation={[mouth * 0.75, 0, 0]}><Part g={G.ball} c={d} s={[lerp(0.37, 0.5, fat), 0.14, lerp(0.8, 0.56, fat)]} p={[0, -0.07, lerp(0.4, 0.22, fat)]} /></group>
          {mouth > 0.08 && <Part g={G.ball} c="#5A0F1C" s={[lerp(0.31, 0.42, fat), 0.1 + mouth * 0.15, lerp(0.62, 0.42, fat)]} p={[0, -0.2 - mouth * 0.06, lerp(0.62, 0.45, fat)]} o={0} shadow={false} />}
          {tongue > 0 && <Part g={G.cap} c="#FF6F86" s={[0.15, 0.3 * tongue, 0.06]} p={[0.12, -0.34, 0.95]} r={[0.4, 0, 0]} o={0.015} />}
          {[-1, 1].map((i) => <Part key={i} g={G.ball} c={d} s={0.04} p={[0.12 * i, lerp(0.1, 0.12, fat), lerp(1.28, 0.94, fat)]} o={0} shadow={false} />)}
          {[-1, 1].map((i) => <group key={i}><Part g={G.ball} c={c} s={lerp(0.22, 0.27, fat)} p={[0.33 * i, 0.38, 0.18]} /><Eye white p={[0.33 * i, 0.42, 0.34]} s={lerp(0.92, 1.15, fat)} look={look} />
            <Part g={G.cap} c={mixC("#1F5E22", "#6E0710", red)} s={[0.1, 0.25, 0.1]} p={[0.34 * i, lerp(0.64, 0.74, fat) - cross * 0.1, 0.42]} r={[0, 0, i * (Math.PI / 2 + lerp(-0.1, 0.5, cross))]} o={0.015} shadow={false} /></group>)}
          {fat < 0.9 && [0, 1].map((i) => <Part key={`h${i}`} g={G.cone} c={mixC("#FFB13B", "#FFD23B", red)} s={[0.1, 0.36, 0.16]} p={[0, 0.2 - i * 0.34, -0.56 - i * 0.04]} r={[-1.5 - i * 0.2, 0, 0]} />)}
          <Crown p={[0, 0.72, -0.12]} s={lerp(1, 0.9, fat)} hook={hook} />
        </group>
      </group>
    </group>
  );
};
