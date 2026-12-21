import React from "react";
import * as THREE from "three";
import { Eye, grin, smooth } from "./cast";
import { G, Part, V3, mixC } from "./core";
import { Label } from "./world";

/** The changed people of Neuphoria: furry, odd, friendly. Feet on y = 0, face to +z, about 2.1 tall. */
const body = smooth([[0, 0.2], [0.5, 0.24], [0.72, 0.6], [0.7, 1.05], [0.56, 1.6], [0.4, 1.95], [0, 2.1]]);
const PROF: [number, number][] = [[0.5, 0.24], [0.72, 0.6], [0.7, 1.05], [0.56, 1.6], [0.4, 1.95]];
const rAt = (y: number) => { for (let i = 0; i < PROF.length - 1; i++) if (y <= PROF[i + 1][1]) { const [r0, y0] = PROF[i], [r1, y1] = PROF[i + 1]; return r0 + ((r1 - r0) * (y - y0)) / (y1 - y0); } return 0.3; };
const FUR = Array.from({ length: 84 }, (_, i) => { const y = 0.36 + (i / 84) * 1.6, a = i * 2.39996, r = rAt(y); return { p: [Math.sin(a) * r, y, Math.cos(a) * r] as V3, a, front: Math.cos(a) > (y > 0.9 ? 0.5 : 0.35) }; }).filter((q) => !q.front);

export type BeastPose = { arms?: V3[]; step?: number; squash?: number; lean?: V3; y?: number; mouth?: number; look?: [number, number]; brow?: number; sad?: number };
export const Beast: React.FC<{
  pos?: V3; ry?: number; s?: number; c?: string; belly?: string; pose?: BeastPose; antlers?: boolean; teeth?: boolean; glasses?: boolean; coat?: boolean; shawl?: boolean; hat?: boolean; horns?: boolean;
  hold?: React.ReactNode; holdL?: React.ReactNode; hatS?: number;
}> = ({ pos = [0, 0, 0], ry = 0, s = 1, c = "#9A6B45", belly, pose = {}, antlers, teeth, glasses, coat, shawl, hat, horns, hold, holdL, hatS = 0.32 }) => {
  const { arms = [[0, 0, -0.4], [0, 0, 0.4]], step = 0, squash = 1, lean = [0, 0, 0], y = 0, mouth = 0.3, look = [0, 0], brow = 0, sad = 0 } = pose;
  const w = 1 / Math.sqrt(squash), d = mixC(c, "#2A1420", 0.28), B = belly ?? mixC(c, "#FFF2D8", 0.6);
  return (
    <group position={[pos[0], pos[1] + y, pos[2]]} rotation={[0, ry, 0]} scale={s}>
      {[-1, 1].map((i) => <Part key={i} g={G.ball} c={d} s={[0.27, 0.17, 0.38]} p={[0.31 * i, 0.15 + Math.max(0, step * i) * 0.18, 0.1 + step * i * 0.34]} />)}
      <group scale={[w, squash, w]} rotation={lean}>
        <Part g={body} c={c} rough={0.75} />
        {FUR.map((q, i) => <group key={i} position={q.p} rotation={[0, q.a, 0]}><Part g={G.cone} c={i % 3 ? c : d} s={[0.11, 0.3, 0.08]} r={[2.3, 0, 0]} o={0} rough={0.9} /></group>)}
        <Part g={G.ball} c={coat ? "#F6FAFF" : B} s={[0.46, 0.5, 0.2]} p={[0, 0.75, 0.54]} o={0} rough={0.8} />
        {coat && <><Part g={G.cyl} c="#DDE6EE" s={[0.16, 0.05, 0.16]} p={[0, 2.06, 0.36]} r={[1.2, 0, 0]} metal={0.4} rough={0.2} />{[0.55, 0.8].map((y) => <Part key={y} g={G.ball} c="#3E9BB0" s={[0.05, 0.05, 0.03]} p={[0, y, 0.75]} o={0} />)}</>}
        {shawl && <Part g={G.tor} c="#E0527E" s={[0.62, 0.62, 1.5]} p={[0, 1.22, 0.02]} r={[Math.PI / 2, 0, 0]} />}
        {[-1, 1].map((i) => <Eye key={i} white p={[0.2 * i, 1.66, 0.4]} s={0.92} look={look} />)}
        {[-1, 1].map((i) => <Part key={i} g={G.cap} c={d} s={[0.08, 0.17, 0.08]} p={[0.21 * i, 1.9 - brow * 0.08, 0.5]} r={[0, 0, i * (Math.PI / 2 + brow * 0.5 - sad * 0.45)]} o={0.01} shadow={false} />)}
        {teeth ? <group position={[0, 1.26, 0.46]} scale={[0.86, 0.8, 1]}><Part g={G.box} c="#3A0A18" s={[0.86, 0.42, 0.24]} />{[0, 1].map((r) => Array.from({ length: 8 }, (_, i) => <Part key={`${r}${i}`} g={G.cone} c="#fff" s={[0.06, 0.2, 0.06]} p={[-0.37 + i * 0.106, r ? 0.11 : -0.11, 0.12]} r={[r ? Math.PI : 0, 0, 0]} o={0.01} shadow={false} />))}</group>
          : <>{mouth > 0.55 ? <Part g={grin} c="#8A2135" s={[0.28, 0.3 * mouth, 1.1]} p={[0, 1.42, 0.49]} o={0.016} oc="#4A1620" shadow={false} /> : <Part g={G.ball} c="#5A1226" s={[0.2, 0.03 + 0.13 * mouth, 0.08]} p={[0, 1.32, 0.56]} o={0.015} shadow={false} />}{[-1, 1].map((i) => <Part key={i} g={G.cone} c="#fff" s={[0.045, 0.12, 0.04]} p={[0.11 * i, 1.35, 0.62]} o={0.01} shadow={false} />)}</>}
        {glasses && <>{[-1, 1].map((i) => <Part key={i} g={G.tor} c="#FFC83A" s={[0.2, 0.2, 0.16]} p={[0.21 * i, 1.65, 0.6]} o={0.008} shadow={false} />)}<Part g={G.ball} c="#E9E6F2" s={[0.42, 0.28, 0.4]} p={[0, 2.02, -0.06]} /><Part g={G.ball} c="#E9E6F2" s={0.22} p={[0, 2.34, -0.1]} /></>}
        {antlers && [-1, 1].map((i) => <group key={i} position={[0.22 * i, 2.0, 0]} rotation={[0, 0, -i * 0.45]}><Part g={G.cap} c="#F0D9B0" s={[0.1, 0.42, 0.1]} p={[0, 0.3, 0]} />{[0.32, 0.55].map((h, j) => <Part key={j} g={G.cap} c="#F0D9B0" s={[0.08, 0.2, 0.08]} p={[i * 0.15, h + 0.1, 0]} r={[0, 0, -i * 0.9]} />)}<Part g={G.cap} c="#F0D9B0" s={[0.08, 0.18, 0.08]} p={[-i * 0.13, 0.52, 0]} r={[0, 0, i * 0.8]} /></group>)}
        {horns && [-1, 1].map((i) => <Part key={i} g={G.cone} c="#FFE2A8" s={[0.12, 0.42, 0.12]} p={[0.34 * i, 1.98, 0]} r={[0, 0, -i * 0.6]} />)}
        {arms.map((r, n) => { const i = n % 2 ? 1 : -1, row = Math.floor(n / 2), ay = 1.22 - row * 0.3; return (
          <group key={n} position={[rAt(ay) * 0.9 * i, ay, 0.08]} rotation={r}>
            <Part g={G.cap} c={c} s={[0.24, 0.36, 0.24]} p={[0, -0.3, 0]} rough={0.8} /><Part g={G.ball} c={d} s={0.15} p={[0, -0.64, 0]} />
            {n === 1 && hold && <group position={[0, -0.78, 0]}>{hold}</group>}{n === 0 && holdL && <group position={[0, -0.78, 0]}>{holdL}</group>}
          </group>); })}
        {hat && <group position={[0.1, 2.06, 0.05]} rotation={[0, 0, -0.16]} scale={hatS}><RedHat /></group>}
      </group>
    </group>
  );
};

export const RedHat: React.FC = () => (<group><Part g={G.cyl} c="#fff" s={[0.36, 0.13, 0.36]} o={0.045} /><Part g={G.cone} c="#E5232E" s={[0.32, 0.54, 0.32]} p={[0, 0.3, 0]} o={0.045} /><Part g={G.ball} c="#fff" s={0.11} p={[0, 0.6, 0]} o={0.045} /></group>);
const starG = (() => { const s = new THREE.Shape(); for (let i = 0; i < 10; i++) { const a = (i / 10) * Math.PI * 2, r = i % 2 ? 0.46 : 1; (i ? s.lineTo : s.moveTo).call(s, Math.sin(a) * r, Math.cos(a) * r); } const g = new THREE.ExtrudeGeometry(s, { depth: 0.24, bevelEnabled: true, bevelSize: 0.08, bevelThickness: 0.08, bevelSegments: 2 }); g.translate(0, 0, -0.12); return g; })();
export const Star: React.FC<{ p?: V3; s?: number; r?: V3; on?: number }> = ({ p, s = 0.3, r, on = 0.2 }) => <Part g={starG} c="#FFD02E" s={s} p={p} r={r} glow="#FFC21F" gi={on} rough={0.3} />;
export const Lunch: React.FC<{ s?: number; p?: V3; r?: V3 }> = ({ s = 1, p, r }) => (
  <group scale={s} position={p} rotation={r}><Part g={G.box} c="#2F8CFF" s={[0.52, 0.34, 0.26]} p={[0, -0.24, 0]} /><Part g={G.box} c="#fff" s={[0.54, 0.05, 0.28]} p={[0, -0.18, 0]} o={0.01} /><Part g={G.tor} c="#DDE6EE" s={[0.13, 0.12, 0.12]} p={[0, -0.04, 0]} o={0.012} /><Part g={G.ball} c="#E5232E" s={[0.08, 0.08, 0.02]} p={[0.1, -0.29, 0.13]} o={0} /></group>
);
export const Soup: React.FC<{ f: number }> = ({ f }) => (
  <group><Part g={G.cyl} c="#E85B3A" s={[0.3, 0.22, 0.3]} /><Part g={G.cyl} c="#FFC04A" s={[0.25, 0.02, 0.25]} p={[0, 0.115, 0]} o={0} /></group>
);
export const Bow: React.FC = () => (<group rotation={[0, Math.PI / 2, 0]}><mesh castShadow><torusGeometry args={[0.6, 0.045, 8, 24, Math.PI]} /><meshStandardMaterial color="#8E4E22" /></mesh><Part g={G.cyl} c="#fff" s={[0.012, 1.2, 0.012]} r={[0, 0, Math.PI / 2]} o={0} /></group>);
export const Arrow: React.FC<{ p: V3; r?: V3; s?: number }> = ({ p, r, s = 1 }) => (<group position={p} rotation={r} scale={s}><Part g={G.cyl} c="#E0B070" s={[0.03, 1.2, 0.03]} p={[0, 0.6, 0]} o={0.012} />{[0, 1].map((i) => <Part key={i} g={G.box} c="#E5232E" s={[0.22, 0.26, 0.02]} p={[0, 1.15, 0]} r={[0, i * 1.57, 0]} o={0.012} />)}</group>);

/** the gate: two doors in a log wall, a lamp, a hatch for the gatekeeper, the name board */
export const Gate: React.FC<{ open?: number; lamp?: string; name?: boolean; drop?: number; hatch?: number; keeper?: React.ReactNode; wide?: number }> = ({ open = 0, lamp = "#FF2A2A", name, drop = 0, hatch = 0, keeper, wide = 9 }) => (
  <group>
    {Math.abs(open) < 0.02 && <Part g={G.box} c="#3B434E" s={[0.14, 5.0, 0.04]} p={[0, 2.5 + drop, -0.12]} o={0} shadow={false} />}
    {Array.from({ length: wide * 2 }, (_, i) => { const x = (i - wide + 0.5) * 0.56; return Math.abs(x) < 1.75 ? null : <Part key={i} g={G.cyl} c={i % 2 ? "#8C5A38" : "#7D4E30"} s={[0.29, 5.2 + Math.sin(i * 5) * 0.2, 0.29]} p={[x, 2.6, 0]} rough={0.85} />; })}
    {[-1, 1].map((i) => <Part key={i} g={G.box} c="#5E6B7C" s={[0.5, 4.5, 0.7]} p={[1.72 * i, 2.25, 0.1]} />)}
    <Part g={G.box} c="#5E6B7C" s={[4.3, 1.15, 0.8]} p={[0, 4.75, 0.1]} />
    {name ? <><Part g={G.box} c="#A8622F" s={[3.6, 0.8, 0.12]} p={[0, 4.75, 0.55]} /><Label text="NEUPHORIA" s={[3.4, 0.66]} p={[0, 4.75, 0.625]} /></> : <Part g={G.box} c="#4B5666" s={[3.6, 0.8, 0.12]} p={[0, 4.75, 0.55]} />}
    <Part g={G.ball} c={lamp} s={0.24} p={[1.75, 5.65, 0.25]} glow={lamp} gi={1.1} />
    <group position={[0, drop, 0]}>{[-1, 1].map((i) => <group key={i} position={[1.46 * i, 0, 0]} rotation={[0, i * open * 1.5, 0]}><group position={[-0.73 * i, 0, 0]}>
      <Part g={G.box} c="#8A97A8" s={[1.44, 4.15, 0.3]} p={[0, 2.08, 0]} metal={0.2} />{[0.6, 3.6].map((y) => <Part key={y} g={G.box} c="#FFC93C" s={[1.46, 0.26, 0.36]} p={[0, y, 0]} />)}{[1.3, 2.9].map((y) => [-0.45, 0.45].map((x) => <Part key={`${x}${y}`} g={G.ball} c="#D7DEE8" s={0.08} p={[x, y, 0.18]} o={0.015} />))}
    </group></group>)}</group>
    {hatch > 0 && <group position={[-1.1, 3.15, 0.2]}><Part g={G.box} c="#33201A" s={[1.15, 1.15, 0.1]} /><Part g={G.box} c="#B87442" s={[1.3, 0.14, 0.3]} p={[0, -0.6, 0.12]} /><group scale={hatch}>{keeper}</group></group>}
  </group>
);
const heartG = (() => { const s = new THREE.Shape(); s.moveTo(0, -0.9); s.bezierCurveTo(-1.5, 0.1, -0.9, 1.1, 0, 0.45); s.bezierCurveTo(0.9, 1.1, 1.5, 0.1, 0, -0.9); return new THREE.ExtrudeGeometry(s, { depth: 0.3, bevelEnabled: true, bevelSize: 0.1, bevelThickness: 0.1, bevelSegments: 3 }); })();
export const Heart: React.FC<{ p?: V3; s?: number; r?: V3 }> = ({ p, s = 0.3, r }) => s <= 0.001 ? null : <Part g={heartG} c="#FF3D6E" s={s} p={p} r={r} glow="#FF3D6E" gi={0.35} rough={0.3} />;
