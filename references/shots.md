# The shot list

You stage one short vertical film by writing a shot list: one JSON object. A tested player draws it. You write no code. The player moves the characters, blends their poses, and places the camera so that what you ask it to see stays clear of the app's buttons and the captions.

## The world

- x is right, y is up, z is towards the viewer. Metres. The ground is y 0. A thing stands on its point unless its note says otherwise.
- An actor with `"face": 0` looks at the viewer. An actor that gets no pose stands in the first pose of its kind. `"face"` also takes a thing or a place to look towards.
- Times are seconds from the start of the beat: `"t": 0.4`. Also `"word"` (the moment the narrator starts the beat's line), `"word+0.3"`, `"end"`, `"end-0.4"`. `"len"` is how long a move takes, in seconds.

## Shape

```json
{"bed": "warm",
 "things": {
   "bob": {"is": "worker", "set": {"axe": true}},
   "sign": {"is": "name_sign"},
   "crate": {"blocks": [{"shape": "box", "color": "#B87442", "size": [1.2, 0.8, 0.9], "at": [0, 0.4, 0]},
                        {"text": "LOGS", "size": [1.0, 0.4], "at": [0, 0.4, 0.46], "color": "#FFFFFF"}]}},
 "beats": [
   {"n": 1,
    "cam": [{"t": 0, "see": ["bob", "crate"], "from": "front"}],
    "do": [
      {"t": 0, "who": "crate", "at": [1.5, 0, 0]},
      {"t": 0, "who": "bob", "at": [-2, 0, 0], "face": "crate", "pose": "rest", "mood": "calm"},
      {"t": 0.3, "who": "bob", "go": {"by": "crate", "off": [-1, 0, 0]}, "gait": "walk", "len": 1.0},
      {"t": 1.4, "who": "bob", "pose": "proud", "sound": "pop"}]}]}
```

`bed` is the music under the film: `warm`, `tense`, `war`, `night` (a quiet street after dark) or `none`. A story that turns has music that turns: give a list with the second at which each starts, `"bed": [["tense", 0], ["none", 14.2], ["warm", 16]]`. The moment before the biggest one is often `none`.

## things

Everything that is ever in the picture, under a short name of your own.

- `{"is": kind, "set": {...}}`: one of the stage's kinds, with its settings.
- `{"blocks": [...]}`: a NEW simple thing built from shapes (24 at most, the fewest that read as it), when the story needs one the stage lacks. Usually one per film, at times two, and better not a character. A block is `{"shape": "box" | "ball" | "cyl" | "cone" | "cap", "color": "#RRGGBB", "size": [x, y, z], "at": [x, y, z], "turn": [x, y, z]}`. A box's size is its full width, height and depth. For a ball the three numbers are radii. For cyl and cone: radius, full height, radius. Words on it: `{"text": "LOGS", "size": [width, height], "at": [...], "color": "#FFFFFF"}`, a little in front of the face they sit on, at most 28 letters and no dash. Its point is `[0, 0, 0]` of your own numbers: build it upward from there.
- A real picture, when the film has some: a block `{"photo": id, "size": width, "at": [...]}` on a new thing: the picture in a frame, on a phone, on a postcard, on a poster, in a window. One number as size is its width and it keeps its shape. Put it a little in front of the block it sits on. A character looks at it, holds it or walks up to it, and the shot that shows it has it in `"see"`. It is never a card that fills the film, and a film seldom ends well on a flat picture: the last shot sees a character, or the real place or thing itself.
- A thing is not in the picture until its first `"at"` (or `"ride"`) step.

## steps (`do`)

A step changes one thing at one time. `"who"` names it. One step may hold several changes.

Where it is:
- `"at": point`: it is there at once, and a turn, pose, mood or size in the same step is there at once too. Its first step needs this. Add `"pop": true` to pop in, or `"fall": 12` to drop from 12 above and land with a thud, dust and a shake (giant words, a crate from the sky).
- `"go": point, "len": 1.0`: it moves there. An actor needs `"gait"` (it turns to where it goes), or `"arc": 0.6` for a jump. A prop takes `"arc"` for a throw and `"ease"` (`in` for a fall, `out` for a slide to a stop, `lin`, `back` for an overshoot).
- `"ride": {"on": "bob", "at": "hands"}`: from now it rides on another thing: at a named point of that kind, or at `[x, y, z]` in that thing's own units. With `"len"` it flies there first. It turns with what it rides on. A carried thing rides on `hands`, a thing in a cart rides on the cart.
- `"release": "stay"` or `"fall"`: it lets go and stays where it is, or drops to the ground.

A point is `[x, y, z]`, the name of a place, the name of a thing (where that thing is at that moment), or `{"by": name, "off": [x, y, z]}`.

How it looks:
- `"face"`: an angle in radians, or a point to turn towards.
- `"pose"`: a pose or a move of its kind, with `"args"` where the note names some. `"mood"`: its face.
- `"turn": [x, y, z]`: tilt in radians, reached over `"len"`: a prop tips over, a plank falls flat.
- `"size": 1.5` grows or shrinks over `"len"`. `"hide": true` takes it away at once (placed again later, it is as big as it was), `"poof": true` in a puff of dust.
- `"set": {...}` changes settings (a counter's number, the words on a board). A number with `"len"` counts up or down from the value it had, so give it a first value in `"things"`.

Around it:
- `"fx"`: an effect of the stage at this thing. `"sound"`: one sound effect at this moment, with `"loud"` 0 to 1. Sounds: pop whoosh thud ding boing tick squeak chop knock chirp drum fire wind ice heart snap glass cloth.
- A step without `"who"` may hold only a sound, `"fx": "shake"` with `"amp"`, or an effect with `"at": point`.

## camera (`cam`)

A list of shots per beat. A shot lasts until the next one. The first beat needs a shot at `"t": 0`.

- `"see"`: what the viewer must see in this shot: names of things, `"bob.face"` for a close-up of a face, a place, or `{"at": [x, y, z], "w": 2, "h": 2}`. The player fits all of it into the free part of the picture for the whole shot. Fewer things means closer. Name only what matters in that shot.
- `"from"`: front, left, right, high, low, side_left, side_right, top, behind. Front shows faces of actors who face the viewer.
- `"lens"`: 18 to 26 for a face or a small thing that matters, 50 to 65 close to something big or scary. Left out, it is 40. Most films gain from two or more.
- Direct it, never film from the middle seat of a theatre: most shots gain when they are turned (`left`, `right`, `side_left`, `low`, or a direction of your own), low for the strong one, high for the small one, and the next shot has another size or another angle. The computer counts the straight ones and tells you: advice, not a rule.
- `"room"`: 1 is as close as fits, 1.5 leaves air. Left out, it is 1.15. `"move"`: `hold` (still, the default), `follow` (stays with what it sees), `push` (moves in during the shot). `"glide": 0.5` moves over from the last shot instead of cutting.
- Change the shot with the story: wide when a place is new, closer on the one who acts, a face (`"bob.face"`) for the reaction. A film that keeps one view feels long. Usually three different shots or more. One shorter than 0.3 seconds is left out.
- A thing that walks out of the picture: leave it out of `"see"`.
- The captions fill the top quarter of the picture by themselves. The player keeps what is in `"see"` below them. A thing with words on it (a sign, a board, giant words) should be whole whenever any of it is in the picture (the brand's name must be): put it in `"see"` in every shot that shows it, or keep it out of that shot.
- Giant words that repeat the narrator's line read best a moment after the line, when no caption says the same words.

## What makes it work

- One clear picture per beat. Show the cause, the contact and the result: the hand reaches, the thing is taken, the thing is gone. A viewer of 12 follows it with the sound off.
- Make every action of the beat's "show" really happen with steps. What no step does, nobody sees.
- No face and nothing the story turns on is hidden. The simplest way is left to right across the picture with 1 to 2 metres between things, tall ones behind (smaller z), small ones in front. Depth is welcome: something may stand nearer or farther, as long as what matters stays free.
- Characters act on the line and react to each other: turn them to what they look at. A character who speaks to nobody stands at an angle of about 0.4 to the viewer, not side-on.
- Hands hold what they carry: use the pose for holding together with `"ride"` on `hands`.
- The surprise beat lands best when the picture holds still from the start of the beat until `"word"`: no step before `"word"`, earlier moves ended before the beat begins, unless you have something better. On the word the character reacts (a startled pose, a shocked mood), with one clear sound.
- A sound only where something happens in the picture, so that each one is heard.
- The brand name: best on one thing of the kind that carries it (leave its words as they are, or write the brand name with the word for what it is), placed where nothing stands in front of it, and in `"see"` long enough to be read (about a second is usual, never a rule). It is part of the set, never a title.
- The film ends on the story's last picture: it answers the first one, it is held, and it may be the real place or product. No end card, no logo, no web address.
- Never: a child, a robot or mascot standing for an AI, another brand, a money amount. Never scale a person down, and never change what a person wears in the middle of a film: a small figure reads as a kid, a new costume as a new person.
