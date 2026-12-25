import * as THREE from "three";
import { V3, add, mixV } from "./core";

/** A tested body to start a new setting from: where its joints are and how it moves. How a person looks (shape, face, clothes) stays the setting's own work.
 *  Its own space: feet at y = 0, it faces +z, its left hand is at +x, 1.7 high. Every move is a pure function of the frame. Hands and ankles are given as places, elbows and knees follow.
 *  All names begin with "body", so they never meet the names of a setting or of a brand. */
const PI = Math.PI, clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x)), ease = (t: number) => { const x = clamp(t); return x * x * (3 - 2 * x); };

/** hip = shift of the hips; lean = forward, twist, sideways; hl hr = hands; fl fr = ankles; look = head [to its left, up] */
export type BodyPose = { hip: V3; lean: V3; hl: V3; hr: V3; fl: V3; fr: V3; look: [number, number] };
/** where somebody stands: place, turn about y, size */
export type BodyAt = { p: V3; ry: number; s?: number };
/** standing at ease */
export const bodyStand: BodyPose = { hip: [0, 0, 0], lean: [0, 0, 0], hl: [0.36, 0.8, 0.1], hr: [-0.36, 0.8, 0.1], fl: [0.12, 0.08, 0], fr: [-0.12, 0.08, 0], look: [0, 0] };
/** seated on something 0.45 high, the feet in front */
export const bodySit: BodyPose = { ...bodyStand, hip: [0, -0.3, 0], hl: [0.2, 0.72, 0.36], hr: [-0.2, 0.72, 0.36], fl: [0.14, 0.08, 0.4], fr: [-0.14, 0.08, 0.4] };

/** a place in somebody's own space, given in the world */
export const bodyToWorld = (o: BodyAt, q: V3): V3 => { const s = o.s ?? 1, c = Math.cos(o.ry), n = Math.sin(o.ry); return [o.p[0] + s * (q[0] * c + q[2] * n), o.p[1] + s * q[1], o.p[2] + s * (-q[0] * n + q[2] * c)]; };
/** a place in the world, given in somebody's own space */
export const bodyToLocal = (o: BodyAt, w: V3): V3 => { const s = o.s ?? 1, c = Math.cos(o.ry), n = Math.sin(o.ry), x = (w[0] - o.p[0]) / s, z = (w[2] - o.p[2]) / s; return [x * c - z * n, (w[1] - o.p[1]) / s, x * n + z * c]; };

/** two bones between a and b, bent towards hint: [the joint between them, the end they can reach]. The bones never stretch */
export const bodyBend = (a: V3, b: V3, l1: number, l2: number, hint: V3): [V3, V3] => {
  const A = new THREE.Vector3(...a), D = new THREE.Vector3(...b).sub(A), d = clamp(D.length(), Math.abs(l1 - l2) + 0.02, l1 + l2 - 0.002); if (D.length() < 1e-4) D.set(0, -1, 0); D.normalize();
  const x = (l1 * l1 - l2 * l2 + d * d) / (2 * d), h = Math.sqrt(Math.max(0, l1 * l1 - x * x)), N = new THREE.Vector3(...hint); N.addScaledVector(D, -N.dot(D)); if (N.length() < 1e-4) N.set(1, 0, 0); N.normalize();
  return [A.clone().addScaledVector(D, x).addScaledVector(N, h).toArray() as V3, A.clone().addScaledVector(D, d).toArray() as V3];
};
/** every joint of a pose, in its own space: hips, neck, head (its middle), shoulders sl sr, elbows el er, hands hl hr, knees kl kr, ankles fl fr. Draw limbs between them */
export const bodyJoints = (q: BodyPose) => {
  const hips = add([0, 0.84, 0], q.hip), turn = new THREE.Euler(q.lean[0], q.lean[1], q.lean[2], "YXZ"), on = (v: V3): V3 => add(hips, new THREE.Vector3(...v).applyEuler(turn).toArray() as V3);
  const sl = on([0.195, 0.465, 0]), sr = on([-0.195, 0.465, 0]), [el, hl] = bodyBend(sl, q.hl, 0.31, 0.31, [0.7, -0.7, -0.5]), [er, hr] = bodyBend(sr, q.hr, 0.31, 0.31, [-0.7, -0.7, -0.5]);
  const [kl, fl] = bodyBend(add(hips, [0.095, 0, 0]), q.fl, 0.4, 0.42, [0.1, -0.3, 1]), [kr, fr] = bodyBend(add(hips, [-0.095, 0, 0]), q.fr, 0.4, 0.42, [-0.1, -0.3, 1]);
  return { hips, neck: on([0, 0.54, 0]), head: on([0, 0.76, 0.015]), sl, sr, el, er, hl, hr, kl, kr, fl, fr };
};

/** one step cycle in T frames, on the spot: move its place forward by bodyStride for each T frames and no foot slides */
export const bodyStride = 0.72;
export const bodyWalk = (f: number, T = 28): BodyPose => {
  const foot = (u: number): [number, number] => { const t = ((u % 1) + 1) % 1; return t < 0.5 ? [bodyStride / 4 - bodyStride * t, 0.08] : [-bodyStride / 4 + bodyStride * (t - 0.5), 0.08 + 0.1 * Math.sin((t - 0.5) * 2 * PI)]; };
  const l = foot(f / T), r = foot(f / T + 0.5), swing = l[0] * 0.9;
  return { ...bodyStand, hip: [0, -0.035 + 0.02 * Math.cos((f / T) * 4 * PI), 0], lean: [0.05, 0, 0], hl: [0.33, 0.82, 0.08 - swing], hr: [-0.33, 0.82, 0.08 + swing], fl: [0.1, l[1], l[0]], fr: [-0.1, r[1], r[0]] };
};
/** both hands on the sides of a thing: at = its middle in the person's own space, half = half its width */
export const bodyHold = (q: BodyPose, at: V3, half = 0.14, t = 1): BodyPose => ({ ...q, hl: mixV(q.hl, add(at, [half, 0, 0]), ease(t)), hr: mixV(q.hr, add(at, [-half, 0, 0]), ease(t)) });
/** one hand goes to a place given in the world */
export const bodyReach = (o: BodyAt, q: BodyPose, side: "hl" | "hr", w: V3, t = 1): BodyPose => ({ ...q, [side]: mixV(q[side], bodyToLocal(o, w), ease(t)) });
/** a fright at frame `at`: a small dip first, then up and back with both hands */
export const bodyStartle = (q: BodyPose, f: number, at: number): BodyPose => { const dip = Math.sin(PI * clamp((f - at) / 4)), t = ease((f - at - 2) / 5), back = 1 - 0.5 * ease((f - at - 16) / 14), a = t * back; return { ...q, hip: add(q.hip, [0, -0.05 * dip, -0.05 * a]), lean: [q.lean[0] - 0.16 * a, q.lean[1], q.lean[2]], hl: mixV(q.hl, [0.42, 1.4, 0.26], a), hr: mixV(q.hr, [-0.42, 1.4, 0.26], a) }; };
/** a jump at frame `at`: knees bend, up, and a soft landing. h = how high */
export const bodyJump = (q: BodyPose, f: number, at: number, h = 0.35, len = 14): BodyPose => {
  const t = f - at, crouch = -0.14 * (Math.sin(PI * clamp(t / 6)) + Math.sin(PI * clamp((t - 4 - len) / 8))), y = h * Math.sin(PI * clamp((t - 4) / len)), up: V3 = [0, y, 0];
  return { ...q, hip: add(q.hip, [0, y + crouch, 0]), hl: add(q.hl, [0, y * 1.5 + crouch, 0]), hr: add(q.hr, [0, y * 1.5 + crouch, 0]), fl: add(q.fl, up), fr: add(q.fr, up) };
};
/** breath, laid over any pose: the chest, the hands with it. who = a number for each person, so two never breathe together */
export const bodyBreath = (q: BodyPose, f: number, who = 0): BodyPose => { const b = Math.sin((f / 96) * 2 * PI + who * 1.7), up: V3 = [0, 0.008 * b, 0]; return { ...q, lean: [q.lean[0] - 0.012 * b, q.lean[1], q.lean[2] + 0.01 * Math.sin((f / 170) * 2 * PI + who)], hl: add(q.hl, up), hr: add(q.hr, up) }; };
/** how far the lids are closed, 0 to 1, a blink every three seconds or so */
export const bodyBlink = (f: number, who = 0): number => { const n = 78 + ((who * 23) % 31), t = (((f + who * 41) % n) + n) % n; return t < 6 ? Math.sin((PI * t) / 6) : 0; };
