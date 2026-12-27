import React, { useEffect, useMemo, useState } from "react";
import * as THREE from "three";
import { AbsoluteFill, Easing, continueRender, delayRender, staticFile, useCurrentFrame } from "remotion";
import { Cam, G, H, Part, V3, W, add, k, lerp, mixV, shake } from "./core";
import { Caps } from "./text";
import { wear } from "./looks";

/** The shot list player. A film is data (play.json: who is where, which pose, when, what the camera must see) and a board
 *  (what one format's stage can draw). The player draws it, and frames every shot so that what must be seen stays clear of the app's buttons.
 *  Everything is a pure function of the frame. Nothing here knows a brand or a story. */

/** one thing at one frame: place, turn about y, size, tilt, pose and mood (actors), its settings, the frame */
export type Who = { p: V3; ry: number; s: number; r: V3; pose: any; mood: any; set: Record<string, any>; f: number };
/** a pose or a move. A move is a function: t = frames since it began, f = the frame, args = what the shot list gave (times in seconds) */
export type Move = { v: any | ((t: number, f: number, args: any) => any); note: string };
export type Kind = {
  /** one line for the writer of a shot list: what it is and how big */
  note: string;
  /** width, height and (optional) height of its middle above its point, in world units at size 1. Default: it stands on its point */
  box: [number, number, number?];
  draw: (o: Who) => React.ReactNode;
  /** its settings and what each one does: { text: "the words on it" } */
  set?: Record<string, string>;
  /** true for the one kind that is the room's own switch (its lamps on or off): it is not drawn, its settings go to World as `room` */
  room?: boolean;
  /** true for the one prop that carries the brand name */
  brand?: boolean;
  /** true when words or numbers are painted on it, also when they are fixed: they are then never shown cut */
  words?: boolean;
  /** actors only: the face in body units, poses and moves, moods, ways of walking, named points on the body */
  face?: { c: V3; w: number; h: number };
  poses?: Record<string, Move>;
  moods?: Record<string, { v: any; note: string }>;
  gaits?: Record<string, { v: (pose: any, f: number) => any; note: string }>;
  points?: Record<string, { v: (o: Who) => V3; note: string }>;
};
export type Board = {
  /** sky, light, ground and camera in one. `at` = the place being looked at */
  World: React.FC<{ cam: Cam; at: V3; f: number; room?: Record<string, any>; children: React.ReactNode }>;
  places: Record<string, { p: V3; note: string }>;
  /** true when the world itself holds words or people that must always stay sharp: then no background is ever drawn soft */
  sharp?: boolean;
  kinds: Record<string, Kind>;
  /** short effects at a point, begun at frame `at` */
  fx: Record<string, { v: (o: { f: number; at: number; p: V3; s: number }) => React.ReactNode; note: string }>;
  /** what a body does when nobody tells it anything: a slow shift of weight, a head that drifts. The numbers are added to those of the pose under the same names, so every person needs an own `seed`
   *  and hands stay out of it. Breath and blinks are left out when the poses have them. Used only in a film that is drawn with life */
  life?: (f: number, seed: number) => any;
  /** flat words in the world, s = [width, height] */
  Label: React.FC<{ text: string; s: [number, number]; p?: V3; color?: string }>;
};

type Target = { p?: V3; on?: string; at?: V3 | string; stay?: boolean; by?: string; off?: V3; floor?: number };
type Seg = { a: number; b: number; to: Target; arc?: number; ease?: string; gait?: string };
type Turn = { a: number; v?: number; toward?: Target; heading?: number; cut?: boolean };
type Track = { pos: Seg[]; ry: Turn[]; pose: { a: number; name: string; args?: any; cut?: boolean }[]; mood: { a: number; name: string; cut?: boolean }[];
  rot: { a: number; b: number; v: V3 }[]; size: { a: number; b: number; v: number; pop?: boolean }[]; set: { a: number; b: number; v: Record<string, any> }[]; still?: { a: number; v: boolean }[] };
type Block = { shape?: keyof typeof G; text?: string; photo?: string; color?: string; size: any; at?: V3; turn?: V3 };
type See = { id?: string; part?: string; p?: V3; w?: number; h?: number };
type Shot = { a: number; b: number; see: See[]; dir: V3; room: number; move: "hold" | "follow" | "push" | "pull"; glide: number; lens?: number; still?: boolean };
type Fx = { f: number; fx: string; on?: string; off?: V3; p?: V3; amp?: number };
export type Play = { frames: number; window: [number, number, number, number]; things: Record<string, { kind?: string; blocks?: Block[]; box?: [number, number, number?]; set?: Record<string, any>; words?: boolean }>;
  tracks: Record<string, Track>; cams: Shot[]; fx: Fx[];
  /** 0 or left out: drawn as before life was added. 1: bodies and camera live (every rule for it hangs on `alive`) */
  life?: number;
  /** the look of the whole film, a name from looks.tsx. Left out or empty: the setting as it was made */
  look3d?: string;
  /** light laid over the finished picture: shade where things touch, a shine round fire and lamps at night (light.tsx). Not in a film with a look */
  light?: boolean;
  /** stretches [from, to) that are a photo: people and camera do not stir */
  still?: [number, number][];
  /** surprise beats [first frame, the word, end]: the picture holds its breath until the word */
  holds?: [number, number, number][] };
type Box = { c: V3; w: number; h: number };
export type Spot = { id: string; kind: "action" | "face" | "product"; c: V3; w: number; h: number };

const EASE: Record<string, (n: number) => number> = { io: Easing.inOut(Easing.cubic), in: Easing.in(Easing.quad), out: Easing.out(Easing.cubic), lin: Easing.linear, back: Easing.out(Easing.back(2.2)) };
const FOV = 40, TY = Math.tan((FOV * Math.PI) / 360), TX = (TY * W) / H, NONE: V3 = [0, 0, 0];
const mul = (a: V3, n: number): V3 => [a[0] * n, a[1] * n, a[2] * n];
const sub = (a: V3, b: V3): V3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const dot = (a: V3, b: V3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a: V3, b: V3): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const unit = (a: V3): V3 => mul(a, 1 / (Math.hypot(...a) || 1));
const rotY = (q: V3, ry: number): V3 => [q[0] * Math.cos(ry) + q[2] * Math.sin(ry), q[1], -q[0] * Math.sin(ry) + q[2] * Math.cos(ry)];
/** the row that is in force at frame f, among the first `upto` rows */
const last = (rows: { a: number }[], f: number, upto = rows.length) => { let i = -1; for (let j = 0; j < upto; j++) if (rows[j].a <= f) i = j; return i; };
/** blend any two values of the same shape: numbers, lists, poses */
export const mix = (a: any, b: any, t: number): any => {
  if (t <= 0 || b === undefined) return a;
  if (t >= 1 || a === undefined) return b;
  if (typeof a === "number" && typeof b === "number") return lerp(a, b, t);
  if (Array.isArray(a) && Array.isArray(b)) return b.map((x, i) => mix(a[i], x, t));
  if (a && b && typeof a === "object" && typeof b === "object") return Object.fromEntries([...new Set([...Object.keys(a), ...Object.keys(b)])].map((key) => [key, mix(a[key], b[key], t)]));
  return t < 0.5 ? a : b;
};

/** the largest difference in any number of two poses, whatever its name */
const gap = (a: any, b: any): number => typeof a === "number" && typeof b === "number" ? Math.abs(a - b) : a && b && typeof a === "object" && typeof b === "object" ? Object.keys(b).reduce((m, key) => Math.max(m, gap(a[key], b[key])), 0) : 0;
/** adds the numbers of `b` to those of the same name in `a`. What a pose does not have is left out */
const plus = (a: any, b: any, n: number): any => typeof a === "number" && typeof b === "number" ? a + b * n : Array.isArray(a) && Array.isArray(b) ? a.map((x, i) => plus(x, b[i], n))
  : a && b && typeof a === "object" && typeof b === "object" ? { ...a, ...Object.fromEntries(Object.keys(b).filter((key) => key in a).map((key) => [key, plus(a[key], b[key], n)])) } : a;
const SWAY = 0.003;  // the camera's breath: at most this share of the picture's height

const PICTURES = new Map<string, HTMLImageElement>();
/** loads real pictures before any frame is drawn. Wrap the whole scene in it: <Pictures files={["veranda.jpg"]}>...</Pictures> */
export const Pictures: React.FC<{ files: string[]; children: React.ReactNode }> = ({ files, children }) => {
  const [hold] = useState(() => delayRender("pictures")), [ready, set] = useState(false);
  useEffect(() => { Promise.all(files.map((f) => (PICTURES.has(f) ? null : new Promise<void>((done) => { const i = new Image(); i.onload = () => { PICTURES.set(f, i); done(); }; i.onerror = () => done(); i.src = staticFile(f); }))))
    .then(() => { set(true); continueRender(hold); }); }, [hold]);
  return ready ? <>{children}</> : null; };
/** a real picture as a flat thing in the world, s = [width, height]. It fills its shape and is cut at the sides, never squeezed: <Photo file="veranda.jpg" s={[2, 1.4]} />. Needs <Pictures> around the scene */
export const Photo: React.FC<{ file: string; s: [number, number] }> = ({ file, s }) => {
  const tex = useMemo(() => { const img = PICTURES.get(file); if (!img) return null; const t = new THREE.Texture(img), want = s[0] / s[1], has = img.width / img.height;
    t.colorSpace = THREE.SRGBColorSpace; t.repeat.set(Math.min(1, want / has), Math.min(1, has / want)); t.offset.set((1 - t.repeat.x) / 2, (1 - t.repeat.y) / 2); t.needsUpdate = true; return t; }, [file, s[0], s[1]]);
  return <mesh><planeGeometry args={s} />{tex ? <meshBasicMaterial map={tex} toneMapped={false} /> : <meshBasicMaterial color="#8a8a8a" />}</mesh>; };

/** what a board offers, as plain data: the words a shot list may use */
export const describe = (b: Board) => ({ life: !!b.life,
  places: Object.fromEntries(Object.entries(b.places).map(([n, q]) => [n, { p: q.p, note: q.note }])),
  fx: Object.fromEntries(Object.entries(b.fx).map(([n, q]) => [n, q.note])),
  kinds: Object.fromEntries(Object.entries(b.kinds).map(([n, q]) => [n, { note: q.note, box: q.box, set: q.set ?? {}, brand: !!q.brand, words: !!q.words, actor: !!q.poses, face: !!q.face, ...(q.room ? { room: true } : {}),
    poses: Object.fromEntries(Object.entries(q.poses ?? {}).map(([m, v]) => [m, v.note])), moods: Object.fromEntries(Object.entries(q.moods ?? {}).map(([m, v]) => [m, v.note])),
    gaits: Object.fromEntries(Object.entries(q.gaits ?? {}).map(([m, v]) => [m, v.note])), points: Object.fromEntries(Object.entries(q.points ?? {}).map(([m, v]) => [m, v.note])) }])),
});

export const play = (board: Board, data: Play, voice: { caps: any[] }) => {
  wear(data.look3d, data.light); const memo = new Map<string, any>(), ids = Object.keys(data.things);
  const busy = new Set<string>();
  /** worked out once. A question that leads back to itself (a thing placed by a thing that is placed by it) gets `safe`, never an endless loop */
  const once = <T,>(key: string, make: () => T, safe?: T): T => { if (memo.has(key)) return memo.get(key); if (busy.has(key)) return safe as T;
    busy.add(key); try { const v = make(); memo.set(key, v); return v; } finally { busy.delete(key); } };
  const T = (id: string): Track => data.tracks[id], K = (id: string): Kind | undefined => { const n = data.things[id]?.kind; return n ? board.kinds[n] : undefined; };
  const boxOf = (id: string): [number, number, number] => { const b = K(id)?.box ?? data.things[id]?.box ?? [1, 1]; return [b[0], b[1], b[2] ?? b[1] / 2]; };

  // ---- life: only in a film that asks for it
  const alive = Math.max(0, Math.min(1, data.life ?? 0)), holds = alive ? data.holds ?? [] : [], people = ids.filter((id) => K(id)?.poses);
  const quiet = holds.map(([a, word]): [number, number] => [a, word]), photos = alive ? data.still ?? [] : [];
  /** 1 = stirs, 0 = holds still: gone over the 24 frames before such a stretch, back over the 48 after it: faster looks like a twitch */
  const calm = (f: number, spans: [number, number][]) => spans.reduce((m, [a, b]) => Math.min(m, f < a ? 1 - k(f, a - 24, a) : f >= b ? k(f, b, b + 48) : 0), 1);
  /** the stretches in which one person is part of a photo */
  const stillOf = (id: string): [number, number][] => (alive ? once(`s|${id}`, () => { const rows = T(id).still ?? []; return [...photos, ...rows.flatMap((r, i): [number, number][] => (r.v ? [[r.a, rows[i + 1]?.a ?? data.frames]] : []))]; }) : []);
  /** the clock of breath and blinks: it stops in a photo */
  const clock = (id: string, f: number) => { const s = alive ? stillOf(id).find(([a, b]) => f >= a && f < b) : undefined; return s ? s[0] : f; };

  // ---- where a thing is
  const aim = (id: string, i: number, f: number): V3 => { const s = T(id).pos[i], to = s.to, was = (): V3 => (i ? posAt(id, s.a, i) : NONE);
    if (to.on) return anchor(to.on, to.at ?? NONE, f);
    if (to.stay) return was();
    if (to.floor !== undefined) { const q = was(); return [q[0], to.floor, q[2]]; }
    if (to.by) return add(posAt(to.by, s.a), to.off ?? NONE);
    return to.p ?? NONE; };
  const posAt = (id: string, f: number, upto?: number): V3 => { const segs = T(id).pos, n = upto ?? segs.length; return once(`p|${id}|${f}|${n}`, () => {
    const i = last(segs, f, n); if (i < 0) return segs.length && n ? aim(id, 0, segs[0].a) : [0, -60, 0] as V3;
    const s = segs[i], end = aim(id, i, f); if (f >= s.b || s.b <= s.a || !i) return end;
    const u = (f - s.a) / (s.b - s.a); return add(mixV(posAt(id, s.a, i), end, (EASE[s.ease ?? "io"] ?? EASE.io)(u)), [0, (s.arc ?? 0) * Math.sin(Math.PI * u), 0]); }, NONE); };
  const moving = (id: string, f: number) => { const segs = T(id).pos, i = last(segs, f); return i > 0 && f < segs[i].b ? segs[i] : undefined; };
  const point = (t: Target, f: number): V3 => (t.by ? add(posAt(t.by, f), t.off ?? NONE) : t.p ?? NONE);
  const turnOf = (id: string, j: number): number => once(`t|${id}|${j}`, () => { const r = T(id).ry[j], before = () => (j ? turnOf(id, j - 1) : 0);
    if (r.v !== undefined) return r.v;
    const s = r.heading !== undefined ? T(id).pos[r.heading] : undefined;
    const from = s ? posAt(id, s.a, r.heading) : posAt(id, r.a), to = s ? aim(id, r.heading!, s.b) : point(r.toward ?? {}, r.a), dx = to[0] - from[0], dz = to[2] - from[2];
    return Math.hypot(dx, dz) < 0.05 ? before() : Math.atan2(dx, dz); }, 0);
  /** the turn a thing gets from what carries it: it turns in as it arrives, turns with it while it rides, and keeps that turn when it is let go, until it is turned again */
  const carried = (id: string, f: number): number => { const segs = T(id).pos, i = last(segs, f); if (i < 0) return 0;
    if (segs[i].to.on) return ryAt(segs[i].to.on!, f) * (segs[i].b > segs[i].a ? k(f, segs[i].a, segs[i].b) : 1);
    let j = i; while (j >= 0 && !segs[j].to.on) j--; if (j < 0 || !(segs[j + 1].to.stay || segs[j + 1].to.floor !== undefined)) return 0;
    const freed = segs[j + 1].a; return T(id).ry.some((r) => r.a >= freed && r.a <= f) ? 0 : ryAt(segs[j].to.on!, freed); };
  const ryAt = (id: string, f: number): number => { const rows = T(id).ry, i = last(rows, f), base = carried(id, f); if (i < 0) return base;
    const cur = turnOf(id, i); if (!i || rows[i].cut) return base + cur;
    const was = turnOf(id, i - 1), d = Math.atan2(Math.sin(cur - was), Math.cos(cur - was)); return base + was + d * k(f, rows[i].a, rows[i].a + 6); };
  const sizeAt = (id: string, f: number): number => { const rows = T(id).size, i = last(rows, f); if (i < 0) return 0;
    const r = rows[i], was = i ? rows[i - 1].v : 0; return r.b <= r.a ? r.v : lerp(was, r.v, k(f, r.a, r.b, 0, 1, r.pop ? EASE.back : EASE.out)); };
  const rotAt = (id: string, f: number): V3 => { const rows = T(id).rot, i = last(rows, f); if (i < 0) return NONE;
    const r = rows[i], was = i ? rows[i - 1].v : NONE; return r.b <= r.a ? r.v : mixV(was, r.v, k(f, r.a, r.b)); };
  const setAt = (id: string, f: number) => { const out: Record<string, any> = { ...(data.things[id].set ?? {}) };
    for (const r of T(id).set) { if (r.a > f) break; for (const [key, v] of Object.entries(r.v)) out[key] = typeof v === "number" && typeof out[key] === "number" && r.b > r.a ? lerp(out[key], v, k(f, r.a, r.b, 0, 1, EASE.lin)) : v; }
    return out; };
  const poseAt = (id: string, f: number) => { const kind = K(id), rows = T(id).pose; if (!kind?.poses) return {};
    const val = (j: number, g = f) => { const q = kind.poses![rows[j].name]?.v; return typeof q === "function" ? q(g - rows[j].a, clock(id, g), rows[j].args ?? {}) : q ?? {}; };
    /** how long a change of pose lasts: 5 frames, with life up to 12 when the body goes far. A start on the word of a surprise stays quick, and a blend ends where the next pose begins */
    const long = (j: number): number => (!alive ? 5 : once(`l|${id}|${j}`, () => { const a = rows[j].a, far = gap(val(j - 1, a), val(j, a)), quick = holds.some(([, word]) => Math.abs(word - a) <= 1);
      return Math.min(quick ? 5 : 5 + Math.round(7 * Math.max(0, Math.min(1, (far - 0.15) / 0.85))), Math.max(1, (rows[j + 1]?.a ?? 1e9) - a)); }));
    const i = last(rows, f), s = moving(id, f); let pose = i < 0 ? {} : i && !rows[i].cut ? mix(val(i - 1), val(i), k(f, rows[i].a, rows[i].a + long(i))) : val(i);
    if (s?.gait && kind.gaits?.[s.gait]) pose = mix(pose, kind.gaits[s.gait].v(pose, f), Math.min(k(f, s.a, s.a + 3), 1 - k(f, s.b - 3, s.b)));
    return alive && board.life ? plus(pose, board.life(f, people.indexOf(id) + 1), alive * calm(f, [...quiet, ...stillOf(id)])) : pose; };
  /** the face leads the body: a mood that comes with a change of pose begins 3 frames before it. Not in a surprise beat, not across a cut of the camera, not for someone who jumps to a new place */
  const moodsOf = (id: string) => (!alive ? T(id).mood : once(`m|${id}`, () => { const out: Track["mood"] = [];
    for (const r of T(id).mood) { const body = r.cut || holds.some(([a, , b]) => r.a >= a && r.a < b) ? undefined : T(id).pose.find((q) => !q.cut && Math.abs(q.a - r.a) <= 5), shot = data.cams[shotAt(r.a)]?.a ?? 0;
      const a = body ? Math.max(body.a - 3, r.a >= shot ? shot : 0) : r.a; out.push({ ...r, a: Math.max(a, out.length ? out[out.length - 1].a : 0) }); }
    return out; }));
  const moodAt = (id: string, f: number) => { const kind = K(id), rows = moodsOf(id), i = last(rows, f); if (!kind?.moods || i < 0) return {};
    const val = (j: number) => kind.moods![rows[j].name]?.v ?? {}; return i && !rows[i].cut ? mix(val(i - 1), val(i), k(f, rows[i].a, rows[i].a + 4)) : val(i); };
  /** everything about one thing at one frame */
  const who = (id: string, f: number): Who => once(`w|${id}|${f}`, () => ({ p: posAt(id, f), ry: ryAt(id, f), s: sizeAt(id, f), r: rotAt(id, f), pose: poseAt(id, f), mood: moodAt(id, f), set: setAt(id, f), f: K(id)?.poses ? clock(id, f) : f }));
  /** a point on a thing in world space: a named point of its kind, or a place in its own units */
  const anchor = (id: string, at: V3 | string, f: number): V3 => { const o = who(id, f), named = typeof at === "string" ? K(id)?.points?.[at] : undefined;
    return named ? named.v(o) : add(o.p, rotY(mul(typeof at === "string" ? NONE : at, o.s || 1), o.ry)); };

  // ---- the camera: what must be seen is fitted into the part of the picture the app leaves free
  const boxAt = (see: See, f: number, hidden = false): Box | null => { if (!see.id) return { c: see.p ?? NONE, w: see.w ?? 1, h: see.h ?? 1 };
    const o = { ...who(see.id, f) }, kind = K(see.id), b = boxOf(see.id); if (o.s <= 0.01) { if (!hidden) return null; o.s = 1; }
    if (see.part === "face" && kind?.face) return { c: anchor(see.id, kind.face.c, f), w: kind.face.w * o.s, h: kind.face.h * o.s };
    return { c: add(o.p, [0, b[2] * o.s, 0]), w: b[0] * o.s, h: b[1] * o.s }; };
  const boxes = (s: Shot, a: number, b: number): Box[] => { const out: Box[] = []; for (let f = a; ; f = Math.min(b, f + 3)) { for (const see of s.see) { const q = boxAt(see, f); if (q) out.push(q); } if (f >= b) break; }
    const pad = 2 * shakeOf(s), list = out.length ? out : (s.see.map((see) => boxAt(see, a, true)) as Box[]);  // nothing shown in this shot: frame where its things are
    return list.map((q) => ({ c: q.c, w: q.w + pad, h: q.h + pad })); };
  const fit = (s: Shot, list: Box[], room: number): Cam => { const fwd = mul(unit(s.dir), -1), right = unit(cross(fwd, [0, 1, 0])), up = cross(right, fwd), [L, Tp, R, B] = data.window;
    const Z = Math.tan(((s.lens ?? FOV) * Math.PI) / 360) / TY, o = mul(list.reduce((m, q) => add(m, q.c), NONE), 1 / list.length), pts: V3[] = [];
    for (const q of list) { // the safe-area check measures a flat card that faces the camera by the box that card fills in the world: fit the same box
      const lo: V3 = [1e9, 1e9, 1e9], hi: V3 = [-1e9, -1e9, -1e9];
      for (const i of [-1, 1]) for (const j of [-1, 1]) for (const n of [-1, 1]) { const c = add(q.c, add(mul(right, (i * q.w) / 2), add(mul(up, (j * q.h) / 2), mul(fwd, n * 0.025)))); for (const a of [0, 1, 2]) { lo[a] = Math.min(lo[a], c[a]); hi[a] = Math.max(hi[a], c[a]); } }
      for (const i of [0, 1]) for (const j of [0, 1]) for (const n of [0, 1]) { const v = sub([i ? hi[0] : lo[0], j ? hi[1] : lo[1], n ? hi[2] : lo[2]], o); pts.push([dot(v, right), dot(v, up), dot(v, fwd)]); } }
    const span = (D: number): [number, number] | null => { let x0 = -1e9, x1 = 1e9, y0 = -1e9, y1 = 1e9;
      for (const [x, y, z] of pts) { const d = z + D; if (d < 0.3) return null; x0 = Math.max(x0, x - (R - 0.5) * 2 * d * TX * Z); x1 = Math.min(x1, x - (L - 0.5) * 2 * d * TX * Z); y0 = Math.max(y0, y + (Tp - 0.5) * 2 * d * TY * Z); y1 = Math.min(y1, y + (B - 0.5) * 2 * d * TY * Z); }
      return x0 <= x1 && y0 <= y1 ? [(x0 + x1) / 2, (y0 + y1) / 2] : null; };
    let lo = 0.4, hi = 600; for (let i = 0; i < 44; i++) { const m = (lo + hi) / 2; if (span(m)) hi = m; else lo = m; }
    const D = Math.max(hi * room, 2.6), [tx, ty] = span(D) ?? [0, 0], pos = add(o, add(mul(right, tx), add(mul(up, ty), mul(fwd, -D))));
    return { pos, at: add(pos, mul(fwd, 20)), fov: s.lens ?? FOV, focus: D }; };
  const blend = (a: Cam, b: Cam, t: number): Cam => ({ pos: mixV(a.pos, b.pos, t), at: mixV(a.at, b.at, t), fov: lerp(a.fov ?? FOV, b.fov ?? FOV, t), focus: lerp(a.focus ?? 20, b.focus ?? 20, t), grain: b.grain ?? a.grain });
  const shotAt = (f: number) => Math.max(0, last(data.cams, f));
  /** the strongest shake during a shot: what it sees gets that much room on every side */
  const shakeOf = (s: Shot) => data.fx.reduce((m, x) => (x.fx === "shake" && x.f >= s.a - 12 && x.f < s.b ? Math.max(m, x.amp ?? 0.25) : m), 0);
  /** how far the camera may drift in a shot that holds, in world units. What the shot sees gets that much room, as for a shake */
  const swayOf = (i: number): number => { const s = data.cams[i]; if (!alive || s.move !== "hold" || s.still) return 0;
    return once(`y|${i}`, () => { const list = boxes(s, s.a, Math.max(s.a, s.b - 1)), c = fit(s, list, s.room), mid = mul(list.reduce((m, q) => add(m, q.c), NONE), 1 / list.length);
      return SWAY * alive * 2 * Math.max(0, dot(sub(mid, c.pos), unit(sub(c.at, c.pos)))) * Math.tan(((s.lens ?? FOV) * Math.PI) / 360); }); };
  const sway = (c: Cam, n: number, f: number): Cam => { if (!n) return c; const fwd = unit(sub(c.at, c.pos)), right = unit(cross(fwd, [0, 1, 0])), up = cross(right, fwd), q = n * calm(f, [...quiet, ...photos]);
    const by = add(mul(right, 0.8 * q * Math.sin((f / 240) * 2 * Math.PI)), mul(up, 0.6 * q * Math.sin((f / 160) * 2 * Math.PI + 1))); return { ...c, pos: add(c.pos, by), at: add(c.at, by) }; };
  /** the distance a shot stands at when it has arrived: one number for the whole shot */
  const grainOf = (i: number): number => { const s = data.cams[i], end = Math.max(s.a, s.b - 1); return once(`g|${i}`, () => fit(s, boxes(s, s.a, s.move === "follow" ? Math.min(end, s.a + 10) : end), s.room).focus ?? 20); };  // a shot that follows stands as near as its first moments ask
  /** what a thing lies on or is worn by at frame f, step by step: a cup on a tray in somebody's hands */
  const under = (id: string, f: number): string[] => { const out: string[] = []; for (let n = id; out.length < 6; ) { const segs = T(n).pos, i = last(segs, f), on = i < 0 ? undefined : segs[i].to.on; if (!on) break; out.push((n = on)); } return out; };
  /** the one person whose face fills this shot, when nothing else of the story is in the picture for as long as it lasts: no other person, no thing, no words, no effect. Then what is behind may be soft.
   *  What they hold or wear belongs to them. In doubt nobody, and everything stays sharp */
  const aloneOf = (i: number): string | undefined => once(`o|${i}`, () => { const s = data.cams[i], id = s.see.find((x) => x.part === "face")?.id, end = Math.max(s.a, s.b - 1); if (!data.light || data.look3d || board.sharp || !id || !K(id)?.poses) return undefined;
    const own = (x: string, f: number) => x === id || under(x, f).includes(id);
    if (data.fx.some((x) => x.fx !== "shake" && x.f > s.a - 120 && x.f < s.b)) return undefined;
    for (let f = s.a; ; f = Math.min(end, f + 5)) { const c = viewOf(i, f), q = boxAt({ id, part: "face" }, f); if (!q || tall(c, q) < 0.2 || s.see.some((x) => !x.id || !own(x.id, f))) return undefined;
      for (const x of ids) { const b = own(x, f) || K(x)?.room ? null : boxAt({ id: x }, f); if (b && onScreen(c, b)) return undefined; } if (f >= end) return id; } });
  const camOf = (i: number, f: number): Cam => { const c = { ...viewOf(i, f), grain: grainOf(i) }, id = aloneOf(i); if (!id) return c;
    const q = boxAt({ id }, Math.min(Math.max(f, data.cams[i].a), data.cams[i].b - 1), true)!, b = boxAt({ id, part: "face" }, Math.min(Math.max(f, data.cams[i].a), data.cams[i].b - 1), true)!; const next = data.cams[i + 1], on = Math.min(data.cams[i].glide > 0 && i > 0 ? k(f, data.cams[i].a + data.cams[i].glide, data.cams[i].a + data.cams[i].glide + 8) : 1, next?.glide > 0 ? k(f, next.a - 9, next.a - 1, 1, 0) : 1);  // while the camera glides everything is sharp: the softness comes after it and goes before it
    return { ...c, soft: on, edge: dot(sub(b.c, c.pos), unit(sub(c.at, c.pos))) + Math.max(q.w, b.w) * 0.75 }; };
  const viewOf = (i: number, f: number): Cam => { const s = data.cams[i], end = Math.max(s.a, s.b - 1), g = Math.min(Math.max(f, s.a), end), room = s.room;
    if (s.move === "follow") return once(`c|${i}|${g}`, () => fit(s, boxes(s, Math.max(s.a, g - 10), Math.min(end, g + 10)), room));
    const n = swayOf(i), hold = once(`c|${i}`, () => fit(s, n ? boxes(s, s.a, end).map((q) => ({ c: q.c, w: q.w + 2 * n, h: q.h + 2 * n })) : boxes(s, s.a, end), room)); if (s.move !== "push" && s.move !== "pull") return sway(hold, n, g);
    const far = once(`c|${i}|far`, () => fit(s, boxes(s, s.a, end), room * 1.45)), u = k(g, s.a, end, 0, 1, EASE.out); return s.move === "push" ? blend(far, hold, u) : blend(hold, far, u); };
  const gliding = (f: number) => { const i = shotAt(f), s = data.cams[i]; return i > 0 && s.glide > 0 && f < s.a + s.glide; };
  /** the camera at frame f: the drawing and the safe-area check both read it */
  const camAt = (f: number): Cam => { const i = shotAt(f), s = data.cams[i]; let c = gliding(f) ? blend(camOf(i - 1, s.a - 1), camOf(i, f), k(f, s.a, s.a + s.glide)) : camOf(i, f);
    const q = data.fx.reduce((m, x) => (x.fx === "shake" ? add(m, shake(f, x.f, x.amp ?? 0.25)) : m), NONE); return { ...c, pos: add(c.pos, q), at: add(c.at, q) }; };
  const wordy = ids.filter((id) => data.things[id].words);
  /** true when any part of a box is inside the picture */
  const onScreen = (c: Cam, q: Box) => { const fwd = unit(sub(c.at, c.pos)), right = unit(cross(fwd, [0, 1, 0])), up = cross(right, fwd); let x0 = 9, x1 = -9, y0 = 9, y1 = -9;
    for (const i of [-1, 1]) for (const j of [-1, 1]) { const v = sub(add(q.c, add(mul(right, (i * q.w) / 2), mul(up, (j * q.h) / 2))), c.pos), d = dot(v, fwd); if (d < 0.2) return false;
      const z = Math.tan(((c.fov ?? FOV) * Math.PI) / 360) / TY, x = 0.5 + dot(v, right) / (2 * d * TX * z), y = 0.5 - dot(v, up) / (2 * d * TY * z); x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    return x1 > 0.01 && x0 < 0.99 && y1 > 0.01 && y0 < 0.99; };
  /** what the viewer must see at frame f */
  const spots = (f: number): Spot[] => { const s = data.cams[shotAt(f)], out: Spot[] = [], c = camAt(f), mid = add(c.pos, mul(unit(sub(c.at, c.pos)), 8));
    if (!gliding(f)) s.see.forEach((see, n) => { const q = boxAt(see, f), id = see.id ? see.id + (see.part ? "." + see.part : "") : "place" + n; if (!q || out.some((x) => x.id === id)) return;
      out.push({ id, kind: see.id && K(see.id)?.brand ? "product" : see.part === "face" ? "face" : "action", ...q }); });
    // a thing with words on it must be whole whenever any of it is in the picture, also when no shot asked to see it
    // (a close-up of a part of it was asked for on purpose: then that part is what must be whole. The brand's own sign is always whole)
    const close = (id: string) => !K(id)?.brand && s.see.some((see) => see.id === id && see.part);
    if (!gliding(f)) for (const id of wordy) { const q = out.some((x) => x.id === id) || close(id) ? null : boxAt({ id }, f); if (q && onScreen(c, q)) out.push({ id, kind: K(id)?.brand ? "product" : "action", ...q }); }
    return out.length ? out : [{ id: "view", kind: "action", c: mid, w: 0.4, h: 0.4 }]; };
  const focus = (f: number): V3 => { const s = data.cams[shotAt(f)], list = s.see.map((x) => boxAt(x, f)).filter(Boolean) as Box[]; if (!list.length) return NONE;
    const m = mul(list.reduce((a, q) => add(a, q.c), NONE), 1 / list.length); return [m[0], 0, m[2]]; };

  // ---- the drawing
  /** the dark outline of a thing built from blocks: never thicker than 1/50 of the thing, or a jar on a table gets black slabs for an edge (27 Dec 2026). In steps, so that a thing that grows needs few materials */
  const edge = (box: number[] | undefined, s: number) => Math.min(0.03, 1.25 ** Math.round(Math.log(Math.max(0.002, (Math.max(...(box ?? [2]).slice(0, 2)) * s) / 50)) / Math.log(1.25)));
  const room = ids.find((id) => K(id)?.room);
  const Thing: React.FC<{ id: string; f: number }> = ({ id, f }) => { const o = who(id, f), th = data.things[id], kind = K(id); if (o.s <= 0.01) return null; const held = !!data.light && under(id, f).some((x) => K(x)?.poses);  // the light asks what somebody wears or holds
    if (kind) return <group userData={{ alive: !!kind.poses, held }}>{kind.draw(o)}</group>;  // a look may want to know who is alive (the thermal one)
    return <group userData={{ held }} position={o.p} rotation={[o.r[0], o.ry + o.r[1], o.r[2]]} scale={o.s}>{(th.blocks ?? []).map((b, i) => b.photo !== undefined
      ? <group key={i} position={b.at} rotation={b.turn}><Photo file={b.photo} s={b.size} /></group> : b.text !== undefined
      ? <group key={i} position={b.at} rotation={b.turn}><board.Label text={b.text} s={b.size} color={b.color} /></group>
      : <Part key={i} g={G[b.shape ?? "box"]} c={b.color} s={b.size} p={b.at} r={b.turn} o={edge(th.box, o.s)} />)}</group>; };
  const pictures = [...new Set(ids.flatMap((id) => (data.things[id].blocks ?? []).flatMap((b) => (b.photo ? [b.photo] : []))))];
  const Scene: React.FC = () => { const f = useCurrentFrame();
    return <AbsoluteFill><Pictures files={pictures}><board.World cam={camAt(f)} at={focus(f)} f={f} room={room ? setAt(room, f) : undefined}>
      {ids.map((id) => <Thing key={id} id={id} f={f} />)}
      {data.fx.map((x, i) => (board.fx[x.fx] ? <React.Fragment key={i}>{board.fx[x.fx].v({ f, at: x.f, p: x.on ? add(posAt(x.on, x.f), x.off ?? NONE) : x.p ?? NONE, s: 1 })}</React.Fragment> : null))}
    </board.World></Pictures><Caps list={voice.caps as any} /></AbsoluteFill>; };
  /** how much of the picture's height a box takes, 0 to 1 */
  const tall = (c: Cam, q: Box) => { const d = dot(sub(q.c, c.pos), unit(sub(c.at, c.pos))), z = Math.tan(((c.fov ?? FOV) * Math.PI) / 360) / TY; return d < 0.2 ? 0 : q.h / (2 * d * TY * z); };
  return { Scene, camAt, spots, poseAt, who, boxAt, onScreen, tall };
};
