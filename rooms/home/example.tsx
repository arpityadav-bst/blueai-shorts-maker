import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { Cam, V3, add, k, lerp, mixV } from "./core";
import { FontGate } from "./text";
import { AT, Act, Cup, Home, MOODS, OWN, PEOPLE, Person, Product, SEAT, Sign, Steam, TOP, World, blink, bodyPoint, breath, hold, lips, moods, move, seated } from "./stage";

/** Tea: the young woman sits alone at the table with a cup, lonely; the older man walks in from the sofa and sits down with her; both smile. No words: it only shows how the parts of this room are used in a coded film. */
const T = { comes: 60, sits: 130, end: 210 };
const SHE = PEOPLE.young_woman, HE = PEOPLE.man, TABLE = AT.table;
const HERS: V3 = add(TABLE, [-0.88, 0, 0]), HIS: V3 = add(TABLE, [0.88, 0, 0]);

/** the cup is lifted to her lips once, and stands between her hands otherwise */
const her = (f: number) => {
  const base: Act = { p: add(HERS, [0.06, 0, 0]), ry: Math.PI / 2, ...seated(1, SEAT / SHE.s), sink: 0.2 * breath(f), head: [k(f, T.comes + 20, T.comes + 32, 0.25, 0), 0, 0], mood: blink(f, moods(f, [[0, MOODS.sad], [T.comes + 20, MOODS.shock], [T.sits, MOODS.tender]])) };
  const rest = add(bodyPoint(SHE, base, [0, 0.93, 0.36]), [0, 0, 0]), up = k(f, 18, 30) * k(f, 44, 56, 1, 0), tilt = 0.45 * up, cup = mixV(rest, lips(SHE, base, 0.45), up), q = hold(cup, base.ry, tilt);
  return { act: { ...base, L: q.L, R: q.R } as Act, cup, tilt, ry: base.ry }; };
const him = (f: number): Act => {
  const sit = k(f, T.sits - 14, T.sits), p = f < T.comes ? AT.sofa : move(f, T.comes, T.sits - 14, [-1.2, 0, -0.6], add(HIS, [-0.06, 0, 0])), rest: Act = { p, ry: -Math.PI / 2, ...seated(sit, SEAT / HE.s), sink: 0.2 * breath(f + 40), mood: blink(f, moods(f, [[0, MOODS.calm], [T.sits, MOODS.bliss]]), 3) };
  return { ...rest, L: bodyPoint(HE, rest, [0.14, lerp(0.67, 0.62, sit), lerp(0.05, 0.27, sit)]), R: bodyPoint(HE, rest, [-0.14, lerp(0.67, 0.62, sit), lerp(0.05, 0.27, sit)]) }; };

export const camAt = (f: number): Cam => f < T.comes ? { pos: [-3.7, 1.55, k(f, 0, T.comes, 3.6, 3.3)], at: [-4.1, 1.0, -1.05], fov: 40 } : { pos: [-3.3, 1.9, k(f, T.comes, T.end, 4.4, 4.2)], at: [-3.1, 0.95, -1.05], fov: 50 };

const Scene: React.FC = () => { const f = useCurrentFrame(), a = her(f);
  return <AbsoluteFill><FontGate><World cam={camAt(f)} night={false}><Home night={false} f={f} />
    <group position={[AT.sofa[0], 1.85, -2.62]}><Sign text={OWN.name} /></group>{OWN.form !== "none" && <group position={add(TABLE, [0, TOP, -0.1])}><Product /></group>}
    <Person who={SHE} a={a.act} /><group position={a.cup} rotation={[0, a.ry, 0]}><Cup tilt={a.tilt} /></group><Steam p={add(a.cup, [0, 0.12, 0])} f={f} amt={0.5} />
    {f >= T.comes && <Person who={HE} a={him(f)} />}
  </World></FontGate></AbsoluteFill>; };
export default Scene;
