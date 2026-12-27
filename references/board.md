# The board of a stage

A stage (`stage.tsx`) holds the cast, the props, the set and the moves of one format. A board (`board.tsx`) is the list of what that stage can do, in the one shape the shot list player understands. Once a stage has a board, a film of that format is no longer coded: a writer sends a short shot list and `player.tsx` draws it.

You write `board.tsx`. It has one export: `BOARD`, of type `Board` from `./player`. Read `player.tsx` first: the types `Board`, `Kind`, `Who` and `Move` at its top are the contract. Then read `stage.tsx` and `EXAMPLE.tsx` (a finished film on this stage, to see how its parts are really used), and `PARTS.md` for the brand's other parts.

## What goes in

```tsx
import React from "react";
import type { Board, Who } from "./player";
import { ... } from "./stage";

export const BOARD: Board = {
  World: ({ cam, at, children }) => <World cam={cam} at={at}>{children}</World>,
  Label,
  places: { grove: { p: [0, 0, 0], note: "the clearing between the pines" } },
  kinds: { ... },
  fx: { puff: { v: ({ f, at, p, s }) => <Puff f={f} at={at} p={p} s={s} />, note: "a burst of dust" } },
};
```

- **World**: sky, light, ground and the camera rig. It gets the camera and the place being looked at.
- **Label**: flat words in the world, `s = [width, height]`.
- **places**: every named place of the set, with its point and one line that says what is there. Add a few useful empty spots too (an open patch of ground where a scene can play), so a writer has room.
- **kinds**: everything a story can put in the picture. One entry per kind of thing.
- **fx**: short effects at a point (dust, chips, sparks). `at` is the frame it begins. The dust burst is named `puff`: the player uses it by that name when a thing lands or vanishes.

- **life** (may be left out): `life: (f, seed) => ({ side: 0.02 * Math.sin((f + seed * 97) / 31), head: [0, 0.05 * Math.sin((f + seed * 97) / 40), 0] })`. What a body does when nobody tells it anything: a slow shift of weight, a head that drifts. Its numbers are ADDED to those of the pose under the same names, so use names your poses have and give small numbers (a head turn of 0.03 to 0.06, a lean of about 0.02). `seed` differs from person to person. Leave the hands out, they hold things. Leave out breath and blinks when your poses or your drawing have them. Films drawn without life never use it.
- **sharp** (may be left out): `sharp: true` when the World itself holds words or people (a crowd, a sign painted by hand; words made with `Words` from `./fine` are seen by themselves). The background behind a close face is then never drawn soft. A kind with words needs nothing: the player sees it by itself.

## A kind

```tsx
worker: {
  note: "the hero: a small yellow worker with a big grey moustache, 1.8 tall",
  box: [1.1, 1.82],
  face: { c: [0, 1.4, 0.2], w: 0.9, h: 0.8 },
  set: { axe: "true puts the axe in his hand", load: "number of logs stacked on his back, 0 to 30" },
  draw: (o) => <Worker p={o.p} ry={o.ry} s={o.s} pose={o.pose} mood={o.mood} axe={!!o.set.axe}><Load n={Math.round(o.set.load ?? 0)} t={o.f} /></Worker>,
  poses: { rest: { v: REST, note: "standing" }, chop: { v: (t, f, a) => chop(t, (a.hits ?? [0.3]).map((h: number) => Math.round(h * 30))), note: "swings the axe; args hits: seconds after the pose begins at which the edge lands" } },
  moods: { calm: { v: MOOD.calm, note: "" }, shock: { v: MOOD.shock, note: "wide eyes" } },
  gaits: { walk: { v: (pose, f) => stride(pose, f, 0.8), note: "a normal walk" } },
  points: { hands: { v: (o) => heldAt(o), note: "between both hands, for a carried thing; use with the pose hold" } },
},
```

- `note`: one line a writer who never saw the stage can stage with: what it is, how big, which way it faces, where its point is.
- `box`: `[width, height]` in metres at size 1, measured honestly from the part. The camera frames by it. A thing whose point is its middle, not its foot (a log lying on the ground), gets a third number: the height of its middle above its point, so `[1.3, 0.25, 0]`.
- A kind's name is lower case letters, digits and `_`, and never the name of a place.
- `draw`: gets `o: Who` = `{ p, ry, s, r, pose, mood, set, f }` and draws the part there. Use all of `p`, `ry`, `s` and the tilt `r` (`rotation={[o.r[0], o.ry + o.r[1], o.r[2]]}`), for actors too. `set` holds the settings a shot list gave; every setting has a default so that `set: {}` draws a sensible thing.
- `set`: each setting and what it does, in words. Words on a thing are a setting (`text` or `lines`).
- `brand: true` on the ONE prop that carries the brand name. Its default text is the brand name with the word for what it is.
- `words: true` on every kind that shows words or numbers, also fixed ones painted on it (a name on a cart, a number board). The player then never lets them be cut by the edge or lie under the captions.
- A stage of things only (food, objects, a product) has no actor, and that is fine. Whatever has a face or moves by itself is an actor.
- Actors (anything with a pose) also get `face` (middle of the face in body units, its width and height), `poses`, `moods`, `gaits`, `points`.
  - A pose is a fixed pose, or a move: `(t, f, args) => pose`, `t` = frames since the move began, `f` = the frame, `args` = what the shot list gave. Times in `args` are in seconds: turn them into frames here. A move must work for every `t` from 0 on and hold its last picture after it ends.
  - The FIRST pose in the list is the neutral one: an actor that a shot list gives no pose stands in it. A pose, a gait and a point must also work for an empty pose `{}` and never give a value that is not a number.
  - Every pose and move of the stage gets an entry, under a plain name (`rest`, `hold`, `pick_up`, `put_down`, `startle`, `proud`, `slump`, `sit`). Add the everyday ones a story needs if the stage can make them from what it has: `wave`, `point`, `shrug`, `nod`, `look_up`, `lie` (lying flat), `sleep`, `cheer`, `push` (hands forward on a cart).
  - `gaits`: ways of moving along the ground laid over the current pose: `walk`, `run`, `trudge`.
  - `points`: places on the body in world space where another thing can ride: `hands`, `back`, `head`.
- Give every character and every prop of the stage a kind, and also the brand's own parts from `PARTS.md` that a story of this world would use (other characters, a cart, a house, a table), drawn with the same care. A character that the brand has in two sizes or outfits can be one kind with a setting.

## Rules

- Poses must be complete: every field filled, so that two poses can be blended field by field. Build each on the stage's neutral pose (`{ ...REST, ... }`).
- Nothing in the board may depend on a story or on fixed frame numbers.
- The board changes nothing in `stage.tsx` and never copies its code: it imports.
- No child, no robot or mascot that stands for an AI, no other brand. Every person is drawn as a grown adult: adult height and build, nobody under about nine tenths of the tallest, no child's proportions (a small round figure reads as a kid, and the film is sent back for it). A person keeps the same clothes and colours through the whole film: a change of costume reads as another person.

When `board.tsx` is written, answer with one line. It is then compiled and a test film is drawn that shows every kind, pose, mood, gait, face, point and effect. You get those frames back and fix what looks wrong.
