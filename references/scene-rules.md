# Rules for drawing one film

You write three files in this folder: `scene.tsx`, `cues.json`, `frames.json`. Nothing else is taken from here.

## The film

- 1080 by 1920, 30 frames a second. `script.json` gives `frames` (the whole length) and, for every beat, `first_frame`, `last_frame`, what is said (`say`) and what must be SEEN (`show`).
- Everything is a function of the frame number from `useCurrentFrame()`. No state, no timers, no CSS animation, no randomness without a fixed seed.
- One clear picture per beat. The action in `show` must be visible: its cause, the contact, the result. A viewer of 12 must follow it with the sound off.

## How to build it

- Import the kit from `./core` and `./text` and the brand's own parts from the files listed in `PARTS.md`. Reuse parts. When the brand has no part for a thing, build it small, from `Part` and `G`, inside `scene.tsx`.
- Draw 3D inside `ThreeCanvas` from `@remotion/three` with `width={W} height={H}`, a `Rig` for the camera and `Lights`, or use the brand's stage part, which holds all three.
- Captions: `import voice from "./voice.json"` and show them once, on top of everything: `<Caps list={voice.caps as any} />`. They sit in the top band by themselves. Draw no other words on the screen, only words that are on objects in the story (a sign, a board, a tag).
- Export the scene as the default export. Also export two functions that use the same numbers the drawing uses:
  - `camAt(frame)`: the camera at that frame (`Cam` from `./core`).
  - `spots(frame)`: the things the viewer must see at that frame, at least one for every frame: `{ id, kind: "action" | "face" | "product", c: [x, y, z], w, h }` (centre, width and height in world units). They are measured against the app's buttons.
- Keep `scene.tsx` under 400 lines.

## Where things may sit

- The app covers the top strip, the bottom quarter and the right edge of the lower half with its own buttons and text. Faces, hands and the action stay in the middle. The measured faults you get back name the frames and the pixels.
- The brand name is on the object `script.json` names in `brand_name_on`, with the word for what it is ("NAME, THE GAME"), whole and readable for at least one second, with nothing passing in front of it. It is never drawn as a title or a logo screen.

## Real pictures

When `script.json` has `photos`, those files lie in this folder: look at them. Each is a real photo of the product. Show one only as a thing inside the world, where the script says so: `import { Photo, Pictures } from "./player"`, wrap the whole scene in `<Pictures files={["veranda.jpg"]}>` so the files are loaded before the first frame, and put `<Photo file="veranda.jpg" s={[2, 1.4]} />` on a frame, a phone, a postcard, a poster or in a window, with a character who looks at it or holds it. Give it a spot in `spots` while it is on screen. It is never a card that fills the picture with words on it, and the film never ends on it. Build the drawn place so that it looks like the real one in these photos.

## Staging

- Hands touch what they hold: compute both from the same position. Feet stand on the ground. Nothing floats, passes through another thing, or changes without a visible cause.
- A beat with `feel: "surprise"`: the picture holds still from `first_frame` until `voice_starts_frame`, then the character reacts on the word (a jump, wide eyes, a turn of the head).
- The film ends on the story's last picture. No end card, no logo, no web address, no text asking for anything.
- Never: a child, a robot or mascot standing for an AI, another brand or a look-alike of a famous character, money amounts. Every person is drawn as a grown adult: adult height and build, nobody under about nine tenths of the tallest, no child's proportions (a small round figure reads as a kid and the film is thrown away for it). A person keeps the same clothes and colours through the whole film: a change of costume reads as another person.

## Sound: cues.json

`{"bed": "warm", "cues": [["pop", 1.2, 0.6], ["whoosh", 3.0, 0.4]]}`: effect, second, loudness from 0 to 1. Bed is `warm`, `tense` or `none`.

Effects: pop whoosh thud ding boing tick squeak chop knock chirp.

- A sound only where something happens in the picture, on that frame. About one a second at most over the whole film: fewer and well placed is better. More than that is cut by the computer, the quietest first.
- No effect during the pause before a surprise line. One clear sound on the surprise itself.

## frames.json

`{"look": [...], "contacts": [...]}`. `look`: 25 to 30 frame numbers that show every beat, every contact and the brand name. `contacts`: frames where a hand, tool or thing touches something. You get these frames back as pictures and fix what is wrong.
