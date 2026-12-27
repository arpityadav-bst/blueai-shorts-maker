# Drawing one film

**What must be so:** the files work together (How to build it, Sound, frames.json), a viewer can follow the story, faces, the action and the brand name are not cut or hidden, nobody looks under 18, and no robot for an AI, no other brand and no money is shown. **Everything else here is craft that usually works, not law.** You are the director: when your own idea makes the film better, do that. A film that keeps every habit below and surprises nobody has failed.

You write three files in this folder: `scene.tsx`, `cues.json`, `frames.json`. Nothing else is taken from here.

## The film

- 1080 by 1920, 30 frames a second. `script.json` gives `frames` (the length the script proposes) and, for every beat, `first_frame`, `last_frame`, what is said (`say`) and what must be SEEN (`show`). The time is yours: stretch, cut or move whatever has no spoken words, and write the new whole length as `"frames"` into `frames.json`. Only spoken words keep their place.
- Everything is a function of the frame number from `useCurrentFrame()`. No state, no timers, no CSS animation, no randomness without a fixed seed.
- One clear picture per beat. The action in `show` must be visible: its cause, the contact, the result. A viewer of 12 must follow it with the sound off.

## How to build it

- Import the kit from `./core` and `./text` and the brand's own parts from the files listed in `PARTS.md`. Reuse parts. When the brand has no part for a thing, build it small, from `Part` and `G`, inside `scene.tsx`.
- Draw 3D inside `ThreeCanvas` from `@remotion/three` with `width={W} height={H}`, a `Rig` for the camera and `Lights`, or use the brand's stage part, which holds all three.
- Captions: `import voice from "./voice.json"` and show them once, on top of everything: `<Caps list={voice.caps as any} />`. They sit in the top band by themselves. A beat with `written` in script.json has its words in there already. Usually no other words lie over the picture, only words that are on things in the story (a sign, a board, a name tag, a chat bubble): a thing nobody could know gets its name on it, big enough to be read at one look.
- Export the scene as the default export. Also export two functions that use the same numbers the drawing uses:
  - `camAt(frame)`: the camera at that frame (`Cam` from `./core`).
  - `spots(frame)`: the things the viewer must see at that frame, at least one for every frame: `{ id, kind: "action" | "face" | "product", c: [x, y, z], w, h }` (centre, width and height in world units). They are measured against the app's buttons.

- Wrap every living being (a person, an animal) in `<Alive>` from `./core`: `<Alive><Papa pose={...} /></Alive>`. It changes nothing in the picture. A look that tells the living from things needs it, and a film ordered as a heat camera picture, or with shade and shine laid over it (`light`), is sent back without it.

## Where things may sit

- The app covers the top strip, the bottom quarter and the right edge of the lower half with its own buttons and text. Faces, hands and the action stay in the middle. The measured faults you get back name the frames and the pixels.
- The brand name is on the object `script.json` names in `brand_name_on`, with the word for what it is ("NAME, THE GAME"), whole and readable long enough to be read (about a second is usual, never a rule), with nothing passing in front of it. It is never drawn as a title or a logo screen.

## Real pictures

When `script.json` has `photos`, those files lie in this folder: look at them. Each is a real photo of the product. Show one only as a thing inside the world, where the script says so: `import { Photo, Pictures } from "./player"`, wrap the whole scene in `<Pictures files={["real-1.jpg"]}>` so the files are loaded before the first frame, and put `<Photo file="real-1.jpg" s={[2, 1.4]} />` on a frame, a phone, a postcard, a poster or in a window, with a character who looks at it or holds it. Give it a spot in `spots` while it is on screen. It is never a card that fills the picture with words on it. A film may end on it. Build the drawn place or product so that it looks like the real one in these photos.

## Directing: this is a film, not a stage play from the middle seat

Before any drawing, it helps to write the list of shots as a comment at the top of `scene.tsx`: for each one the size (from very close to very wide), the angle, the height, the lens, what is near the lens, where the light comes from, and why the camera moves or holds. The camera of the first pilot stood straight in front eleven times out of thirteen, with one lens and one light, and the film was called bleak.

- **Angle.** Most shots are turned 25 to 60 degrees round their subject. Low makes strong, high makes small. The next shot has another size by two steps or another angle by 30 degrees. The same set-up twice is seldom better. The computer counts the straight ones and says so.
- **Lens** (`fov` of `camAt`): wide, 50 to 65, close to something big or scary; long, 18 to 26, for a face or a small thing that matters. One lens for a whole film looks flat.
- **Near, middle, far.** In about half the shots something large stands near the lens at an edge (a shoulder, grass, a post, a paw), the action is in the middle and a world is behind it. Nothing near ever covers a face, the action or a word.
- **Light with a reason.** Name the main light of each shot (window, fire, moon, lamp) and give `Lights` its `from`, `color`, `key_` and `fill`; `Glow` goes where a light burns; `Finish` lies over the picture. Allow dark parts. The colour of the light tells where the story stands: cold when it is bad, warm when it turns.
- **A hit** has a wind-up of 6 to 10 frames, the move itself in 2 to 4 with a stretched shape, the contact, everything still for 3 to 5 (`stop`), one push of the camera along the blow (`jolt`), then things settle past their place and back. Debris and dust fly on after it.
- **Acting.** Eyes first, the head about 3 frames later, the body about 9, loose things (ears, tail, cloth) last. A thought is seen in the eyes before the move. Cause and reaction are two shots. After a big moment a held picture in which only breath moves.
- **Rhythm.** Quick shots in a fight, long ones for a feeling, and a change of pace where the story turns. A shot in which nothing changes is usually too long. Yet nothing is over before it can be understood.
- **Sound follows the cut.** Everything steps back a moment before the biggest hit, and the air of a place starts with its first picture.

## Staging

- Hands touch what they hold: compute both from the same position. Feet stand on the ground. Nothing floats, passes through another thing, or changes without a visible cause.
- A beat with `feel: "surprise"`: the picture holds still from `first_frame` until `voice_starts_frame`, then the character reacts on the word (a jump, wide eyes, a turn of the head).
- The film ends on the story's last picture: it answers the first one, it is held, and it may be the real place or product. No end card, no logo, no web address, no text asking to buy, follow or download. A film built on a choice may show its question on the last picture.
- Never: a child, a robot or mascot standing for an AI, another brand or a look-alike of a famous character, money amounts. Every person is drawn as a grown adult: adult height and build, nobody under about nine tenths of the tallest, no child's proportions (a small round figure reads as a kid, and the film is sent back for it). A person keeps the same clothes and colours through the whole film: a change of costume reads as another person.

## Sound: cues.json

`{"bed": "warm", "cues": [["pop", 1.2, 0.6], ["whoosh", 3.0, 0.4]]}`: effect, second, loudness from 0 to 1. Bed is `warm`, `tense`, `war` (big drums that grow, for an everyday quarrel told as an epic), `night` (soft air and crickets, for a quiet or awkward moment) or `none`. A story that turns changes its music: `"bed": [["war", 0], ["none", 14.2], ["night", 16], ["warm", 18.5]]`, each kind from its second on. Quiet right after a war is the strongest sound there is: `none` leaves only soft air, never total silence. The music is real drums, cello and harp playing our own tune.

Effects: pop whoosh thud ding boing tick squeak chop knock chirp drum fire wind ice heart snap glass cloth (fire, wind and ice last about two seconds). All are real recordings.

- A sound only where something happens in the picture, on that frame. About one a second over the whole film is plenty: fewer and well placed is better.
- Silence before a surprise line and one clear sound on it usually lands best.

## frames.json

`{"look": [...], "contacts": [...]}`, and `"frames": 1140` when the film is longer or shorter than the script proposed. `look`: 25 to 30 frame numbers that show every beat, every contact and the brand name. `contacts`: frames where a hand, tool or thing touches something. You get these frames back as pictures and fix what is wrong.
