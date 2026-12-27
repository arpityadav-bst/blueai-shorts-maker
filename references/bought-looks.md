# Films in a bought look

This skill draws 3D itself, in two grades, and those films move. Every other look (anime, real footage, painted, flat 2D) is made from **moving clips** bought on fal.ai. Glossy 3D can be had both ways: drawn here for nothing, or bought. Every film moves, in every look: a film from still pictures with a camera drifting over them is never made and never offered, also not as a cheaper choice (the owner's rule).

Clips cost money, so this only happens when the user chose that look and agreed to what the whole order costs.

## Before anything is bought

1. The user sees the look first: one sample picture, with its model and cost (`adapters/look_sample.py`, SKILL.md step 2b). A blind viewer sees it before they do. Say that the film itself moves; the sample only shows the look.
2. They are told what the whole order would cost in that look: `python -B -X utf8 adapters/fal_media.py RUN --fine`, and once more without `--fine`: the good maker (about 7 US dollars a film) and the cheap one (about 2). It prints the cost for this run's number of films and formats and buys nothing. In the same message: no film in a bought look has left a batch yet.
**The sheet of bought looks.** When the user chose a bought look at the first step, show one picture and ask for a number: `python -B -X utf8 adapters/look_sample.py RUN --catalogue bought` (50 looks, the same woman, dog and punching bag in each; under each the makers to try first; `references/looks/bought/`). Its pictures are stills from a picture model: "best with" is a first pick to try, not a fact, and a look counts as tried only when a clip of ours in it passed a blind viewer (`"tried"` in `references/looks/bought/looks.json`; until then the sheet marks it "not tried yet", and you say so). `--pick bought NUMBER` says what the order would cost with each maker our table has a price for, and for a look that is not tried it answers NOT TRIED YET: such a look cannot be ordered until a test clip of it passed, which needs the owner's own word. Nothing is bought to show a look. The steps above and below stay as they are. [looks.md](looks.md) has the whole of it.

The look question always shows five bought looks beside the ones drawn here: anime, hand-painted anime, realistic, ultra realistic, glossy 3D. `look_sample.py RUN --sheet` says for each whether this search saw it working, who would make it and what the whole order costs, and shows "no sample yet" until a picture passed a blind viewer. `recommend RUN` says the same for each format under `looks_and_cost`. Three.js is always there and costs nothing more.

3. On their yes, add to `batch.json`:

```json
{"art_style": "their own words choosing the look", "way": "clips", "look": "anime", "clips": "fine",
 "cost_yes": "their own words agreeing to the cost they were told", "spend_limit_usd": 21}
```

Two grades of maker. **Without `"clips": "fine"` the cheap one is bought** (small, soft clips, good enough to try an idea). `"clips": "fine"`: the good one, full phone size, for a film that people will see. **Offer the good one first and say both prices** (`fal_media.py RUN --fine`).

`look` is one of the looks `look_sample.py` knows (anime, real footage, photos, 2d flat, 3d glossy) or their own words for another one. `spend_limit_usd` is the amount they agreed to, for clips and voice together: add about 10 US cents a film for a bought voice and some room for films that are replaced, and tell the user that sum. Without all of `look`, `cost_yes` and `spend_limit_usd` the batch does not start, and neither when their words chose what this skill draws itself. A look is said in plain words, never by a studio's, a film's or a character's name: the best known ones are refused, the list cannot hold them all, so read the user's words yourself. Before a purchase that would pass the limit the batch pauses and says so; it is raised only on the user's word.

## Who makes the clips

`references/makers.json` is the one table of makers: price and the day it was read, longest and shortest clip, sound, speech, how many reference pictures, how many shots in one clip, and `tried` ("no" until a sample of ours passed a blind viewer). `python -B -X utf8 adapters/makers.py` prints it, `--read` reads fal's prices again from its public pages and keeps them in `state/makers.json`, which wins over the table row by row. Magnific's prices are asked in the session with its own cost question.

**The batch itself buys from two makers only**, the rows with `batch` in them: MiniMax Hailuo-02 (cheap) and HappyWan Prime (good). Every other maker is by hand-in only.

A maker with `tell` in its row is told in its own way, in the order its own guide gives (`parts`; without one: the camera first, then who, the action, the place, the light, the look, the sound), then one block that says what stays the same, and last, kept short, the words that keep its own music, captions and writing out: none of these makers has a field for what must not appear. Since 26 Dec 2026 every maker a film can be made with has one, the two the batch buys from as well, and the clip writer directs each beat like a film: `camera` (shot size, angle and height, lens, at most one move, in the words that maker follows: `camera_words`), `light`, `near` (one thing close to the lens), `pace`, and every sound of the action. These wordings come from the makers' own guides and are not yet proven on a bought clip of ours. **People who speak for themselves:** the table says who can (`speech`), and each `tell` holds that maker's form for a spoken line. Only Kling names Hindi, and only Kling 4.0 keeps one voice across separate clips (`voices`: up to three voice ids), so the first test of it belongs there; the batch still tells every clip that nobody's lips move, and a narrator tells the film.

## Films handed in as files

`"way": "clips", "look": "...", "bought_from": "files"` in `batch.json`, and `"maker": "Seedance 2.5"` when the clips come from one of the table. Nothing is bought then, so no key, no `cost_yes` and no limit is asked for (a paid voice keeps its own agreement).

1. Start the batch. A film that lacks a file waits and writes `runs/RUN/bought/SLOT/wanted.md`: each file by name, how long, from which reference pictures, in which words. The other films go on, and the batch ends with `WAITS`.
2. Put the files there under exactly those names. The two sheets of a format go into `runs/RUN/bought/sheets-FORMAT/` (`cast`, `place`), a film's own into `bought/SLOT/` (`things`, `p-01` and so on; pictures as jpg, png or webp, clips as mp4). A clip made straight from the sheets needs no first picture.
3. Start the same command again. A file made for words that have changed since is not taken twice: the list says so and asks for a new one. A picture that was exchanged is a new one, and a viewer sees it. The tries are counted over all starts.

The batch then joins, sounds, renders and shows the film to its viewers as always.

## Every clip is seen before it is joined

Always for handed-in clips, and for bought ones with `clip_viewer` among the readers of the block `"build"`. One blind viewer per clip sees eight moments of it beside the sheets: the same people, the same place, nothing that jumps or melts, nobody under 18, no real person, no other brand. When the look claims to be filmed and the brand gave a real photo, the place or product is held against it: the same thing, not a finer one. A wrong clip is made again, twice at most. What may never be shown ends the film; anything smaller is noted and the film goes on.

## How such a film is made

- **The same people and the same place in every clip.** Once per format two reference sheets are made, the people side by side and the place. The place sheet is drawn from the first cleared photo in the brief, so put one of the place, or of the product where it is used, first. A blind viewer sees both before any film is made: nobody under 18, nothing wrong or rude, no letters, and really the look that was chosen. Two tries. Then the batch stops for a child, a logo or letters and the user is told; `look.failed` in the format's folder under `state/stages` says why, and is deleted to try again. Anything smaller is kept and noted in the report, and the films are made from it.
- **A first picture for every beat**, made from the two sheets. A blind viewer sees all of them beside the script. The wrong ones are made again and seen again, twice at most. After that a picture with nothing in it that hurts the brand is kept with a note, and its clip is bought. A picture costs a fraction of a clip, so mistakes are caught here.
- **Another narrator** keeps the film's clips: they are played at the new pace.
- **One camera, one real spot.** A face and the front of the thing that person uses (a dashboard, a screen, a stove) point at each other, so no camera sees both. The first test had this wrong in every car shot. The writer is told, and the viewer asks of every picture where the camera stands.
- **What comes back looks the same.** The things a story turns on (a knob, a car) are drawn once per film on their own sheet, and every picture is made from it. The writer names who is in each picture and whether it happens at the brand's place, so nobody and nothing stands where it does not belong.
- **Every picture is brought to life** as a clip with one simple action. The first clip of a film is bought alone and must be upright, or the batch stops there. A beat longer than its clip plays it slower, so nothing ever stands still. The good maker sells by the second, so each clip is as long as its beat (three seconds at least).
- **Without words, the sounds carry the film:** each beat gets the one to three sounds its actions make, at the moment they happen, and the music may turn with the story (`war`, then silence, then `warm`).
- **It may land on the real thing:** `"landing": {"file": "assets/real.mp4", "from": 21.8, "seconds": 3, "words": "WHAT IT IS, in a few words"}` in `batch.json` joins a real clip of the brand after the last picture, with the name. Pick a stretch of 3.4 seconds inside one shot where no sign touches the edge: it is played at its own speed. Only footage the brand allowed, without a customer's face or a child. It works in every look, also in 3D, and replaces the end card.
- Then the film goes the usual way: the narrator, captions and sound, render, the blind viewer of the finished film, fix or replace. A fix buys only the beats that caused the finding, and only the clip when the picture was right.
- Everything bought is kept by what was asked. A run started again buys nothing twice. A job counts from the moment fal takes it; when its answer is lost, the next try fetches that same job.

## What it costs (fal's own prices, read on 24 Dec 2026)

- A picture: 3.98 US cents (`fal-ai/nano-banana`, and `fal-ai/nano-banana/edit` with the two sheets).
- A clip: about 10 US cents, six seconds at 512P (`fal-ai/minimax/hailuo-02/standard/image-to-video`). At 768P the same maker takes about 27 cents a clip.
- A film of about 25 seconds has about 11 beats. With one picture and one clip in four made twice: about 2 US dollars a film. `fal_media.py RUN` prints the sum for the order.
- The good makers (`"clips": "fine"`): a picture about 8 cents (`google/nano-banana-3`), a clip 14 cents a second at 1080 by 1920 (`alibaba/happy-wan/prime/image-to-video`, half price until 14 January 2027, then 28). A film of 35 seconds with 13 beats: about 7 to 9 US dollars with a few shots made twice. Chosen by the owner from the same shot by three makers seen side by side (Kling 4.5: 24.6 cents a second).
- The estimate holds clips and pictures only; the narrator's voice comes on top and counts against the same limit. The report lists every purchase under "Paid for".

## Next, not built: one clip for each place, drafts first

Built when the owner asks for films in a bought look.

- Today every beat is its own clip of about three seconds, so a face is made anew eleven times and every cut is a chance to go wrong. The makers of 2026 hold one place for 8 to 15 seconds, and some cut between shots inside one clip.
- **The unit becomes a place.** Beats that follow each other in one place, up to 12 seconds, are one clip, made from the sheets and told shot by shot with their times. The narrator's times stay the master: the clip is cut to them, never the other way round.
- **A draft first,** in the maker's smallest size. The clip viewer sees the draft; only a passed one is made in full size, and the full one is seen again, since it is a new clip and not an enlarged draft.
- **A mending** makes the one place again, not the film.
- **Who can do it** is decided by looking: the same shot from three makers. Until then no maker is proven for it.

## Not proven yet

- No film in a bought look has ever left a batch (two tries, 10.88 US dollars, no film). How many clips a viewer refuses is not known.
- Handing in files is tested with stand-ins only, not yet with a real film.
- A character who must look the same across formats: each format has its own sheets.

## Never

A child or anyone who looks under 18, a robot or mascot for an AI, another brand, letters or logos inside a picture, a famous person. The same dealbreakers as for every film, checked on the sheets, on the first pictures and on the finished film.
