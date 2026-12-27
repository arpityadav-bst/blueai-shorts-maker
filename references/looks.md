# The two sheets of looks

The art style question has two steps (SKILL.md, step 2b). First the kind of look: drawn here with three.js, or bought as moving clips. Then the sheet of that kind, as one picture, and the user picks a look by its number. Both sheets, their single pictures and their lists ship with the skill in `references/looks/`, so nothing else is needed on the computer.

| Kind | The picture to show | The list | Single pictures |
|---|---|---|---|
| three.js, 23 looks | `threejs/threejs-looks-catalog.jpg`: the same person, dog and table in each | `threejs/threejs-looks.json` | `threejs/01-pbr.jpg` to `23-thermal.jpg` |
| bought, 50 looks | `bought/ai-video-looks-catalog.jpg`: the same woman, dog and punching bag in each, with the makers to try first | `bought/looks.json`, `bought/makers.json` (the table printed on the sheet) | `bought/01-natural-film.jpg` to `50-woodblock.jpg` |

```
python -B -X utf8 adapters/look_sample.py RUN --sheet                 first step: the two grades drawn here and the bought looks always offered
python -B -X utf8 adapters/look_sample.py RUN --catalogue threejs     second step: the three.js sheet, and the list by number
python -B -X utf8 adapters/look_sample.py RUN --pick threejs 12 --words "their own words"
python -B -X utf8 adapters/look_sample.py RUN --catalogue bought      second step: the bought sheet, makers and costs by number
python -B -X utf8 adapters/look_sample.py RUN --pick bought 31
```

The picture each command names is the one to show. A sheet with something to mark is copied into the run's `looks/` folder and marked there; the sheet that ships is never drawn on.

## The three.js sheet

The picture is a promise: a look is offered only when the kit really draws a whole film in it, on our own characters and settings, and it was **seen moving** on a finished film of ours (strokes, grain and dots can hold in a still and swim in a film). That is `"ready": true` in the list, with `"checked"`: on which film and what was looked at. A look that is not ready is greyed out on the sheet the user sees, with the words NOT READY YET, `--pick` refuses it and so does a batch that is no test. It is never dropped from the sheet and never offered: tell the user which one and why (`why_not`).

`--pick threejs NUMBER` writes `art_style` (the look's number and name, then the user's words) and `"build": {"look3d": "<id>"}` into the run's `batch.json`. Every film the run makes is drawn in it, each film keeps it, and the report names it. A run is drawn in one look: once a film of it exists, another number is refused, by `--pick` and by the batch; for another look start a new run whose order names this one under `scout_from` (the look that was picked comes over with its words, also from the brand's notes: `"build": {"look3d": ...}` beside `art_style`). An art style that names a look of the sheet without its `look3d`, or the other way round, never starts a batch. The grade (plain or high fidelity) is how well a character is drawn and is asked as before. No `look3d` at all is the setting as it was made. `clay` and `pristine` are from before the sheet: films made in them stay what they were, and they are never offered.

| # | Look | `look3d` | Ready | What a viewer sees | To know before picking it |
|---|---|---|---|---|---|
| 1 | Pristine PBR | `pbr` | ready | smooth and glossy like vinyl toys, clean and bright, no outlines | The same look the kit drew as `pristine` before the catalogue. |
| 2 | Low poly | `lowpoly` | ready | everything is built from few flat faces, like folded shapes |  |
| 3 | Toon cel + outline | `toon` | ready | cartoon colours in three steps of light, with dark outlines | Three steps of light on the kit's own outlined shapes. No look at all (the setting as it was made) is close to it, and softer. |
| 4 | Gooch technical | `gooch` | ready | a technical drawing: shapes shaded from blue to yellow, thin dark lines round everything |  |
| 5 | Voxel | `voxel` | ready | everything is built from small cubes, like a block game | A face smaller than a few cubes loses its expression: best for stories told with bodies and things. |
| 6 | Velvet / felt | `velvet` | ready | everything is soft felt with a fuzzy bright rim |  |
| 7 | Paper craft | `paper` | ready | everything is folded from pale paper with flat faces |  |
| 8 | Isometric tri-tone | `iso` | NOT READY: the kit frames and checks every shot with perspective; drawn without it, whatever stands nearer or farther than the main thing sits elsewhere and at another size, so a face can end up under the app's buttons while the check says it is clear | no perspective, as in a strategy game: what is far is as large as what is near, flat shades and no shadows | It keeps each shot's own camera and takes the perspective out: it is not one fixed view from above as in the sample. |
| 9 | Flat vector | `flat` | ready | flat clean colours with no shading, like a vector drawing |  |
| 10 | PS1 retro | `ps1` | ready | an old game console: coarse picture, rough shapes that wobble a little |  |
| 11 | Moebius comic | `moebius` | ready | a comic drawing: flat colours, ink lines, shadows drawn as hatching |  |
| 12 | Pencil sketch | `sketch` | ready | a grey pencil drawing on paper, no colour, the strokes are drawn anew a few times a second |  |
| 13 | 1-bit dither | `dither` | ready | only two colours, dark and cream, shades made from dot patterns | A small face loses its expression. |
| 14 | Pixel art | `pixel` | ready | pixel art: large square pixels and few colours | A small face loses its expression; the pixels crawl while the camera moves, as in every pixel film. |
| 15 | Watercolour | `watercolor` | ready | painted in watercolour on paper, soft edges, a white border |  |
| 16 | Oil paint | `oil` | ready | painted in oil with thick strokes on canvas |  |
| 17 | Comic halftone | `halftone` | ready | a printed comic: strong colours, dots in the shadows, ink lines |  |
| 18 | CRT television | `crt` | ready | shown on an old television: curved screen, scan lines, dark corners |  |
| 19 | Engraving | `engrave` | ready | an engraving: only dark green lines on paper, thick lines where it is dark |  |
| 20 | Ink wash (sumi-e) | `sumie` | ready | an ink painting: grey washes and brush lines on rice paper, no colour | The red seal of the sample is left out of films: a mark in the corner of every film reads as a logo. |
| 21 | Chalkboard | `chalk` | ready | drawn in coloured chalk on a dark green board |  |
| 22 | Film noir | `noir` | ready | an old black and white crime film: hard light, stripes of shadow, grain | The stripes of shadow lie on the things in the scene, not on the screen, so they do not slide over people. |
| 23 | Thermal camera | `thermal` | ready | a heat camera: living beings glow yellow and orange, everything else is purple | It has to know who is alive: a film from a shot list knows by itself, a coded film must wrap the living in <Alive> (the batch sends it back if not). |

This table repeats the list; when the two differ, the list holds, and `tests/test_looks.py` fails.

### What a film in a look is like to make

- While a film is made, whoever draws it and the strangers who look at its stills see the setting **as it was made** (`stills.mjs ... plain`; look 1 only changes lights and materials and stays on): they judge where people stand and what they hold, not the look. The finished film is in the look. Every reader who is shown it reads first, in one sentence, that the look is meant (`seen` in the list), so nobody reports the pencil strokes as a fault; the one who compares the place with its real photo leaves colours out. Whoever writes the script and the shots is told the look and what it cannot show (`writer` in the list: no colour, small faces, small writing), and whoever mends the film is told that the remarks are about the film in its look while the frames on the desk are plain. A film in a look is never measured against plain frames ("which seconds changed"), and a remark about how people are drawn goes into the setting's list with the look named.
- The looks drawn by hand (Moebius comic, pencil sketch, watercolour, oil paint, ink wash, chalkboard) hold each picture for two frames and draw their strokes anew every eighth frame, about four times a second, the way drawn animation does. Paper, print dots, screen lines and pixels belong to the sheet or the screen and stay where they are. Captions never step and are never drawn over: they stay sharp on top of every look.
- Grass and other things by the thousand are left out of the looks that put a line round every shape: a line round every blade is only noise.
- The heat camera has to know who is alive (the check is passed by one `<Alive>` anywhere: it cannot count the living). A film from a shot list knows (the player marks every thing that has poses). A coded film wraps each living being in `<Alive>` from `core.tsx` (`references/scene-rules.md` says so), and a heat camera film without it goes back to its writer.

### How a look is drawn (for whoever mends one)

`studio-kit/src/looks.tsx` holds the table: one row a look. A look either changes numbers of lights and materials in place before each frame (`pbr`, and the two from before the sheet), or draws the frame itself: `Rig` in `core.tsx` hands the frame over, every lit material is swapped for the look's own just while the frame is drawn (`looks-mat.tsx`: three steps of light, cool to warm, felt, flat colours, few flat faces; `looks-voxel.tsx`: cubes on a grid of the world), the scene is drawn into pictures nobody sees (its colours with depth at twice the size, which way each surface faces, its light alone) and one small shader writes the finished picture (`looks-pass.tsx`, and the thirteen shader looks in `looks-post.tsx`). The sky of a setting is a CSS background behind a see-through canvas: it is read from the page and painted in, so a look reaches the sky too. Nothing of a setting is changed for good, and nothing depends on the frame before, so frames can be drawn in any order.

A new look, or a mended one: one row in `looks.tsx`, its row in `threejs-looks.json` (with `seen`, and `ready: false`), then see it moving before it is offered.

### What the looks do not do yet

- **Isometric tri-tone (8) is not ready:** the kit frames and checks every shot with perspective; drawn without it, whatever stands nearer or farther than the main thing sits elsewhere and at another size, so a face can end up under the app's buttons while the check says it is clear. It needs a camera fit and a safe-area check that know of it.
- A setting that moves its whole world under the camera from frame to frame (in place of moving the camera) makes the cubes of the voxel look and the stripes of the noir look slide over things that stand still: both sit on the world's own grid.
- Only a background of an element the canvas sits inside is read as sky. A layer that lies beside the canvas (a sun glow drawn as its own element behind it) is not painted in.
- A canvas drawn through a film lens (no `flat` on its `ThreeCanvas`) gets that lens in the look too, also on the few things a setting kept out of it (a sign, a photo). Any other lens than the usual one is read as none.
- The looks draw each frame three times at twice the size. On the computer they were built on that costs nothing worth naming (about 35 ms a frame); a small graphics card will feel it.
- A cut falls one frame late in the six hand-drawn looks when it lies on an odd frame: they hold each picture for two.

### Seeing a look moving, and calling it ready

```
python -B -X utf8 scripts/shorts.py looks RUN SLOT --frames 20,300,700 --out FOLDER [--look3d sketch,noir]     the same moments in every look, one sheet (a film from a shot list)
python -B -X utf8 scripts/shorts.py again RUN SLOT --look3d sketch --out FILE.mp4                               a whole finished film in one look
```

Play the film. Look at pictures that follow each other: does anything flicker where nothing moves, do strokes or dots slide over people like a pane of glass, does a face still read. Then write into the look's row `"ready": true` and `"checked"`: the film and what was looked at; or leave `"ready": false` with `"why_not"`: one plain sentence for the user. `tests/test_looks.py` holds both to each other.

## The bought sheet

50 looks, each with the makers to try first and one line on what it is; TRENDING marks the 27 that were working for small creators on YouTube Shorts and Instagram Reels when the sheet was made (December 2026). Its pictures are stills from a picture model. No clip was made, so no look on it is proven in motion: "best with" is a first pick to try, not a fact. A look counts as tried only when a clip of ours in it passed a blind viewer: then `"tried": true` goes into its row. Until then the sheet the user sees marks it "not tried yet", and you say that no film in that look has been made here.

`--catalogue bought` lists every look with the makers our own table (`references/makers.json`) has a price for and what the order would cost there ("by hand-in only" where the batch does not buy from that maker); a maker the sheet names and our table does not is listed as "no price in our table yet". `--pick bought NUMBER` writes nothing. **For a look that is not tried it answers NOT TRIED YET: it cannot be ordered yet.** Tell the user so with the makers and costs; a first test clip costs money or credits and needs the owner's own word. What can be ordered today in a bought look are the five that are always offered ([bought-looks.md](bought-looks.md)). Only a tried look answers BOUGHT LOOK and goes on as that page says: one sample picture with its cost first, the cost of the whole order, the user's yes, `batch.json`. Nothing is bought during an order just to show a look. Each row's `prompt` is the words that drew its sample: the sample's own scene (a woman, a dog, a punching bag) in that look, with no studio, film or character named. It is not a maker's brief; when a look is tried, the words that describe the look alone go into its row as `style`.

Nine looks of the sheet are made in code by the creators who post them, wholly or partly, not with a video maker: 18, 19, 20, 36, 37, 38, 40, 42 and 45. They are on the bought sheet only. None is added to the three.js sheet without the owner's word.
