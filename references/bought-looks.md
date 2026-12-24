# Films in a bought look

This skill draws 3D itself, in two grades, and those films move. Every other look (anime, real footage, painted, flat 2D, glossy 3D) is made from **moving clips** bought on fal.ai. Every film moves, in every look: a film from still pictures with a camera drifting over them is never made and never offered, also not as a cheaper choice (the owner's rule).

Clips cost money, so this only happens when the user chose that look and agreed to what the whole order costs.

## Before anything is bought

1. The user sees the look first: one sample picture, with its model and cost (`adapters/look_sample.py`, SKILL.md step 2b). A blind viewer sees it before they do. Say that the film itself moves; the sample only shows the look.
2. They are told what the whole order would cost in that look: `python -B -X utf8 adapters/fal_media.py RUN`. It prints the cost for this run's number of films and formats and buys nothing.
3. On their yes, add to `batch.json`:

```json
{"art_style": "their own words choosing the look", "way": "clips", "look": "anime",
 "cost_yes": "their own words agreeing to the cost they were told", "spend_limit_usd": 20}
```

Two grades of maker. Without anything more: the cheap one (small, soft clips, good enough to try an idea). `"clips": "fine"`: the good one, full phone size, for a film that people will see. **Offer the good one first and say both prices** (`fal_media.py RUN --fine`).

`look` is one of the looks `look_sample.py` knows (anime, real footage, photos, 2d flat, 3d glossy) or their own words for another one. `spend_limit_usd` is the amount they agreed to. Without all of `look`, `cost_yes` and `spend_limit_usd` the batch does not start. Before a purchase that would pass the limit the batch pauses and says so; it is raised only on the user's word.

## How such a film is made

- **The same people and the same place in every clip.** Once per format two reference sheets are made, the people side by side and the place. When the brief holds a real picture of the brand's place, the place sheet is drawn from it. A blind viewer sees both before any film is made: nobody under 18, nothing wrong or rude, no letters, and really the look that was chosen. Two tries, then the batch stops and the user is told.
- **A first picture for every beat**, made from the two sheets. A blind viewer sees all of them beside the script. The wrong ones are made again and seen again, twice at most; only a picture a viewer passed ever becomes a clip. A picture costs a fraction of a clip, so mistakes are caught here.
- **One camera, one real spot.** A face and the front of the thing that person uses (a dashboard, a screen, a stove) point at each other, so no camera sees both. The first test had this wrong in every car shot. The writer is told, and the viewer asks of every picture where the camera stands.
- **What comes back looks the same.** The things a story turns on (a knob, a car) are drawn once per film on their own sheet, and every picture is made from it. The writer names who is in each picture and whether it happens at the brand's place, so no chef sits in the car and no resort stands behind a traffic jam.
- **Every picture is brought to life** as a clip with one simple action. The first clip of a film is bought alone and must be upright, or the batch stops there. A beat longer than its clip plays it slower, so nothing ever stands still. The good maker sells by the second, so each clip is as long as its beat (three seconds at least).
- **Without words, the sounds carry the film:** each beat gets the one to three sounds its actions make, at the moment they happen, and the music may turn with the story (`war`, then silence, then `warm`).
- **It may land on the real place:** `"landing": {"file": "assets/real.mp4", "from": 21.8, "seconds": 3, "speed": 0.38, "words": "beach resort in Goa"}` in `batch.json` joins a real clip of the brand after the last picture, with the name. Pick a stretch where no sign touches the edge. Only footage the brand allowed, without a guest's face or a child. It works in every look, also in 3D, and replaces the end card.
- Then the film goes the usual way: the narrator, captions and sound, render, the blind viewer of the finished film, fix or replace. A fix buys only the beats that caused the finding, and only the clip when the picture was right.
- Everything bought is kept by what was asked. A run started again buys nothing twice. A job counts from the moment fal takes it; when its answer is lost, the next try fetches that same job.

## What it costs (fal's own prices, read on 24 Dec 2026)

- A picture: 3.98 US cents (`fal-ai/nano-banana`, and `fal-ai/nano-banana/edit` with the two sheets).
- A clip: about 10 US cents, six seconds at 512P (`fal-ai/minimax/hailuo-02/standard/image-to-video`). At 768P the same maker takes about 27 cents a clip.
- A film of about 25 seconds has about 11 beats. With one picture and one clip in four made twice: about 2 US dollars a film. `fal_media.py RUN` prints the sum for the order.
- The good makers (`"clips": "fine"`): a picture about 8 cents (`google/nano-banana-3`), a clip 14 cents a second at 1080 by 1920 (`alibaba/happy-wan/prime/image-to-video`, half price until 14 January 2027, then 28). A film of 35 seconds with 13 beats: about 7 to 9 US dollars with a few shots made twice. Chosen by the owner from the same shot by three makers seen side by side (Kling 4.5: 24.6 cents a second).
- The narrator's voice is counted separately. The report lists every purchase under "Paid for".

## Not proven yet

- The first film with the good makers is being made (24 Dec 2026). How many clips a viewer refuses is open until then.
- A character who must look the same across formats: each format has its own sheets.

## Never

A child or anyone who looks under 18, a robot or mascot for an AI, another brand, letters or logos inside a picture, a famous person. The same dealbreakers as for every film, checked on the sheets, on the first pictures and on the finished film.
