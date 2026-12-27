import React, { useLayoutEffect, useRef } from "react";
import * as THREE from "three";
import type { Board, Kind, Move, Who } from "./player";
import { Cam, Finish, Glow, V3, add, bump, k, lerp, mixC, mixV } from "./core";
import { BOX, Fine as M, SPH, Words, paint, rnd } from "./fine";
import { FontGate } from "./text";
import { AT, Act, Bag, Blanket, Chair, Clock, Cup, Door, FOODS, Form, Frame, Home, How, Key, Lamp, Letter, Look, MOODS, Mist, Mood, Name, OWN, PEOPLE, PICTURES, Person, Phone, Plant, Plate, Product, Rope, SCREENS, SEAT, Sign, Steam, Live, TOP, Table, Umbrella,
  World as Stage, blink, bodyPoint, breath, dressed, headPoint, hold, joint, jump, lips, seated, startle, walk } from "./stage";

/** The board of the home room. The room stands twice in the world of a shot list: by day round x 0, by night 300 m to the right of it. Only the one the camera stands in is drawn, moved back to the origin with everything in it.
 *  A held thing rides on the point `held`: every pose that holds something says itself where that is, so the thing lies in the hand and moves with it. */
const PI = Math.PI, sin = Math.sin, cos = Math.cos;
const vec = (a: V3) => new THREE.Vector3(...a), arr = (q: THREE.Vector3): V3 => [q.x, q.y, q.z];
const less = (a: V3, b: V3): V3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], times = (a: V3, n: number): V3 => [a[0] * n, a[1] * n, a[2] * n];
const num = (x: any, d: number): number => (typeof x === "number" && Number.isFinite(x) ? x : d);
const c01 = (n: number) => Math.max(0, Math.min(1, n));
/** seconds of a shot list in frames */
const sec = (x: any, d: number) => Math.max(1, Math.round(num(x, d) * 30));

// ================================================================ the world
const NIGHT = 300;
type Shut = { axis: 0 | 2; v: number; near: number };
const WALLS: Shut[] = [{ axis: 0, v: -5.06, near: 0.3 }, { axis: 0, v: 5.06, near: 0.3 }, { axis: 2, v: -2.7, near: 0.35 }, { axis: 2, v: 4.66, near: 0.3 }];
const boxes = new WeakMap<THREE.Object3D, THREE.Box3>();
const boxOf = (o: THREE.Object3D) => { let b = boxes.get(o); if (!b) { b = new THREE.Box3().setFromObject(o); boxes.set(o, b); } return b; };
/** the share of the line a to a + d at which it leaves a box, or -1 when it misses it */
const leaves = (b: THREE.Box3, a: V3, d: V3) => { let t0 = 0, t1 = 1; const lo = arr(b.min), hi = arr(b.max);
  for (const i of [0, 1, 2]) { const q = Math.abs(d[i]) < 1e-6 ? 1e-6 : d[i], x = (lo[i] - a[i]) / q, y = (hi[i] - a[i]) / q; t0 = Math.max(t0, Math.min(x, y)); t1 = Math.min(t1, Math.max(x, y)); } return t0 <= t1 ? t1 : -1; };
/** The room, opened like a doll's house: a wall between the camera and the place it looks at is taken away with what hangs on it, and so is furniture that stands in the line of sight. When a story has a door of its own, the room's shut leaf goes */
const Scenery: React.FC<{ night: boolean; lamps: number; cam: Cam; at: V3; f: number }> = ({ night, lamps, cam, at, f }) => { const ref = useRef<THREE.Group>(null);
  useLayoutEffect(() => { const g = ref.current; if (!g) return; g.updateWorldMatrix(true, true); let mine: THREE.Object3D | undefined, own = false, top: THREE.Object3D = g; while (top.parent) top = top.parent;
    top.traverse((o) => { if (o.userData.leaf && !o.parent?.userData.ownLeaf) own = true; });
    const way = vec(less(cam.at, cam.pos)).normalize(), side = new THREE.Vector3(-way.z, 0, way.x).normalize(), far = Math.min(40, Math.hypot(at[0] - cam.pos[0], at[2] - cam.pos[2]) / Math.max(0.3, Math.hypot(way.x, way.z))), d = times(arr(way), far);
    const from: V3[] = [cam.pos, add(cam.pos, times(arr(side), 0.4)), add(cam.pos, times(arr(side), -0.4)), add(cam.pos, [0, 0.4, 0])], shut = WALLS.filter((w) => (cam.pos[w.axis] - w.v) * w.v > 0);  // the camera stands outside that wall
    for (const o of g.children) { if (o.userData.ownLeaf) mine = o; const b = boxOf(o); if (b.isEmpty()) continue; const mid = arr(b.getCenter(new THREE.Vector3())), size = b.getSize(new THREE.Vector3());
      const wall = shut.some((w) => Math.abs(mid[w.axis] - w.v) < w.near), solid = size.y > 0.35 && Math.max(size.x, size.z) < 7;
      o.visible = !(wall || (solid && (b.containsPoint(vec(cam.pos)) || from.some((q) => { const t = leaves(b, q, d); return t >= 0 && (1 - t) * far > 0.9; })))); }
    if (mine && own) mine.visible = false; });
  return <group ref={ref}><Home night={night} f={f} lamps={lamps} /></group>; };
const World: Board["World"] = ({ cam, at, f, room, children }) => { const lamps = room?.lamps === false ? 0 : c01(num(room?.lamps, 1)); const night = cam.pos[0] > NIGHT / 2, o: V3 = [night ? NIGHT : 0, 0, 0], c: Cam = { ...cam, pos: less(cam.pos, o), at: less(cam.at, o) };
  // a shot that sees nothing yet looks at the world's zero point: then the place in front of the lens counts
  const near = less(at, o), look: V3 = Math.abs(near[0]) < 120 ? near : add(c.pos, times(arr(vec(less(c.at, c.pos)).normalize()), 4));
  return <><FontGate><Stage cam={c} night={night} lamps={lamps}><Scenery key={String(night)} night={night} lamps={lamps} cam={c} at={look} f={f} /><group position={times(o, -1)}>{children}</group></Stage></FontGate><Finish dark={night ? 0.34 : 0.22} tint={night ? (lamps > 0.3 ? "#FFB060" : "#6E8CFF") : "#FFC27A"} tintA={0.14} /></>; };
const Label: Board["Label"] = ({ text, s, p, color = "#FFF6DF" }) => { const c = new THREE.Color(color); return <Words text={text} s={s} p={p} color={color} edge={c.r + c.g + c.b < 0.6 ? "#FFF6DF" : "#4A2810"} />; };

// ================================================================ the people
/** a pose in body units: the hands too, so that poses blend. free: 1 = the arms hang and may swing. lift: off the ground. aside: a step to the own left. flat: 1 = lying on the back, the point under the middle of the body.
 *  shut: eyes closed by the pose. tilt: how far a cup in both hands is tipped. spoon: 1 = eats with one. hold: where the thing is that is held: its own point */
type Pose = { hip: number; sit: number; lean: number; twist: number; side: number; sink: number; head: V3; L: V3; R: V3; feet: [V3, V3]; free: number; lift: number; aside: number; flat: number; shut: number; tilt: number; spoon: number; hold: V3; hl: number[]; hr: number[] };
/** the shape of a hand, as hl and hr of the stage's Act: curl, where the palm and the fingers are drawn to, point. It is kept at a hundredth of its size: the player measures how far two poses lie apart by their largest number, and a finger must not change the time of a move */
const hand = (curl: number, palm: V3 = [0, 0, 0], aim: V3 = [0, 0, 0], point = 0): number[] => [curl, point, ...palm, ...aim].map((n) => n / 100);
const REST: Pose = { hl: hand(0.4), hr: hand(0.4), hip: 0.8, sit: 0, lean: 0, twist: 0, side: 0, sink: 0, head: [0, 0, 0], L: [0.265, 0.67, 0.05], R: [-0.265, 0.67, 0.05], feet: [[0.095, 0, 0.02], [-0.095, 0, 0.02]], free: 1, lift: 0, aside: 0, flat: 0, shut: 0, tilt: 0, spoon: 0, hold: [-0.265, 0.635, 0.06] };
const full = (p: any): Pose => ({ ...REST, ...(p ?? {}) });
/** a pose with busy arms */
const pose = (q: Partial<Pose>): Pose => { const p = { ...REST, free: 0, ...q }; return q.hold ? p : { ...p, hold: [(p.L[0] + p.R[0]) / 2, (p.L[1] + p.R[1]) / 2 - 0.058, (p.L[2] + p.R[2]) / 2] }; };
const flip = (q: V3): V3 => [-q[0], q[1], q[2]];
const both = (x: number, y: number, z: number): { L: V3; R: V3 } => ({ L: [x, y, z], R: [-x, y, z] });
type Hands = { hl: number[]; hr: number[] };
const flipHand = (h: number[]) => h.map((n, i) => (i === 2 || i === 5 ? -n : n)), mixHand = (a: number[], b: number[], u: number) => a.map((n, i) => lerp(n, b[i], u));
/** both hands alike, given for the left one */
const pair = (curl: number, palm?: V3, aim?: V3): Hands => { const h = hand(curl, palm, aim); return { hl: h, hr: flipHand(h) }; };
/** hands on their way from rest into a shape: the wrist turns late, when the arm is nearly there */
const shape = (h: Partial<Hands>, u: number): Hands => ({ hl: mixHand(REST.hl, h.hl ?? REST.hl, u ** 3), hr: mixHand(REST.hr, h.hr ?? REST.hr, u ** 3) });
/** closed round a cup, open towards one that comes, on the hips, flat on the knees or a top, on the own body, open to the front */
const GRASP = pair(0.58, [-2, 0, 0], [0, 0, 1]), OPEN = pair(0.1, [-2, 0, 0], [0, 0, 1]), HIPS = pair(0.25, [-2, 0, 0], [0, 0, 0.6]), KNEES = pair(0.12, [0, -3, 0], [0.45, 0.25, 0]), SELF = pair(0.15, [0, 0, -4]), FRONT = pair(0.05, [0, 0, 2]);
const mirror = (p: Pose): Pose => ({ ...p, L: flip(p.R), R: flip(p.L), hold: flip(p.hold), hl: flipHand(p.hr), hr: flipHand(p.hl), twist: -p.twist, side: -p.side, head: [p.head[0], -p.head[1], -p.head[2]], feet: [flip(p.feet[1]), flip(p.feet[0])] });
/** both hands round a cup whose base is at b, all in body units */
const round = (who: Look, b: V3, tilt = 0): { L: V3; R: V3; hold: V3 } => { const s = who.s, g = hold(times(b, s), 0, tilt); return { L: times(g.L, 1 / s), R: times(g.R, 1 / s), hold: b }; };
const CHEST: V3 = [0, 1.04, 0.31], AWAY: V3 = [0, 1.12, 0.52];
/** bent down to a thing whose foot stands at height low. u 0 upright to 1 down; b = where the foot of the thing is */
const bend = (low: number, u: number) => { const d = c01((0.95 - low) / 0.95); return { hip: lerp(0.8, lerp(0.8, 0.36, d), u), lean: lerp(0, lerp(0.2, 0.95, d), u), sit: 0.6 * d * u, head: [lerp(0.24, -0.38, d) * u, 0, 0] as V3, b: mixV(CHEST, [0, low, 0.42], u) }; };

type Make = (t: number, f: number, a: any, who: Look) => Pose;
const rest: Make = (_t, f) => ({ ...REST, sink: 0.2 * breath(f) });
const holding: Make = (_t, f, _a, who) => pose({ ...round(who, CHEST), ...GRASP, sink: 0.2 * breath(f), head: [0.05, 0, 0] });
const drinking: Make = (t, _f, a, who) => { const len = a.for === undefined ? 1e6 : Math.max(24, sec(a.for, 2)), u = k(t, 0, 12) * (1 - k(t, len - 10, len)), tilt = 0.35 * k(t, 10, 18) * (1 - k(t, len - 16, len - 8)), nod = -0.08;
  const mouth = times(lips(who, { p: [0, 0, 0], ry: 0, head: [nod, 0, 0] }, tilt), 1 / who.s); return pose({ ...round(who, mixV(CHEST, mouth, u), tilt), ...GRASP, tilt, head: [lerp(0.05, nod, u), 0, 0] }); };
const talking: Make = (t, _f, _a) => pose({ hl: hand(0.15, [-0.5, 1.5, 0]), hr: hand(0.2, [1, 0.5, 0]), L: [0.3, 1.06 + 0.07 * sin(t * 0.19), 0.29 + 0.04 * sin(t * 0.13)], R: [-0.25, 1.22 + 0.09 * sin(t * 0.16 + 1.8), 0.32 + 0.05 * sin(t * 0.21)], head: [0.04 * sin(t * 0.27), 0.05 * sin(t * 0.09), 0.03 * sin(t * 0.14)] });
const slumping: Make = (_t, f) => ({ ...REST, sink: 1.5 + 0.15 * breath(f), lean: 0.17, head: [0.34, 0, 0], L: [0.225, 0.61, 0.14], R: [-0.225, 0.61, 0.14] });
const lying: Make = (_t, f) => pose({ flat: 1, feet: [[0.1, 0, -0.085], [-0.1, 0, -0.085]], L: [0.28, 0.69, 0.04], R: [-0.28, 0.69, 0.04], head: [0.16, 0, 0], sink: 0.15 * breath(f) });

/** name: [the pose, what it is, arguments it has from the start] */
const POSES: Record<string, [Make, string, any?]> = {
  rest: [rest, "standing, arms at the sides, a quiet breath"],
  hold: [holding, "holds a cup or a small thing in front of the chest with both hands; the thing rides on the point hands"],
  offer: [(t, _f, _a, who) => { const u = k(t, 0, 10); return pose({ ...round(who, mixV(CHEST, AWAY, u)), ...GRASP, lean: 0.26 * u, head: [-0.1 * u, 0, 0.08 * u] }); }, "leans forward and holds a thing out to someone in front, with both hands; the other stands about 1.05 away, face to face. Seen best a little from the side"],
  take: [(t, _f, a, who) => { const at = sec(a.at, 0.6), u = k(t, 0, at * 0.7) * (1 - k(t, at + 3, at + 15)), g = round(who, mixV(CHEST, AWAY, u)), on = k(t, 0, at * 0.7), shut = k(t, at - 3, at), open = 0.13 * on * (1 - shut); return pose({ ...shape({ hl: mixHand(OPEN.hl, GRASP.hl, shut), hr: mixHand(OPEN.hr, GRASP.hr, shut) }, on), hold: g.hold, L: add(mixV(REST.L, g.L, on), [open, 0, 0]), R: add(mixV(REST.R, g.R, on), [-open, 0, 0]), lean: 0.2 * u }); }, "reaches out with open hands for a thing that is offered, closes them on it and draws it to the chest; args at: seconds until the hands are on it (0.6): let it ride on hands from then"],
  drink: [drinking, "lifts the cup from the chest to the lips and drinks; args for: seconds until it is back at the chest (left out: it stays at the lips). The cup rides on hands; give the cup the setting tilt 0.35 while it is up"],
  wipe: [(t, _f, a, who) => { const h = num(a.height, 0.76) / who.s, u = k(t, 0, 8); return pose({ ...shape(pair(0.1, [0, -3, 0], [0, 0.3, 1]), u), R: mixV(REST.R, [-0.06 + 0.13 * sin(t * 0.4), h + 0.045, 0.4 + 0.05 * cos(t * 0.4)], u), L: mixV(REST.L, [0.22, h + 0.045, 0.3], u), lean: 0.24 * u, head: [0.2 * u, 0, 0] }); }, "wipes a table or worktop in small circles with the right hand; args height: of the top (0.76, the table)"],
  pick_up: [(t, _f, a, who) => { const at = sec(a.at, 0.5), q = bend(num(a.height, 0) / who.s, k(t, 0, at) * (1 - k(t, at + 2, at + 17))), { b, ...body } = q, g = round(who, b), on = k(t, 0, at); return pose({ ...body, ...shape(GRASP, on), hold: g.hold, L: mixV(REST.L, g.L, on), R: mixV(REST.R, g.R, on) }); }, "bends to a thing 0.42 in front, takes it with both hands and comes up holding it; args height: what the thing stands on (0 floor, 0.74 table, 0.46 a seat), at: seconds until the hands are on it (0.5): let it ride on hands from then"],
  put_down: [(t, _f, a, who) => { const at = sec(a.at, 0.6), q = bend(num(a.height, 0) / who.s, k(t, 0, at) * (1 - k(t, at + 3, at + 18))), { b, ...body } = q, g = round(who, b), off = k(t, at + 2, at + 14); return pose({ ...body, ...shape(GRASP, 1 - off), hold: g.hold, L: mixV(g.L, REST.L, off), R: mixV(g.R, REST.R, off), free: off }); }, "sets a held thing down 0.42 in front and comes up with empty hands; args height: of the top it goes on (0 floor, 0.74 table, 0.46 a seat), at: seconds until it stands there (0.6): let it go then"],
  wave: [(t) => { const u = k(t, 0, 7); return pose({ ...shape({ hr: FRONT.hr }, u), R: mixV(REST.R, [-0.42 + 0.08 * sin(t * 0.5), 1.55, 0.12], u), L: REST.L, side: 0.04 * u, head: [0, 0, 0.05 * u] }); }, "waves with a raised right hand, as long as the pose lasts"],
  point: [(t, _f, a) => { const s = Math.max(-1, Math.min(1, num(a.side, -0.75))), up = Math.max(-1, Math.min(1, num(a.up, 0.1))), n = Math.abs(s) * 1.25, u = k(t, 0, 7), d = arr(vec([-sin(n), up * 0.8, cos(n)]).normalize());
    const p = pose({ ...shape({ hr: hand(1, [0, -1.5, 0], [0, 0, 0], 1) }, u), R: mixV(REST.R, add([-0.17, 1.2, 0], times(d, 0.5)), u), L: REST.L, twist: -0.2 * Math.abs(s) * u, head: [-0.2 * up * u, -0.45 * Math.abs(s) * u, 0] }); return s > 0 ? mirror(p) : p; }, "points with a straight arm and looks there, to the own right if no args are given; args side: -1 to the own right, 1 to the own left, 0 straight ahead (hard to read from the front) (-0.75); up: -1 down to 1 up (0.1)"],
  shrug: [(t, _f, a) => { const n = Math.max(16, sec(a.for, 1.1)), u = k(t, 0, 6) * (1 - k(t, n - 8, n)); return { ...REST, ...shape(pair(0.1, [0, 3, 0.8], [0.6, 0, 0]), u), free: 1 - u, ...both(lerp(0.265, 0.42, u), lerp(0.67, 1.08, u), lerp(0.05, 0.2, u)), sink: -1.1 * u, head: [0, 0, 0.16 * u] }; }, "lifts the shoulders with open hands, then lets go; args for: seconds (1.1)"],
  nod: [(t, f, a) => { const n = sec(a.for, 0.9); return { ...rest(t, f, a, PEOPLE.woman), head: [0.42 * sin(t * 0.36) ** 2 * (1 - k(t, n - 5, n)), 0, 0] }; }, "nods yes; args for: seconds (0.9)"],
  shake_head: [(t, f, a) => { const n = sec(a.for, 1.1); return { ...rest(t, f, a, PEOPLE.woman), head: [0.06, 0.48 * sin(t * 0.5) * (1 - k(t, n - 6, n)), 0] }; }, "shakes the head for no; args for: seconds (1.1)"],
  look_up: [(t) => ({ ...REST, head: [-0.46 * k(t, 0, 7), 0, 0], lean: -0.08 * k(t, 0, 7) }), "standing, looks up"],
  look_down: [(t) => ({ ...REST, head: [0.46 * k(t, 0, 7), 0, 0] }), "standing, looks down in front of the feet"],
  look_around: [(t) => ({ ...REST, head: [0, 0.6 * k(t, 0, 7) - 1.2 * k(t, 16, 26) + 0.6 * k(t, 36, 44), 0], twist: 0.12 * k(t, 0, 7) - 0.24 * k(t, 16, 26) + 0.12 * k(t, 36, 44) }), "looks to the own left, then to the right, then ahead again, 1.5 seconds"],
  lean_in: [(t) => ({ ...REST, lean: 0.34 * k(t, 0, 9), head: [-0.1 * k(t, 0, 9), 0, 0], L: mixV(REST.L, [0.25, 0.66, 0.15], k(t, 0, 9)), R: mixV(REST.R, [-0.25, 0.66, 0.15], k(t, 0, 9)) }), "bends forward to look closely at something"],
  think: [(t) => { const u = k(t, 0, 8); return pose({ ...shape({ hl: hand(0.3, [0, 0, -2]), hr: hand(0.8, [0, 0, -2]) }, u), R: mixV(REST.R, [-0.05, 1.26, 0.22], u), L: mixV(REST.L, [-0.1, 1.0, 0.24], u), head: [-0.04 * u, 0.12 * u, 0.1 * u] }); }, "a hand at the chin, the other arm across"],
  cross_arms: [(t) => { const u = k(t, 0, 8); return pose({ ...shape(pair(0.3, [0, 0, -2]), u), L: mixV(REST.L, [-0.13, 1.06, 0.21], u), R: mixV(REST.R, [0.13, 1.01, 0.25], u), lean: -0.05 * u }); }, "arms crossed on the chest"],
  proud: [(t) => { const u = k(t, 0, 8); return pose({ ...shape(HIPS, u), L: mixV(REST.L, [0.25, 0.9, 0.03], u), R: mixV(REST.R, [-0.25, 0.9, 0.03], u), lean: -0.09 * u, sink: -0.4 * u, head: [-0.05 * u, 0, 0] }); }, "chest out, hands on the hips"],
  slump: [slumping, "shoulders and head hang, sad or tired"],
  startle: [(t) => { const s = startle(t, 0, 1.3), u = k(t, 0, 4); return pose({ ...shape(FRONT, u), L: mixV(REST.L, [0.33, 1.38, 0.22], u), R: mixV(REST.R, [-0.33, 1.38, 0.22], u), lean: s.lean, lift: s.hop, sink: -0.6 * u }); }, "a start of surprise: a small hop back with raised hands"],
  cheeks: [(t) => { const u = k(t, 0, 6); return pose({ ...shape(pair(0.12, [-2, 0, -0.5], [0.3, 1.5, 0]), u), L: mixV(REST.L, [0.195, 1.39, 0.12], u), R: mixV(REST.R, [-0.195, 1.39, 0.12], u) }); }, "both hands on the cheeks, for shock or delight"],
  cover_mouth: [(t) => { const u = k(t, 0, 6); return pose({ ...shape({ hl: SELF.hl, hr: hand(0.15, [0, 0, -4], [1, 0.3, 0]) }, u), R: mixV(REST.R, [-0.015, 1.385, 0.235], u), L: mixV(REST.L, [0.12, 1.0, 0.22], u), head: [0.05 * u, 0, 0.04 * u] }); }, "the right hand before the mouth, for a giggle or a gasp"],
  hug: [(t) => { const u = k(t, 0, 8), c = k(t, 17, 27); return pose({ ...shape(pair(0.2, [-2, 0, 0]), u), L: mixV(REST.L, mixV([0.46, 1.36, 0.24], [0.02, 1.14, 0.46], c), u), R: mixV(REST.R, mixV([-0.46, 1.32, 0.24], [-0.3, 1.02, 0.44], c), u), aside: 0.13 * c, lean: 0.05 * u, side: 0.06 * c, head: [-0.04 * u + 0.1 * c, 0, 0.06 * u - 0.2 * c] }); }, "opens both arms wide, a welcome, and closes them after 0.9 seconds round someone who stands 0.36 in front, face to face and also in this pose: each steps a little aside by itself, so the heads lie on each other's shoulders. Mind that it does not begin nearer than 0.36"],
  talk: [talking, "talks with moving hands; use with a mood whose name begins with talk"],
  laugh: [(t) => pose({ ...SELF, L: [0.08, 0.98, 0.22], R: [-0.1, 1.02, 0.22], sink: 0.6 * Math.abs(sin(t * 0.42)), lean: -0.13 + 0.05 * sin(t * 0.42), side: 0.06, head: [-0.2 + 0.07 * sin(t * 0.84), 0, 0.12] }), "shakes with laughter, hands on the belly; use with the mood laugh"],
  cry: [(t) => pose({ ...pair(0.1, [0, 0, -4], [0, 1.5, 0]), R: [-0.085 + 0.012 * sin(t * 0.5), 1.45, 0.29], L: [0.085 + 0.012 * sin(t * 0.5), 1.45, 0.29], sink: 0.9 + 0.3 * Math.abs(sin(t * 0.3)), head: [0.2, 0, 0], lean: 0.08 }), "weeps into both hands, shoulders shaking; the hands hide the eyes"],
  clap: [(t) => { const x = 0.04 + 0.19 * Math.abs(sin(t * 0.5)); return pose({ ...both(x, 1.24, 0.34), ...pair(0.04, [-3, 0, 0], [0.5, 1.5, 1]), head: [-0.05, 0, 0.05 * sin(t * 0.2)] }); }, "claps in front of the chest with wide swings, as long as the pose lasts"],
  cheer: [(t, _f, a) => { const n = sec(a.for, 1.5), u = k(t, 0, 6), go = 1 - k(t, n - 8, n); return pose({ ...shape(FRONT, u), L: mixV(REST.L, [0.32, 1.64 + 0.03 * sin(t * 0.6) * go, 0.08], u), R: mixV(REST.R, [-0.32, 1.64 + 0.03 * sin(t * 0.6) * go, 0.08], u), lift: 0.09 * Math.abs(sin(t * 0.3)) * go, head: [-0.12 * u, 0, 0] }); }, "both arms up with small hops; args for: seconds of hopping (1.5), the arms stay up"],
  jump: [(t, _f, a) => { const up = jump(t, 6, 15, Math.max(0, Math.min(1, num(a.high, 0.3)))), dip = bump(t, 0, 8) + bump(t, 20, 8), air = k(t, 5, 9) * (1 - k(t, 18, 24)); return { ...REST, ...shape(FRONT, air), free: 1 - air, lift: up, hip: 0.8 - 0.12 * dip, lean: 0.12 * dip, ...both(lerp(0.265, 0.36, air), lerp(0.67, 1.3, air), lerp(0.05, 0.1, air)) }; }, "one jump on the spot; args high: metres (0.3)"],
  push: [(t) => { const u = k(t, 0, 6); return pose({ ...shape(pair(0.05, [0, 0, 3], [0, 3, 0]), u), hip: lerp(0.8, 0.76, u), feet: [[0.1, 0, lerp(0.02, 0.18, u)], [-0.1, 0, lerp(0.02, -0.24, u)]], L: mixV(REST.L, [0.19, 1.14, 0.57], u), R: mixV(REST.R, [-0.19, 1.14, 0.57], u), lean: 0.32 * u, head: [-0.24 * u, 0, 0] }); }, "one foot back, leans forward with both arms out, the hands 0.57 in front against a thing 1.1 high; seen best from the side"],
  crouch: [(t) => { const u = k(t, 0, 9); return pose({ ...shape(KNEES, u), hip: lerp(0.8, 0.4, u), sit: 0.5 * u, lean: 0.38 * u, L: mixV(REST.L, [0.12, 0.36, 0.36], u), R: mixV(REST.R, [-0.12, 0.36, 0.36], u), head: [-0.12 * u, 0, 0] }); }, "squats down, hands on the knees; the head is about 0.4 lower"],
  phone_ear: [(t, f) => { const u = k(t, 0, 8); return pose({ ...shape({ hr: hand(0.62, [2.4, 0, 0.2], [0.1, 1.2, 0.35]) }, u), R: mixV(REST.R, [-0.25, 1.452, 0.075], u), L: REST.L, hold: mixV(REST.hold, [-0.214, 1.462, 0.074], u), head: [0.05, 0.03 * sin(f * 0.05), -0.07 * u], sink: 0.2 * breath(f) }); }, "a phone at the right ear, listens or talks (with a mood whose name begins with talk); the kind phone rides on held with its setting how: ear"],
  read: [(_t, f, a) => pose({ L: [0.118, 1.06, 0.33], R: [-0.118, 1.06, 0.33], ...pair(0.5, [-2, 0, 0.4], [0, 0.9, 0.7]), hold: [0, 1.075, 0.35], head: [0.3 + 0.02 * sin(f * 0.05), num(a.scan, 0) * 0.08 * sin(f * 0.11), 0], sink: 0.2 * breath(f) }), "looks down at a letter or a photo held in both hands; the thing rides on held (its setting how stays read); args scan: 1 the eyes go along the lines"],
  look_phone: [(_t, f) => pose({ R: [-0.055, 1.08, 0.3], L: [0.085, 1.115 + 0.012 * sin(f * 0.21), 0.3 + 0.008 * sin(f * 0.21)], hr: hand(0.5, [0.8, 0.8, -1.6], [0.8, 1.4, 0]), hl: hand(0.75, [-1, -0.6, 0.3], [-1.3, 0.6, 0.1], 0.9), hold: [-0.02, 1.105, 0.285], head: [0.33, -0.03, 0], sink: 0.2 * breath(f) }), "looks at a phone in the right hand and taps it with the left; the phone rides on held (how stays read). From the front the viewer sees its back: for what is on it show the phone with how: show, or stage the shot from behind"],
  show: [(t) => { const u = k(t, 0, 9); return pose({ ...shape({ hr: hand(0.3, [0.5, 0.2, 2.6], [0.4, 1.6, 0]) }, u), R: mixV(REST.R, [-0.15, 1.24, 0.4], u), L: REST.L, hold: mixV(REST.hold, [-0.135, 1.255, 0.432], u), lean: 0.06 * u, head: [0.02, -0.12 * u, 0.05 * u] }); }, `holds a small thing up in front with the right hand so that others see it: a phone, a letter or a photo with how: show, a key${OWN.form === "none" ? "" : ", the product"}; it rides on held`],
  show_both: [(t) => { const u = k(t, 0, 9); return pose({ ...shape(pair(0.5, [-2, 0, -0.4], [0, 1, 0.5]), u), L: mixV(REST.L, [0.17, 1.12, 0.4], u), R: mixV(REST.R, [-0.17, 1.12, 0.4], u), hold: mixV(REST.hold, [0, 1.135, 0.41], u), lean: -0.03 * u, head: [0.02, 0, 0.04 * u] }); }, "holds a photo or a letter up in both hands towards whoever stands in front; it rides on held with how: show"],
  serve: [(_t, f) => pose({ L: [0.105, 1.0, 0.36], R: [-0.105, 1.0, 0.36], ...pair(0.22, [0, 3, 0], [-0.5, 0, 1.2]), hold: [0, 1.024, 0.385], head: [0.1, 0, 0], sink: 0.2 * breath(f) }), "carries a plate on both open hands in front; the plate rides on held"],
  eat: [(t, f, a, who) => { const h = num(a.height, 0.76) / who.s, u = 0.5 - 0.5 * cos(Math.max(0, t) * 0.105), up = [-0.05, 1.37, 0.23] as V3, dn = [-0.13, h + 0.055, 0.42] as V3; return pose({ R: add(mixV(dn, up, u), [0, 0, 0.05 * sin(u * PI)]), L: [0.2, h + 0.03, 0.34], hr: hand(0.8, [0.6, 0, -1.2], [0.4, 0.4, 0]), hl: hand(0.12, [0, -3, 0], [-0.4, 0, 1]), hold: [0, h, 0.42], spoon: 1, lean: 0.1, head: [0.16 - 0.1 * u, 0, 0], sink: 0.1 * breath(f) }); }, "eats with a spoon in the right hand, again and again: from the plate to the mouth, the left hand on the table; args seat as for sit (use seat 0.46 at the table), height: of the table top (0.76). The plate stands on the table 0.42 in front, it does not ride"],
  carry_bag: [(_t, f) => pose({ R: [-0.275, 0.64, 0.05], L: REST.L, hr: hand(1, [1.6, 0, 0]), hold: [-0.275, 0.628, 0.05], side: -0.035, sink: 0.2 * breath(f), free: 0 }), "stands or walks with a bag hanging from the right hand; the bag rides on held"],
  umbrella: [(t, f) => { const u = k(t, 0, 8); return pose({ ...shape({ hr: hand(1, [1.4, 0, 0.4]) }, u), R: mixV(REST.R, [-0.235, 1.1, 0.24], u), L: REST.L, hold: mixV(REST.hold, [-0.235, 1.1, 0.262], u), sink: 0.2 * breath(f) }); }, "holds an umbrella upright in the right hand, over the head; it rides on held"],
  reach: [(t, _f, a, who) => { const u = k(t, 0, sec(a.at, 0.4)), h = Math.max(0.3, Math.min(1.75, num(a.height, 1.03) / who.s)); return pose({ ...shape({ hr: hand(0.35, [0.4, 0, 0.6], [0.3, 0.2, 1]) }, u), R: mixV(REST.R, [-0.1, h, 0.52], u), L: REST.L, lean: 0.12 * u, head: [0.12 * u, -0.08 * u, 0], hold: mixV(REST.hold, [-0.1, h - 0.03, 0.55], u) }); }, "the right hand reaches 0.52 in front of the body for a thing: a door knob, a lamp, a shelf; args height: of that thing (1.03, the knob of the door), at: seconds until the hand is there (0.4)"],
  sit_back: [(_t, f) => pose({ lean: -0.3, L: [0.2, 0.93, 0.28], R: [-0.2, 0.93, 0.28], ...pair(0.2, [0, -3, 0], [-0.3, -0.1, 1]), sink: 0.5 + 0.2 * breath(f), head: [0.26, 0, 0] }), "sits leaned back on the sofa, at ease, hands on the thighs", { seat: 0.46 }],
  sit: [rest, "sits, hands on the knees; the pose draws no seat: use it on a chair of the set or put the kind chair at the same point with the same turn, for all sit poses; the point is the middle of the seat, on the floor. args seat: its height (0.46: every seat of this room, the bed too). The head is 0.25 lower than standing", { seat: 0.46 }],
  sit_hold: [holding, "sits and holds a cup with both hands; args seat as for sit", { seat: 0.46 }],
  sit_drink: [drinking, "sits and drinks; args seat as for sit, for as for drink", { seat: 0.46 }],
  sit_talk: [talking, "sits and talks with moving hands; args seat as for sit", { seat: 0.46 }],
  sit_slump: [slumping, "sits with hanging shoulders and head; args seat as for sit", { seat: 0.46 }],
  doze: [(t, f, a) => ({ ...rest(t, f, a, PEOPLE.woman), sink: 0.8 + 0.5 * breath(f * 0.7), head: [0.3 + 0.04 * sin(f * 0.06), 0, 0.2], shut: 1 }), "has fallen asleep on a chair, head on the chest, eyes closed; args seat as for sit", { seat: 0.46 }],
  sit_ground: [() => pose({ ...KNEES, hip: 0.17, sit: 1, feet: [[0.12, 0, 0.6], [-0.12, 0, 0.6]], ...both(0.13, 0.42, 0.33), lean: 0.05 }), "sits on the ground, knees up, hands on the knees; the head is 0.63 lower"],
  sit_in_bed: [(_t, f) => pose({ ...KNEES, hip: 0.1, sit: 1, lean: 0.02, feet: [[0.09, 0, 0.735], [-0.09, 0, 0.735]], ...both(0.18, 0.25, 0.28), sink: 0.2 * breath(f) }), "sits upright with straight legs flat before the body; the point is under the hips, at the height of what is sat on: a mattress (places bed_sit_front and bed_sit_back, face -1.57, with a blanket over the legs) or the ground. The head is 0.7 lower than standing"],
  lie: [lying, "lies flat on the back; the point is under the middle of the body, at the height it lies on. Not turned, the feet point at the viewer and only soles and legs show: turn it -1.57 (head to the right) or 1.57 (head to the left) for a camera in front. It is then 1.8 wide and 0.5 high: frame it as a place of that size, not by the person or the face"],
  sleep: [(t, f, a, who) => ({ ...lying(t, f, a, who), ...SELF, L: [0.07, 1.02, 0.2 + 0.008 * breath(f)], R: [-0.07, 0.98, 0.2 + 0.008 * breath(f)], sink: 0.4 * breath(f * 0.7), head: [0.16, 0.12, 0.05], shut: 1 }), "lies on the back asleep, hands on the belly, eyes closed; placed, turned and framed as lie"],
};
/** what every pose understands on top: seat puts it on a chair, look turns the head, hand left mirrors it */
const finish = (p: Pose, a: any, who: Look): Pose => { let q = a.hand === "left" ? mirror(p) : p;
  if (a.seat !== undefined && a.seat !== false && q.sit < 0.05 && q.flat < 0.05) { const st = seated(1, num(a.seat, SEAT) / who.s), dy = st.hip! - 0.8, free = q.free, lap = both(0.12, st.hip! + 0.065, 0.28), down = (h: V3): V3 => add(h, [0, dy, 0]);
    q = { ...q, hip: q.hip + dy, sit: 1, feet: st.feet!, hold: down(q.hold), L: mixV(down(q.L), lap.L, free), R: mixV(down(q.R), lap.R, free), hl: mixHand(q.hl, KNEES.hl, free), hr: mixHand(q.hr, KNEES.hr, free), free: 0 }; }
  const look = Math.max(-1, Math.min(1, num(a.look, 0))); return look ? { ...q, head: [q.head[0], q.head[1] + look * 0.7, q.head[2]] } : q; };
const posesOf = (who: Look): Record<string, Move> => Object.fromEntries(Object.entries(POSES).map(([n, [make, note, first]]) => [n, { note, v: (t: number, f: number, args: any) => { const a = { ...(first ?? {}), ...(args ?? {}) }; return finish(make(Math.max(0, t), f, a, who), a, who); } }]));

/** say: the mouth moves as in speech, 0 to 1 */
type Face = Mood & { say: number };
const CALM: Face = { ...MOODS.calm, say: 0 };
const face = (m: Partial<Face>): Face => ({ ...CALM, ...m });
const FACES: NonNullable<Kind["moods"]> = {
  calm: { v: CALM, note: "a quiet, friendly face" }, tender: { v: face(MOODS.tender), note: "a warm smile" }, bliss: { v: face(MOODS.bliss), note: "eyes closed with delight" }, laugh: { v: face(MOODS.laugh), note: "laughs with closed eyes and open mouth" },
  proud: { v: face(MOODS.proud), note: "a broad, pleased smile" }, brave: { v: face(MOODS.brave), note: "smiles although it is hard" }, busy: { v: face(MOODS.busy), note: "at work, no smile" }, stare: { v: face(MOODS.stare), note: "stares in disbelief" },
  shock: { v: face(MOODS.shock), note: "wide eyes, open mouth" }, sad: { v: face(MOODS.sad), note: "half closed eyes, mouth down" }, guilty: { v: face(MOODS.guilty), note: "caught, sorry, looks down" }, awful: { v: face(MOODS.awful), note: "full cheeks and wide eyes: something tastes terrible" },
  angry: { v: face({ slant: -1.2, brow: -0.3, smile: -0.7, mw: 0.8, open: 0.85, blush: 0.4 }), note: "cross brows, tight mouth" }, asleep: { v: face({ open: 0, happy: 0, smile: 0.2, blush: 0.3 }), note: "eyes closed, at rest" },
  look_left: { v: face({ gx: 0.075, wide: 0.2 }), note: "the eyes go to the own left" }, look_right: { v: face({ gx: -0.075, wide: 0.2 }), note: "the eyes go to the own right" },
  talk: { v: face({ say: 1, brow: 0.2 }), note: "speaks calmly, the mouth moves" }, talk_happy: { v: face({ ...MOODS.tender, say: 1, brow: 0.6 }), note: "speaks with a smile" }, talk_sad: { v: face({ ...MOODS.guilty, gy: 0, say: 0.8 }), note: "speaks worried or sorry" }, talk_angry: { v: face({ slant: -1.1, brow: -0.2, smile: -0.5, say: 1 }), note: "speaks crossly" },
};

const SEED: Record<Name, number> = { young_woman: 0, young_man: 1, woman: 2, man: 3, old_woman: 4, old_man: 5 };
/** a person at the origin as the stage wants it: the hands go from body units into the world */
const actOf = (who: Look, o: Who): Act => { const q = full(o.pose), raw: Face = { ...CALM, ...(o.mood ?? {}) }, m = blink(o.f, raw, SEED[who.fig as Name]), say = c01(raw.say);
  const act: Act = { p: [q.aside, q.lift, 0], ry: 0, hip: q.hip, sit: q.sit, lean: q.lean, twist: q.twist, side: q.side, sink: q.sink, head: q.head, feet: q.feet, hl: q.hl.map((n) => n * 100), hr: q.hr.map((n) => n * 100), tie: c01(num(o.set.bun, 1)), bent: 1 - q.flat,
    mood: { ...m, open: m.open * (1 - q.shut), mo: Math.max(m.mo * (1 - q.shut), say * (0.1 + 0.5 * Math.abs(sin(o.f * 0.55) * cos(o.f * 0.21)))) } };
  return { ...act, L: bodyPoint(who, act, q.L), R: bodyPoint(who, act, q.R) }; };
const flatAt = (who: Look, fl: number): V3 => [0, 0.19 * fl * who.s, 0.87 * fl * who.s];
const lapCloth = (who: Look) => paint("board-lap-" + who.id, 256, 256, (x, w, h) => { x.fillStyle = who.top; x.fillRect(0, 0, w, h); x.fillStyle = mixC(who.top, "#FFFFFF", 0.62);
  if (who.pattern === "dots") for (let i = 0; i < 12; i++) for (const [a, b] of [[5, 0], [-5, 0], [0, 5], [0, -5]]) { x.beginPath(); x.arc((i % 3) * 85 + 42 + a, Math.floor(i / 3) * 64 + 32 + b, 3.4, 0, PI * 2); x.fill(); } });
/** the long top over the lap of a woman who sits or squats: one cloth round both thighs, down over the knees */
const Lap: React.FC<{ who: Look; q: Pose }> = ({ who, q }) => { const u = c01(q.sit * 2); if (!who.skirted || u < 0.05) return null;
  const legs = q.feet.map((foot, i) => { const s = i ? -1 : 1, hip: V3 = [s * 0.085, q.hip - 0.02, 0], ankle = add(foot, [0, 0.075, 0]); return new THREE.CatmullRomCurve3([hip, joint(hip, ankle, 0.37, [s * 0.1, 0.1, 1]), ankle].map(vec), false, "centripetal"); });
  return <group position={[q.aside, q.lift, 0]} scale={who.s}><Live id={JSON.stringify([who.fig, q.hip, q.feet, u])} map={lapCloth(who)} rough={0.8} o={0.007} make={() => { const nt = 22, nu = 64, pos: number[] = [], uv: number[] = [], idx: number[] = [];
    for (let j = 0; j <= nt; j++) { const t = (j / nt) * 0.6, c = legs.map((l) => l.getPoint(t)), way = legs[0].getTangent(t).add(legs[1].getTangent(t)); way.x = 0; way.normalize(); const up = way.clone().cross(new THREE.Vector3(1, 0, 0)), r = lerp(0.06, j < 3 ? 0.104 : 0.116 + 0.012 * (j / nt), u);
      for (let i = 0; i <= nu; i++) { const m = i % nu, a = PI * (m < 22 ? m / 22 - 1 : m < 32 ? 0 : m < 54 ? (m - 32) / 22 : 1), q = c[1].clone().lerp(c[0], m < 22 ? 0 : m < 32 ? (m - 22) / 10 : m < 54 ? 1 : 1 - (m - 54) / 10); q.x += sin(a) * r; q.addScaledVector(up, cos(a) * r); pos.push(q.x, q.y, q.z); uv.push((i / nu) * 3, 1 - j / nt); } }
    for (let j = 0; j < nt; j++) for (let i = 0; i < nu; i++) { const a = j * (nu + 1) + i; idx.push(a, a + nu + 1, a + 1, a + 1, a + nu + 1, a + nu + 2); } const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals(); return g; }} /></group>; };
/** the spoon of somebody who eats: from the hand to the plate, and to the mouth when the hand is up */
const Spoon: React.FC<{ who: Look; act: Act }> = ({ who, act }) => { const h = vec(act.R!), mouth = vec(headPoint(who, act, [0, -0.1, 0.2])), u = c01(1 - (mouth.distanceTo(h) - 0.12) / 0.25), way = mouth.clone().sub(h).normalize().multiplyScalar(u).add(new THREE.Vector3(0.8, -0.55, 0).multiplyScalar(1 - u)).normalize(), end = h.clone().addScaledVector(way, 0.14);
  return <><Rope pts={[arr(h.clone().addScaledVector(way, -0.03)), arr(h), arr(end)]} r={[0.009, 0.009, 0.009]} n={8} c="#C9CED3" o={0.003} /><M g={SPH} c="#B8C0C8" s={[0.036, 0.016, 0.03]} p={arr(end)} o={0.004} metal={0.4} rough={0.3} />{u > 0.2 && u < 0.97 && <M g={SPH} c="#FFF7E3" s={[0.02, 0.013, 0.016]} p={add(arr(end), [0, 0.012, 0])} o={0.002} />}</>; };
const Human: React.FC<{ who: Look; o: Who }> = ({ who, o }) => { const q = full(o.pose), fl = q.flat, act = actOf(who, o); return <Put o={o}><group position={flatAt(who, fl)} rotation={[(-PI / 2) * fl, 0, 0]}><Person who={who} a={act} /><Lap who={who} q={q} />{q.spoon > 0.5 && <Spoon who={who} act={act} />}</group></Put>; };
/** a point next to a person at the origin, in the world */
const out = (who: Look, o: Who, q: V3): V3 => { const fl = full(o.pose).flat, n = o.s || 1; return arr(vec(q).applyEuler(new THREE.Euler((-PI / 2) * fl, 0, 0)).add(vec(flatAt(who, fl))).multiplyScalar(n).applyEuler(new THREE.Euler(o.r[0], o.ry + o.r[1], o.r[2])).add(vec(o.p))); };
const pointsOf = (row: Look): NonNullable<Kind["points"]> => { return {
  held: { v: (o) => out(row, o, bodyPoint(row, actOf(row, o), full(o.pose).hold)), note: "the thing that is held, in every pose that holds something: hold, offer, take, drink, pick_up, put_down, read, look_phone, phone_ear, show, show_both, serve, carry_bag, umbrella. It lies in the hands and moves with them. In a pose with empty hands it hangs in the right hand" },
  hands: { v: (o) => out(row, o, bodyPoint(row, actOf(row, o), full(o.pose).hold)), note: "the same point as held" },
  right_hand: { v: (o) => out(row, o, actOf(row, o).R!), note: "the middle of the right hand" }, left_hand: { v: (o) => out(row, o, actOf(row, o).L!), note: "the middle of the left hand" },
  back: { v: (o) => { const q = full(o.pose), s = row.s; return out(row, o, add([0, (q.hip + q.lift / s) * s, 0], times(arr(vec([0, 0.24, -0.18]).applyEuler(new THREE.Euler(q.lean + 0.16 * row.stoop, q.twist, q.side, "YXZ"))), s))); }, note: "on the back, between the shoulders" },
  head: { v: (o) => out(row, o, headPoint(row, actOf(row, o), [0, 0.232, 0])), note: "on top of the head" }, mouth: { v: (o) => out(row, o, headPoint(row, actOf(row, o), [0, -0.1, 0.19])), note: "at the lips" },
  lap: { v: (o) => { const q = full(o.pose), s = row.s; return out(row, o, [0, (q.hip + 0.07) * s, 0.22 * s]); }, note: "on the lap of someone who sits" },
}; };
/** a gait laid over a pose: busy hands stay where they are, free arms swing */
const gait = (speed: number, amp: number, lean: number, nod: number, sink: number, arm: [number, number]) => (p0: any, f: number): Pose => { const p = full(p0), w = walk(f * speed, amp), dy = 0.8 - p.hip, busy = (h: V3): V3 => add(h, [0, dy, 0]);
  const swing = (i: 1 | -1): V3 => { const q = -i * w.swing; return [i * 0.25, arm[0] + 0.1 * Math.max(0, q), 0.08 + arm[1] * q]; };
  return { ...p, hold: busy(p.hold), hip: 0.8 + w.bob, sit: 0, flat: 0, feet: w.feet, lean: p.lean + lean, sink: p.sink + sink, head: [p.head[0] + nod, p.head[1], p.head[2]], L: mixV(busy(p.L), swing(1), p.free), R: mixV(busy(p.R), swing(-1), p.free) }; };
const GAITS: NonNullable<Kind["gaits"]> = {
  walk: { v: gait(0.042, 1, 0.03, 0, 0, [0.71, 0.22]), note: "a normal walk, about 1.3 metres a second" }, run: { v: gait(0.1, 1.35, 0.2, -0.1, 0, [0.96, 0.27]), note: "a hurried run, about 3 metres a second" },
  trudge: { v: gait(0.021, 0.62, 0.17, 0.24, 1.2, [0.64, 0.08]), note: "a slow, tired walk, about 0.6 metres a second" }, sneak: { v: gait(0.024, 0.8, 0.26, -0.12, -0.6, [0.92, 0.08]), note: "on quiet feet, bent forward, about 0.7 metres a second" },
};
const ASKS = " Faces +z, the point is between the feet. Every standing pose also takes the args seat: 0.46 (does it sitting: every seat of this room is that high), look (-1 head to the own right, 1 to the own left) and hand: left (mirrors it).";
const WEAR = { skin: "another natural skin colour, #RRGGBB", top: "another colour of the clothes, #RRGGBB, the same for the whole film", legs: "another colour of the trousers", hair: "another hair colour", glasses: "true or false", pyjamas: "true: striped night clothes, for a film that plays at night (give it from the start)" };
/** nobody lies in bed with glasses on, unless the list says so */
const wearing = (row: Look, o: Who): Look => dressed(row, num(o.pose?.flat, 0) > 0.5 && o.set.glasses === undefined ? { ...o.set, glasses: false } : o.set);
const person = (name: Name, note: string, more: Record<string, string> = {}): Kind => { const row = PEOPLE[name], s = row.s; return { note: note + ", " + (1.73 * s).toFixed(2) + " tall." + (name === "young_woman" ? ASKS : " Placed and used as young_woman"), box: [0.68 * s, 1.74 * s], face: { c: [0, (1.5 - 0.05 * row.stoop) * s, (0.1 + 0.12 * row.stoop) * s], w: 0.4 * s, h: 0.45 * s },
  set: { ...WEAR, ...more }, draw: (o) => <Human who={wearing(row, o)} o={o} />, poses: posesOf(row), moods: FACES, gaits: GAITS, points: pointsOf(row) }; };

// ================================================================ the things
const Put: React.FC<{ o: Who; children: React.ReactNode }> = ({ o, children }) => <group position={o.p} rotation={[o.r[0], o.ry + o.r[1], o.r[2]]} scale={o.s}>{children}</group>;
const hex = (x: any, d?: string): string | undefined => (typeof x === "string" && /^#[0-9a-fA-F]{6}$/.test(x) ? x : d);
const of = (x: any, list: string[], d: string): string => (list.includes(x) ? x : d);
const HOWS = "read: its face to the one who holds it; show: its face to whoever stands in front";
/** a thing: its note, its box, how it is drawn, its settings */
const thing = (note: string, box: Kind["box"], draw: (o: Who, q: Record<string, any>) => React.ReactNode, set?: Record<string, string>, more: Partial<Kind> = {}): Kind => ({ note, box, set, draw: (o) => <Put o={o}>{draw(o, o.set ?? {})}</Put>, ...more });

/** nobody stands like a statue: the weight goes slowly from one foot to the other and the head drifts, everyone in an own time. Breath and blinks are in the poses already, and the hands stay where the pose has them */
const life: Board["life"] = (f, seed) => { const t = f + seed * 97, slow = 1 + 0.13 * (seed % 4), a = sin((t * slow) / 31), b = sin((t * slow) / 19 + seed), c = sin((t * slow) / 47 + 2 * seed);
  return { side: 0.022 * c, twist: 0.03 * a, head: [0.02 * b, 0.055 * (0.7 * a + 0.3 * b), 0.022 * c - 0.012 * b] }; };

// ================================================================ the places, each by day and by night
const on = (a: V3, x: number, y: number, z: number): V3 => [a[0] + x, a[1] + y, a[2] + z];
/** name: [point, what is there and how to use it, the camera that was tried there] */
const SPOTS: Record<string, [V3, string]> = {
  middle: [[-0.2, 0, 0.75], "BY DAY, like every place whose name does not begin with night_. The open floor in the middle, on the rug: room for two or three people side by side"],
  left: [[-2.6, 0, 0.9], "open floor on the left, before the table"], right: [[2.4, 0, 0.9], "open floor on the right, before the door and the bed"],
  chair_left: [on(AT.table, -0.93, 0, 0), "the left chair at the table: sit here with face 1.57 (looks to the right, at the one opposite)"],
  chair_right: [on(AT.table, 0.93, 0, 0), "the right chair at the table: sit here with face -1.57 (looks to the left, at the one opposite)"],
  chair_back: [on(AT.table, 0, 0, -0.72), "the chair behind the table under the window: sit here with face 0, looks at the viewer over the table: the best place for one person who eats, reads or thinks"],
  table_top: [on(AT.table, 0, TOP, 0.05), "on the middle of the table"], table_top_back: [on(AT.table, 0, TOP, -0.26), "on the table right before the chair at the back, for that person's plate or cup"],
  table_top_left: [on(AT.table, -0.42, TOP, 0), "on the table before the left chair"], table_top_right: [on(AT.table, 0.42, TOP, 0), "on the table before the right chair"], table_front: [on(AT.table, 0, 0, 0.95), "standing before the table, hides it"],
  sofa_left: [on(AT.sofa, -0.39, 0, 0.06), "the left seat of the sofa: sit, sit_back or any pose with seat 0.46, face 0"], sofa_right: [on(AT.sofa, 0.39, 0, 0.06), "the right seat of the sofa. Two people here: turn them 0.35 towards each other"],
  side_table: [on(AT.side, 0, 0.52, 0), `on the small round table left of the sofa: a cup${OWN.form === "none" ? "" : ", the product"}, a photo that stands`],
  sofa_front: [on(AT.sofa, 0, 0, 1.0), "standing before the sofa"],
  wall_sign: [on(AT.sofa, 0, 1.78, -0.7), "on the wall above the sofa: the place of the kind sign, not turned. Whoever stands before the sofa hides it"],
  doorway: [AT.door, "the doorway in the back wall: the place of the kind door, not turned. Without it the room draws a shut door by itself"],
  door_front: [on(AT.door, 0.27, 0, 0.58), "in the room, before the door: turned 3.14 the right hand is on the knob with the pose reach, seen from right"], door_way: [on(AT.door, 0, 0, 0.02), "in the open doorway, looks into the room with face 0: someone comes home. Needs the kind door with open 1"], door_out: [on(AT.door, 0, 0, -0.7), "outside, behind the doorway: somebody waits or goes"],
  door_side: [on(AT.door, -0.95, 0, 0.8), "in the room, left of the door: for the one who greets, face 1.2"],
  bed_front: [on(AT.bed, 0.12, SEAT, 0.37), "on the bed, the side near the viewer: for lie and sleep with face -1.57, the head on the pillow at the right. Tried: \"see\": [{\"at\": [3.86, 0.6, -0.93], \"w\": 2.2, \"h\": 1}], \"from\": [0, 0.95, 1] (by night 303.86), and the face from high"], bed_back: [on(AT.bed, 0.12, SEAT, -0.37), "on the bed, the far side: for lie and sleep beside the other, face -1.57"],
  bed_sit_front: [on(AT.bed, 0.44, SEAT, 0.37), "sitting up in bed on the near side: for sit_in_bed, face -1.57 (looks to the left)"], bed_sit_back: [on(AT.bed, 0.44, SEAT, -0.37), "sitting up in bed on the far side, face -1.57"],
  bed_edge: [on(AT.bed, -0.35, 0, 0.52), "the long edge of the bed: sit here with face 0, looks at the viewer: for somebody who cannot sleep"], bed_cover: [on(AT.bed, 0, SEAT + 0.012, 0), "the middle of the bed's top: the place of the kind blanket, not turned"],
  bedside: [on(AT.night, -0.12, 0.48, 0.02), "on the small cupboard behind the pillow, beside its lamp"], window: [on(AT.window, 0.62, -AT.window[1], 0.5), "standing behind the table at the window: with face -2.6 somebody looks out"],
};
const places = Object.fromEntries(([["", 0, ""], ["night_", NIGHT, "by night, "]] as [string, number, string][]).flatMap(([pre, x, word]) => Object.entries(SPOTS).map(([n, [p, note]]) => [pre + n, { p: on(p, x, 0, 0), note: pre ? word + "as " + n : note }])));

const NAME = (OWN.name + " " + OWN.word).trim(), GOODS = OWN.form !== "none";
export const BOARD: Board = {
  World, Label, life, places,
  kinds: {
    young_woman: person("young_woman", "a grown woman of about thirty, long black hair, a plain top and jeans (daughter, wife, flatmate, colleague, neighbour)"),
    young_man: person("young_man", "a grown man of about thirty, short black hair and a short beard, a cream jumper (son, husband, flatmate, colleague)"),
    woman: person("woman", "a woman of about fifty, hair in a bun with first grey, glasses, a long dark red top (mother, aunty, boss, neighbour)", { bun: "1 hair in a bun, 0 loose, as after sleep (1)" }),
    man: person("man", "a man of about fifty, a moustache and a belly, a striped shirt (father, uncle, boss, landlord)"),
    old_woman: person("old_woman", "a woman past seventy, bent a little, white hair, glasses and a knitted waistcoat (grandmother, nani, dadi)"),
    old_man: person("old_man", "a man past seventy, bent, bald with white hair round the head, a white moustache, a brown waistcoat (grandfather, nana, dada)"),
    cup: thing("a cup, 0.11 high (also: mug, tea, chai, coffee); rides on held with hold, offer, take, drink", [0.2, 0.12], (o, q) => { const amt = c01(num(q.steam, 0.4)), fill = c01(num(q.fill, 1)); return <><Cup c={hex(q.color, "#F3EEE2")} fill={fill} tilt={num(q.tilt, 0)} turn={num(q.handle, -1.2)} />{fill > 0.05 && <Steam p={[0, 0.1, 0]} f={o.f} amt={amt} />}</>; },
      { color: "#RRGGBB (cream)", fill: "0 empty to 1 full (1)", steam: "0 cold to 1 very hot (0.4)", tilt: "how far it is tipped to the one who drinks, 0 to 0.45: 0.35 while it is at the lips (0)", handle: "where the handle points, radians: 0 right, -1.57 front (-1.2)" }),
    phone: thing("a phone, 0.17 high (also: mobile, call, message); the point is where the palm has it. Lying on a table: give it the turn [-1.4, 0, 0] and how: show", [0.12, 0.2, 0.03], (_o, q) => <Phone how={of(q.how, ["read", "show", "ear", "ear_left"], "read") as How} screen={of(q.screen, SCREENS, "home")} c={hex(q.color)} />, { how: HOWS + "; ear: at the right ear, for phone_ear; ear_left: with hand: left (read)", screen: SCREENS.join(", ") + " (home)", color: "#RRGGBB (cream)" }),
    plate: thing("a plate with food, 0.25 across (also: dinner, lunch, meal, khana, thali); rides on held with serve, or stands on the table", [0.27, 0.1], (o, q) => { const food = of(q.food, FOODS, "rice"); return <><Plate food={food} left={num(q.left, 1)} />{num(q.steam, 0) > 0 && <Steam p={[0, 0.05, 0]} f={o.f} amt={c01(num(q.steam, 0))} h={0.34} />}</>; }, { food: FOODS.join(", ") + " (rice)", left: "how much is still there, 1 to 0 (1)", steam: "0 to 1: hot food (0)" }),
    bag: thing("a bag that hangs from a hand; the point is the top of its handle, its foot 0.5 below: on the floor give it at with y 0.5 (also: shopping, luggage, suitcase, tiffin)", [0.46, 0.5, -0.25], (_o, q) => <Bag sort={of(q.sort, ["paper", "travel", "hand"], "paper")} c={hex(q.color)} />, { sort: "paper: shopping; travel: a small suitcase; hand: a handbag (paper)", color: "#RRGGBB" }),
    key: thing("a door key, 0.19 long (also: chabi, home, new flat); rides on held with show", [0.14, 0.24, 0.06], (_o, q) => <Key c={hex(q.color)} />, { color: "#RRGGBB (brass)" }),
    letter: thing("a sheet of paper with handwriting nobody can read, 0.21 by 0.28 (also: note, bill, result, invitation, chitthi); rides on held with read or show_both", [0.24, 0.32, 0.06], (_o, q) => <Letter how={of(q.how, ["read", "show"], "read") as How} mark={of(q.mark, ["heart", "stamp"], "")} />, { how: HOWS + " (read)", mark: "heart or stamp: drawn at its lower corner (none)" }),
    photo: thing("a photo in a wooden frame, 0.32 wide (also: picture, memory, frame, tasveer); rides on held with read or show_both, or stands: its point is 0.06 above its foot", [0.36, 0.3, 0.07], (_o, q) => <Frame how={of(q.how, ["read", "show"], "show") as How} of={of(q.of, PICTURES, "couple")} />, { how: HOWS + " (show)", of: PICTURES.join(", ") + " (couple): who is on it; sea is a holiday" }),
    umbrella: thing("an umbrella held upright, 1.15 across when open (also: rain, chhata); the point is where the fist has it, its end 0.15 below; rides on held with the pose umbrella", [1.16, 1.2, 0.42], (_o, q) => <Umbrella open={num(q.open, 1)} c={hex(q.color)} />, { open: "0 shut to 1 open (1)", color: "#RRGGBB (the brand's colour)" }),
    ...(GOODS ? { product: thing(`the brand's own product, a ${OWN.form} with the name on it, about 0.2 high; its point is the middle of its foot. It rides on held with hold, offer and take, or stands on table_top or side_table`, [0.15, 0.25], (_o, q) => <Product form={OWN.form} text={String(q.text ?? OWN.name)} />, { text: `the name on it (${OWN.name})` }, { words: true, brand: true }) } : {}),
    sign: thing("a wooden sign with the brand's name, 1.5 wide, 0.46 high, faces +z; the point is its middle. Hang it at wall_sign", [1.52, 0.48, 0], (_o, q) => <Sign text={String(q.text ?? NAME)} />, { text: `the words on it (${NAME})` }, { words: true, brand: !GOODS }),
    door: thing("the leaf of the door, 0.95 by 2.1 (also: darwaza, somebody comes or leaves); put it at the place doorway, not turned. It swings away from the viewer", [1, 2.1], (_o, q) => <Door open={num(q.open, 0)} />, { open: "0 shut to 1 wide open; give it a len of 0.5 (0)" }),
    blanket: thing("the blanket of the bed, spread over whoever lies or sits in it; put it at the place bed_cover, not turned, for every scene in the bed", [2.1, 0.5, 0.1], (o, q) => <Blanket who={of(q.over, ["front", "back", "both", "none"], "front")} sitting={q.sitting === "front" || q.sitting === "back" ? q.sitting : !!q.sitting} f={o.f} />, { over: "front, back, both or none: who is under it (front)", sitting: "true: who is under it sits up, only the legs are covered; back: only the one at the back sits and the front one lies (the other way round the sitter hides the sleeper); front (false)" }),
    lamp: thing("a small lamp, 0.42 high, its foot on the point (also: light, batti)", [0.28, 0.43], (_o, q) => <Lamp on={q.on !== false} />, { on: "true or false: it shines (true)" }),
    room_lamps: { ...thing("the switch of the room's own two lamps, for the night: off leaves only the moon. Not seen, place it anywhere. A lamp you add lights nothing: switch both", [0.1, 0.1], () => null, { lamps: "1 on, 0 off (1)" }), room: true },
    chair: thing("a wooden chair, 0.94 high, seat at 0.46, the sitter faces +z", [0.5, 0.96], (_o, q) => <Chair c={hex(q.color)} />, { color: "the cushion, #RRGGBB" }),
    table: thing("a wooden table, 1.3 wide, 0.8 deep, its top at 0.74", [1.32, 0.75], () => <Table />),
    plant: thing("a plant with big leaves in a pot, 1.1 high", [0.7, 1.15], () => <Plant />),
    clock: thing("a round wall clock, 0.4 across, faces +z; the point is its middle (also: time, late)", [0.42, 0.42, 0], (o) => <Clock f={o.f} />),
  },
  fx: {
    puff: { note: "a soft burst of dust, 0.6 seconds", v: ({ f, at, p, s }) => { const t = f - at; if (t < 0 || t > 18) return null; const u = k(t, 0, 18, 0, 1, (n) => 1 - (1 - n) ** 2);
      return <>{Array.from({ length: 10 }, (_, i) => { const a = (i / 10) * PI * 2 + rnd(i), r = (0.08 + 0.42 * u * (0.7 + 0.5 * rnd(i + 5))) * s, w = (0.16 + 0.3 * u) * s; return <Mist key={i} p={add(p, [sin(a) * r, (0.06 + 0.24 * u * rnd(i + 9)) * s, cos(a) * r])} s={[w, w]} a={0.75 * (1 - t / 18)} c="#F4E4CB" />; })}</>; } },
    sparkle: { note: "warm sparks that light up and go out round a point, 0.9 seconds: joy, a good idea", v: ({ f, at, p, s }) => { const t = f - at; if (t < 0 || t > 27) return null;
      return <>{Array.from({ length: 10 }, (_, i) => { const a = i * 2.4, r = (0.16 + 0.2 * rnd(i)) * (0.7 + 0.5 * (t / 27)) * s, on = bump(t, i, 16), q = add(p, [sin(a) * r, cos(a * 1.3) * r, cos(a) * r * 0.5]); return on < 0.02 ? null : <React.Fragment key={i}><Glow p={q} s={0.2 * on * s} c="#FFC95A" a={0.9} /><M g={SPH} c="#FFF3C4" s={0.013 * on * s} p={q} o={0} flat shadow={false} /></React.Fragment>; })}</>; } },
    hearts: { note: "small hearts that rise from a point, 1.3 seconds: love, a message that lands", v: ({ f, at, p, s }) => { const t = f - at; if (t < 0 || t > 39) return null;
      return <>{Array.from({ length: 6 }, (_, i) => { const u = c01((t - i * 3) / 24), z = 0.045 * bump(t, i * 3, 24) * s; return z < 0.002 ? null : <group key={i} position={add(p, [(sin(i * 2.4) * 0.17 + 0.03 * sin(t * 0.3 + i)) * s, (0.05 + 0.5 * u) * s, cos(i * 2.4) * 0.05 * s])} scale={z}>{[-1, 1].map((n) => <M key={n} g={SPH} c="#F0486B" s={[0.62, 0.95, 0.5]} p={[n * 0.36, 0.1, 0]} r={[0, 0, n * -0.72]} o={0.003} rough={0.3} />)}</group>; })}</>; } },
    confetti: { note: "bright paper bits that burst up and fall round a point, 1.8 seconds: a party, a win", v: ({ f, at, p, s }) => { const t = (f - at) / 30; if (t < 0 || t > 1.8) return null;
      return <>{Array.from({ length: 34 }, (_, i) => { const a = i * 2.4, r = (0.35 + 0.7 * rnd(i)) * (1 - Math.exp(-2.2 * t)), y = (2.4 + 1.4 * rnd(i + 3)) * (1 - Math.exp(-2.6 * t)) / 2.6 - 0.85 * t * t; return <M key={i} g={BOX} c={["#F25C54", "#F7B538", "#4CB963", "#3A86FF", "#FF7FB0"][i % 5]} s={[0.034 * s, 0.003, 0.022 * s]} p={add(p, [sin(a) * r * s, Math.max(-p[1] + 0.01, y * s), cos(a) * r * s * 0.6])} r={[t * 9 + i, i, t * 7]} o={0} shadow={false} />; })}</>; } },
  },
};
