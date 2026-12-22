const config = __CONFIG__
import React from "react";
import { AbsoluteFill, Easing, useCurrentFrame } from "remotion";
import { Bob, BobPose } from "./cast";
import { Cam, G, Part, V3, bump, k, lerp, mixV, pop } from "./core";
import { Label, Logs, Pine, Tower, Tree } from "./world";
import { YS, Zs, view, walk } from "./yt";
import { Board, Dust, PI } from "./reel";
import { Axe, Chalk, Count, Hire, House, Log, Meadow, PriceSign, Reach, TallPine } from "./village";

/** "The tiny hire", 20 s at 30 fps. A saver spends everything on a house the size of a shoebox, and somebody moves out to work for him.
 *  Every position the camera check needs comes from camAt and spots, so the declared bounds are the drawn ones. */
export const TH_LEN = 600;
const Z = -1.6, B = 1.45, T = 0.4;
const SIGN: V3 = [-0.9, 0, Z - 1.1], HOME: V3 = [-1.15, 0, Z], HEAP: V3 = [0.75, 0, Z], PLOT: V3 = [2.6, 0, Z], NAME: V3 = [4.7, 1.45, Z - 0.9], TREE1: V3 = [7.5, 0, Z - 0.5], TREE2: V3 = [2.02, 0, Z - 1.5];
const S2 = 60, S3 = 135, PUSH = 160, S4 = 210, CRICKET = 238, KNOCK = 268, S5 = 300, GRAB = 326, RUN = 336, CHOP1 = 364, FALL = 372, S6 = 390, S7 = 495, FLIP = 510, WAKE = 552;
const inOut = Easing.inOut(Easing.cubic), out = Easing.out(Easing.cubic), inn = Easing.in(Easing.quad), lin = Easing.linear;
const blend = (a: Cam, b: Cam, t: number): Cam => ({ pos: mixV(a.pos, b.pos, t), at: mixV(a.at, b.at, t), fov: 40 });

const WIDE = view([-0.7, 2.25, Z], 4.85), LOOK = view([1.9, 1.35, Z], 3.5, [0.05, 0.3, 1]), BOTH = view([0.97, 2.25, Z], 5.4), DOOR = view([1.84, 1.2, Z], 3.0, [0.12, 0.22, 1]),
  WOODS = view([5.55, 1.45, Z], 3.7, [-0.05, 0.22, 1]), YARD = view([0.93, 2.15, Z], 5.4, [0.05, 0.36, 1]), NAP = view([0.8, 2.0, Z], 4.85, [0.05, 0.34, 1]);
export const camAt = (f: number): Cam =>
  f < S3 ? blend(WIDE, LOOK, k(f, S2 + 5, S2 + 38, 0, 1, inOut)) : f < S4 ? BOTH : f < RUN - 2 ? blend(DOOR, view([1.9, 1.15, Z], 2.85, [0.12, 0.2, 1]), k(f, S4, S5, 0, 1, lin))
  : f < CHOP1 ? blend(view([1.9, 1.15, Z], 2.85, [0.12, 0.2, 1]), WOODS, k(f, RUN - 2, CHOP1 - 2, 0, 1, inOut)) : f < S6 ? blend(WOODS, view([7.15, 1.6, Z], 4.6, [-0.05, 0.22, 1]), k(f, CHOP1 - 2, FALL + 4, 0, 1, inOut)) : f < WAKE + 8 ? YARD : blend(YARD, NAP, k(f, WAKE + 8, WAKE + 30, 0, 1, inOut));

const bobX = (f: number) => f < S2 ? HOME[0] : f < S3 ? lerp(HOME[0], 1.3, k(f, S2 + 4, S2 + 34, 0, 1, inOut)) : f < S4 ? lerp(HOME[0] + 0.3, 1.15, k(f, PUSH, PUSH + 24, 0, 1, inOut)) : f < S5 ? 1.2 : f < S6 ? 1.2 : lerp(HOME[0], -0.35, k(f, 434, 450, 0, 1, inOut));
const heapX = (f: number) => f < S3 || f >= S6 ? HEAP[0] : lerp(HEAP[0], PLOT[0], k(f, PUSH, PUSH + 24, 0, 1, inOut));
const hireAt = (f: number): V3 => f < S5 + 6 ? [PLOT[0], 0, Z + 0.3] : f < RUN ? mixV([PLOT[0], 0, Z + 0.3], [2.12, 0, Z + 0.75], k(f, S5 + 6, GRAB - 8, 0, 1, inOut))
  : f < S6 ? mixV([2.12, 0, Z + 0.75], [TREE1[0] - 0.98, 0, TREE1[2] + 0.36], k(f, RUN, CHOP1, 0, 1, lin)) : [TREE2[0] - 0.74, 0, TREE2[2] + 0.3];
/** boxes [centre, width, height] of what the viewer must see, frame by frame */
export const spots = (f: number): { id: string; kind: "action" | "face" | "product"; c: V3; w: number; h: number }[] => {
  const nap = f >= S7, r = [] as { id: string; kind: "action" | "face" | "product"; c: V3; w: number; h: number }[];
  if (f < RUN - 2 || f >= S6) r.push({ id: "bob", kind: "face", c: nap ? [SIGN[0], 1.5, Z - 0.75] : [bobX(f), 1.95, Z + 0.3], w: 1.15, h: 1.0 });
  if (f >= S2 + 28 && f < S5 + 6) r.push({ id: "plot", kind: "action", c: [PLOT[0], 0.55, Z], w: 0.9, h: 1.1 });
  if (f < S2 || (f >= S3 && f < S4) || f >= S6) r.push({ id: "heap", kind: "action", c: [heapX(f), 0.9, Z], w: 1.1, h: 1.7 });
  if (f >= S5 + 14 && f < S6) { const p = hireAt(f); r.push({ id: "hire", kind: "action", c: [p[0], 0.45, p[2]], w: 0.6, h: 0.9 }); }
  if (f >= RUN + 13 && f < CHOP1 + 2) r.push({ id: "name", kind: "product", c: NAME, w: 2.0, h: 0.55 });
  return r;
};

/** big plan on two posts: what he is really saving for */
const TowerSign: React.FC<{ y: number }> = ({ y }) => <group position={[SIGN[0], y, SIGN[2]]}>{[-1, 1].map((i) => <Part key={i} g={G.cyl} c="#7D4E30" s={[0.1, 3.4, 0.1]} p={[i * 1.15, 1.7, -0.08]} />)}
  <Part g={G.box} c="#B87442" s={[2.75, 1.95, 0.14]} p={[0, 3.55, 0]} /><Part g={G.box} c="#FFF1D2" s={[2.5, 1.7, 0.05]} p={[0, 3.55, 0.07]} o={0.012} rough={0.9} />
  <group position={[-0.62, 2.83, 0.14]} scale={[0.34, 0.34, 0.12]}><Tower p={[0, 0, 0]} /></group><Label text={config.big} s={[1.25, 0.72]} p={[0.55, 3.72, 0.12]} color="#FFD83F" /><group position={[0.55, 3.1, 0.14]} rotation={[0, 0, 0]}><Part g={G.cyl} c="#8C5A38" s={[0.12, 0.62, 0.12]} r={[0, 0, PI / 2]} rough={0.8} o={0.014} /><Part g={G.cyl} c="#F0BE8A" s={[0.095, 0.64, 0.095]} r={[0, 0, PI / 2]} o={0} /></group></group>;
const Cricket: React.FC<{ f: number }> = ({ f }) => { if (f < CRICKET || f > KNOCK + 6) return null; const t = (f - CRICKET) / 34, n = Math.min(3, Math.floor(t * 3)), u = Math.min(1, t * 3 - n);
  return <group position={[lerp(3.35, 1.95, Math.min(1, (n + (n < 3 ? u : 0)) / 3)), 0.1 + (n < 3 ? 0.34 * Math.sin(PI * u) : 0), Z + 0.95]} rotation={[0, -PI / 2, 0]} scale={0.6}><Part g={G.cap} c="#6FCF3B" s={[0.22, 0.34, 0.22]} r={[PI / 2, 0, 0]} /><Part g={G.ball} c="#6FCF3B" s={0.15} p={[0, 0.06, 0.33]} />{[-1, 1].map((i) => <group key={i}><Part g={G.ball} c="#1B1014" s={0.05} p={[0.09 * i, 0.12, 0.43]} o={0} /><Part g={G.cyl} c="#3E8F22" s={[0.025, 0.42, 0.025]} p={[0.16 * i, 0.12, -0.12]} r={[0.7, 0, 0.3 * i]} o={0.01} /><Part g={G.cyl} c="#3E8F22" s={[0.012, 0.4, 0.012]} p={[0.07 * i, 0.32, 0.42]} r={[0.5, 0, -0.3 * i]} o={0} /></group>)}</group>; };
/** closed eyes over Bob's own, in his local space */
const Lids: React.FC<{ open: number }> = ({ open }) => <>{[-1, 1].map((i) => i === 1 && open > 0.5 ? null : <group key={i} position={[0.21 * i, 1.42, 0.325]}><Part g={G.ball} c="#FFE24E" s={[0.09, 0.1, 0.06]} o={0} shadow={false} /><Part g={G.box} c="#24160F" s={[0.13, 0.025, 0.03]} p={[0, -0.02, 0.055]} o={0} shadow={false} /></group>)}</>;
/** the worker's logs land on the grass and stay there. The first four hop onto the pile only when Bob walks over: [take off, x, z, picked up] */
const DROP: [number, number, number, number][] = [[392, 1.0, 0.55, 448], [403, 0.55, 0.85, 455], [414, 1.35, 0.95, 462], [425, 0.9, 1.25, 469], [498, 1.05, 0.6, 9e9], [512, 0.45, 0.95, 9e9], [532, 1.4, 1.0, 9e9], [548, 0.85, 1.35, 9e9], [562, 1.7, 0.75, 9e9]], AIR = 13, HOPS = 9;
const World: React.FC<{ f: number }> = ({ f }) => {
  const got = DROP.filter((d) => f >= d[3] + HOPS).length;
  const heapN = f < 8 ? 9 : f < PUSH + 25 ? 10 : f < S4 ? Math.round(10 * (1 - k(f, PUSH + 25, S4 - 3, 0, 1, lin))) : f < S6 ? 0 : got, pushing = f >= PUSH && f < PUSH + 26, nap = f >= S7;
  const chopAt = (o: number): number => Math.abs(Math.sin((f - o) * 0.29));
  const hop = Math.abs(Math.sin(f * 0.21)), sad = k(f, S5 - 24, S5 - 12);
  const own = f < S3 ? <Axe p={[0.06, 0.1, 0.12]} r={[0.5, 0, 0.15]} /> : undefined;
  const pose: BobPose = f < S2 ? { step: Math.sin(f * 0.21) * 0.6, y: 0.1 * hop, mouth: 0.12, look: [0.3, 0], squash: 1 - 0.1 * bump(f, 7, 8), armR: [0, 0, 0.55], armL: [0, 0, -0.45] }
    : f < S2 + 36 ? { ...walk(f, 0.55), mouth: 0.12, look: [0.6, 0] } : f < S3 ? { lean: [0.22 * k(f, S2 + 36, S2 + 48), 0, 0], look: [0.8, -1.2], mouth: 0.1 + 0.5 * bump(f, S2 + 44, 20), armL: [0, 0, -0.5 - 1.2 * k(f, S2 + 46, S2 + 56)] }
    : f < PUSH ? { look: [1, 0.2], lean: [-0.2 * k(f, S3 + 12, S3 + 18) * (1 - k(f, PUSH - 6, PUSH - 1)), 0, 0], mouth: 0.1, squash: 1 - 0.07 * bump(f, PUSH - 8, 9), armL: [0, 0, -0.45] } : f < S4 ? (pushing ? { ...walk(f, 0.9), lean: [0.34, 0, 0], armL: [-1.5, 0, -0.1], armR: [-1.5, 0, 0.1], mouth: 0.08 } : { mouth: 0.6, look: [0.6, -0.8] })
    : f < KNOCK - 9 ? { look: [0.8, f > CRICKET && f < CRICKET + 34 ? -1.4 : -0.9], mouth: 0.09, y: 0.25 * bump(f, S4 + 2, 12), squash: 1 - 0.05 * k(f, S4 + 14, S4 + 24) }
    : f < S5 ? { lean: [0.2 * k(f, KNOCK - 9, KNOCK - 4) * (1 - k(f, S5 - 16, S5 - 6)), 0, 0], armL: f < S5 - 14 ? [0.5, 0, 0.3] : [-0.2, 0, -0.3], look: [0.5, -1.2 * sad - 0.5], mouth: lerp(0.14, 0.02, sad), squash: 1 - 0.16 * sad }
    : f < S6 ? { y: 0.28 * bump(f, S5 + 1, 10), look: [1.4, -1.3], mouth: lerp(0.16, 0.9, k(f, S5 + 14, S5 + 22)), armR: [0, 0, 0.5 + 0.7 * k(f, S5 + 14, S5 + 20)], lean: [0.14, 0, 0] }
    : f < 434 ? { look: [0.8, -1.0], mouth: 0.12, armR: [f < S6 + 26 ? -1.3 : -0.1, 0, 0.5], armL: [0, 0, -0.5] }
    : f < 480 ? { ...(f < 450 ? walk(f, 0.5) : {}), look: [0.8, -0.9], mouth: 0.7, armL: [0, 0, -0.5], armR: [-0.9 * k(f, 446, 452) * (1 - k(f, 474, 480)), 0, 0.4] }
    : { look: [-0.7, 1.4], mouth: 0.6, lean: [-0.16 * k(f, 480, 488), 0, 0] };
  const h = hireAt(f), onRun = f >= RUN && f < CHOP1, work = f >= CHOP1 || f >= S6, fall = k(f, FALL, FALL + 12, 0, 1, inn), big = <Axe s={1.45} p={[0, -0.55, 0.05]} r={[0, f >= CHOP1 ? -PI / 2 : onRun ? PI / 2 : 0, PI]} />;
  const hit = f < S6 ? k(f, CHOP1 + 1, CHOP1 + 6, 0, 1, inn) * (1 - 0.8 * k(f, FALL + 2, FALL + 9)) : chopAt(CHOP1);
  const hire: BobPose = f < GRAB - 8 ? { ...walk(f, 0.9), mouth: 0.5, armR: [0, 0, 2.3] } : f < RUN ? { y: 0.12 * bump(f, GRAB - 6, 10), mouth: 0.6, look: [-0.5, 1.2], armR: [0, 0, 2.3 + 0.5 * bump(f, GRAB - 6, 12)] } : onRun ? { ...walk(f, 1.3), mouth: 0.6, armR: [-2.15, 0, 0.1], armL: [0, 0, -0.9] }
    : { mouth: 0.4, armR: [-2.7 + 0.98 * hit, 0, 0.12], armL: [-2.5 + 0.95 * hit, 0, -0.12], lean: [0.1 + 0.16 * hit, 0, 0] };
  return <>
    <group position={[-6.2, 0, -8.5]}><Tree f={f} bare grow={0.82} /></group>
    {([[-5.4, -4.6, 1.3], [-3.6, -8.8, 1.5], [1.2, -8.6, 1.6], [5.0, -7.4, 1.5], [8.4, -4.8, 1.5], [8.1, -2.2, 1.2]] as V3[]).map(([x, z, s], i) => <Pine key={i} p={[x, 0, z]} s={s} />)}
    <group position={TREE1} rotation={[0.3 * fall, 0, -1.5 * fall]}><TallPine s={1.2} /></group>
    <group position={TREE2} rotation={[0, 0, f >= S6 ? 0.035 * bump((f - CHOP1) % 11, 0, 6) : 0]}><TallPine /></group>
    <TowerSign y={0} />
    {f >= S3 && <Axe s={1.45} p={[SIGN[0] - 1.42, 0.72, Z - 0.75]} r={[0.1, 0.3, -0.28]} />}
    {f < 8 && <Log p={[HEAP[0], lerp(3.6, 1.65, k(f, 0, 8, 0, 1, inn)), Z]} r={[0, 0.2, PI / 2 + 0.5 * (1 - f / 8)]} />}
    <Board p={NAME} w={2.15} post />
    <mesh rotation={[-PI / 2, 0, 0]} position={[1.5, 0.008, 3]} receiveShadow><circleGeometry args={[9, 48]} /><meshStandardMaterial color="#6FBF36" roughness={0.9} /></mesh>
    <Meadow />
    <Chalk p={PLOT} glow={f < S3 || f > S4 + 6 ? 0 : k(f, PUSH + 20, PUSH + 28)} /><PriceSign p={PLOT} now={config.small} next={config.next} turn={k(f, FLIP, FLIP + 16, 0, 1, inOut)} hop={0.2 * bump(f, FLIP, 16)} />
    {heapN > 0 && <group position={[heapX(f), 0, Z]} rotation={[0, 0, pushing ? -0.09 * bump(f, PUSH, 26) : 0]}><Logs p={[0, 0, 0]} n={heapN} s={0.5} ry={0.15} /></group>}
    {f < PUSH + 24 && <Count p={[heapX(f), 2.15, Z + 0.1]} n={config.small} s={f < S2 ? pop(f, 8, 9) : 1} />}
    {got > 0 && <Count p={[HEAP[0], 0.55 + got * 0.17, Z + 0.35]} n={String(got * 5)} s={0.85 + 0.35 * bump(f, DROP[got - 1][3] + HOPS, 7)} />}
    {f >= S6 && DROP.map(([a, x, z, take], i) => { if (f < a || f >= take + HOPS) return null; const rest: V3 = [x, 0.1, Z + z];
      if (f < a + AIR) { const t = (f - a) / AIR, q = mixV([TREE2[0] - 0.4, 0.7, TREE2[2] + 0.7], rest, t); return <Log key={i} p={[q[0], q[1] + 0.6 * Math.sin(PI * t), q[2]]} r={[0, 0.4 * i, PI / 2 + (1 - t) * 6]} />; }
      if (f < take) return <Log key={i} p={rest} r={[0, 0.5 * i - 0.6, PI / 2]} />; const t = (f - take) / HOPS, q = mixV(rest, [HEAP[0], 0.1 + i * 0.17, Z], t); return <Log key={i} p={[q[0], q[1] + 0.9 * Math.sin(PI * t), q[2]]} r={[0, (0.5 * i - 0.6) * (1 - t) + 0.15 * t, PI / 2 + t * PI * 2]} />; })}
    <House p={PLOT} s={pop(f, S4 + 2, 11)} door={k(f, S5, S5 + 6, 0, 1, out)} shiver={0.05 * Math.sin(f * 2) * (f >= S5 - 8 && f < S5 ? 1 : 0)} /><Dust f={f} at={S4 + 1} p={[PLOT[0], 0, Z + 0.4]} n={8} s={0.24} />
    <Cricket f={f} />
    {f >= KNOCK - 9 && f < S5 - 14 && (() => { const up = k(f, KNOCK - 9, KNOCK - 5) * (1 - k(f, S5 - 20, S5 - 14)), tap = Math.max(bump(f, KNOCK - 5, 5), bump(f, KNOCK + 1, 5)), rest: V3 = [1.62, 0.75, Z + 0.86], hit: V3 = [2.36, 0.93, Z + 0.4];
      return <Reach a={[1.42, 1.3, Z + 0.74]} b={mixV(rest, [hit[0] - 0.04 * tap, hit[1] + 0.3 * tap, hit[2]], up)} />; })()}
    {!nap ? <Bob pos={[bobX(f), 0, Z]} s={B} ry={f < S2 ? 0.1 : f < S2 + 36 ? 1.15 : f < S3 ? 0.55 : f < S3 + 10 ? 1.0 : f < PUSH ? lerp(lerp(1.0, 2.1, k(f, S3 + 10, S3 + 17)), 1.25, k(f, PUSH - 8, PUSH - 1)) : f < S4 ? 1.25 : f < S5 ? lerp(0.55, 0.85, k(f, KNOCK - 12, KNOCK - 5) * (1 - k(f, S5 - 16, S5 - 8))) : f < S6 ? lerp(0.55, -0.1, k(f, S5 + 6, GRAB - 12)) : f < 434 ? 0.45 : f < 480 ? 0.75 : lerp(0.75, -0.35, k(f, 480, 488))} pose={pose} hold={own} />
      : <><group position={[SIGN[0], 0, Z + 0.15]} scale={B}><Bob pose={{ sit: 1, lean: [-0.82 + 0.02 * Math.sin(f * 0.12), 0, 0], mouth: f < WAKE ? 0.1 : 0.14 + 0.4 * k(f, WAKE + 8, WAKE + 16), armL: [-0.75, 0, 0.75], armR: [-0.75, 0, -0.75] }} /><group rotation={[-0.82 + 0.02 * Math.sin(f * 0.12), 0, 0]}><Lids open={k(f, WAKE, WAKE + 4)} /></group></group>
        {f < WAKE && <Zs f={f} p={[SIGN[0] + 0.75, 1.9, Z]} s={1.1} />}</>}
    {f >= S5 + 4 && <Hire p={h} ry={f < RUN ? -0.35 : onRun ? 1.5 : 1.25} pose={hire} axe={big} s={T * k(f, S5 + 4, S5 + 12, 0.55, 1, out)} />}
    <Dust f={f} at={CHOP1 + 6} p={[TREE1[0] - 0.25, 0.5, TREE1[2] + 0.3]} n={6} s={0.13} c="#E2B27A" /><Dust f={f} at={FALL + 11} p={[TREE1[0] + 1.4, 0, TREE1[2] + 0.4]} n={10} s={0.4} />
  </>;
};

/** the words, one line at a time, inside 160 to 920 px. The last one sits under Bob, clear of the plan */
const LINES: [number, number, string, number?][] = [[0, S2, config.l1], [S2, S3, config.l2], [S3, S4, config.l3], [S4 + 9, S5, config.l4], [S5, S6, config.l5], [S6, S7, config.l6], [WAKE, TH_LEN, config.l7, 1395]];
const Say: React.FC<{ f: number }> = ({ f }) => { const c = LINES.find(([a, b]) => f >= a && f < b); if (!c || !c[2]) return null; const s = 0.9 + 0.1 * Math.min(1, (f - c[0] + 1) / 4);
  return <AbsoluteFill style={{ top: c[3] ?? 225, left: 160, width: 760, height: 200, textAlign: "center", fontFamily: "BalooL", fontWeight: 800, fontSize: 84, lineHeight: 1.0, color: "#fff", WebkitTextStroke: "16px #141414", paintOrder: "stroke fill", letterSpacing: -1, whiteSpace: "pre-line", transform: `scale(${s})`, transformOrigin: "50% 40%", display: "block" }}>{c[2]}</AbsoluteFill>; };
export const TinyHire: React.FC = () => { const f = useCurrentFrame(); return <AbsoluteFill><YS cam={camAt(f)} at={[1.5, 0, Z]} pines={false}><World f={f} /></YS><Say f={f} /></AbsoluteFill>; };
