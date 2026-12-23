---
name: blueai-shorts-maker
description: "Makes YouTube Shorts and Instagram Reels for any brand: finds formats that work right now, watches them closely, joins them with one true thing about the product, writes, gets blind reviews and builds the film in three.js on this computer. Use for 'make N videos for BRAND', format scouting, brand video ideas or scripts. Works with the brand-integration skill beside it. Uploads only at the very end, on the user's typed word, after they saw every title and caption."
---

# Blue AI Shorts Maker

One idea runs through everything here. Find what people already love to watch, understand why it works, learn the product, and join the two so the product is the reason the story turns. Ask of every film: **would a 12 to 15 year old understand it, and would a person like it?** A film that only copies a title, or only shows a feature, fails both.

Scripts keep the order, the records and the limits. Fresh readers who never saw the work judge it, and an answerer decides for the user. The user is asked at three moments and never in between: the order's questions at the start, the look and the voice once after the scout, and upload or cancel once the films are made.

## Before the first run

`python -B ready.py`, and `python -B ready.py --production` before making video. Fix what it lists with [README.md](README.md), then stop checking on later runs. Installs and downloads need the user's yes: offer to do the whole setup for them in one sentence, never read them a list of missing parts. If another folder on the computer already has the renderer, set its paths in `settings.json` instead of installing again.

## The order comes first

**Standing notes.** What the owner has said that holds for every video of a brand (which platforms, which language, what never to do) is kept in `state/brand-notes/`, one file per brand named in small letters with hyphens (`sunny.md` also covers "Sunny Stays Goa"), one dated line each. `state/brand-notes/_all.md` holds what the owner said for every brand. `order RUN` puts those notes on every answer it gives. A notes file may also hold machine lines (a third, `- deliver: {...}`, says where step 5 uploads to), `- order: {"platform": "instagram", "market": "India, Hinglish"}` and `- batch: {"voice": "...", "voice_yes": "...", "speed": 1.1}`: the order fills those answers in by itself, writes the run's `batch.json` from the second, and says what it took (`from_notes`). When the owner settles such a thing, write the machine line too. Follow them, never ask what they already answer, and say at once when a request goes against one. The skill learns a brand by itself from the brand's public pages: never ask the user for a folder of photos, links or results it can find. Whenever the owner states such a thing, in any chat, add the line to that file in the same turn, in their own words with the date: a fact said once must not depend on anyone's memory. A new brand starts its file with the first such thing the owner says.

Whatever the user asks, one video or a hundred, a new brand, a link, a style: pick a short run name and write `runs/RUN/order.json` with **only what they said**, never a guess ([fields](references/order.md)). Then run

`python -B -X utf8 scripts/shorts.py order RUN`

and do what it returns, until it says GO:

| It says | You do |
|---|---|
| ASK | Ask its questions with its options, all at once. They fit what this computer really has. The user may answer in their own words |
| NEED | Get that one fact or watch that clip |
| PLAN | Show the plan and what can change, in the chat, in full. Wait for a clear yes. A changed wish gives a new plan. More films for a brand that was scouted in the last 30 days: a new run whose order names that run under `scout_from` (with `formats_from` `fresh`), so nothing is searched or watched again |
| GO | Start the run below |
| PICK | More than 10 films only. Take the scout's best formats in its order, write them to `formats.json` with the plan's yes as `words`, and go on. Ask only if the user said they want to pick |
| PARTS | More than 10 films become one small run per format. Shows each part and which is next |

Say it in the user's language, not in field names. "You decide" is an answer too: put those words in `decide`. After the yes the scripts hold the run to it. Never change it alone.

**The user is asked at three moments, and never in between.** At the start: whatever `order RUN` prints as questions (platforms, how many, language, product and the like), never one of your own. After the scout, once: which art style, with the looks that work pointed out (see Looks, under Reporting), and in the same message the voice, when the standing notes do not already settle it (step 2c). At the end, once: upload or cancel (step 5). Everything in between is decided here, the way the user would decide it ([taste](references/taste.md)), and told in the report at the end. The only things that still go to the user: a sign-in, an install or download, spending money, and a brand fact nobody can find.

## The run

Three steps to prepare, then one command that makes every film.

| Step | You write in `runs/RUN/` | How |
|---|---|---|
| 1. Scope | `brief.json` (the order writes `request.json`) | [the brief](../brand-integration/references/records.md): 15 sourced facts, for a game also 8 recorded moves (before, action, result, limit). The brief also carries `"language"`, the order's language word for word ("Hinglish" gives a Hindi narrator and Roman captions) |
| 2. Scout | `fresh.json`, `recommendations.json` (the order writes `saved.json` and `reference.json`) | [Scouting](references/scouting.md). Search all three areas. **Watch** two clips of every format worth using: `adapters/watch.py URL URL`. Then `scout RUN`, write `recommendations.json`, `recommend RUN` |
| 2b. Art style | `batch.json` | The one question after the scout, before any `order RUN` that makes parts (parts copy `batch.json`). `advance RUN` writes `.work/advice.json`: read `looks_seen_working` and each recommended format's `look` there. Tell the user in a few lines what the scout found working and in which look, and what it did not find. This skill makes two looks today: 3D plain and 3D high fidelity (the nearest it has to "3d glossy"). Every other look (real footage, photos, anime, 2d flat, screen recording) is not built here. For one of those that the scout saw working, or that the user names, offer one small sample picture: write `looks.json`, `python -B -X utf8 adapters/look_sample.py RUN` prints the cost and makes nothing, tell the user that cost, and on their yes put their words in `looks.json` as `cost_yes` and run it with `--make`. A blind viewer sees each picture before the user does. Say with every sample that films in that look cannot be made here yet. Ask which look, once, and write the user's own words into `batch.json` as `"art_style"` (plus `"grade": "high"` for high fidelity): the batch will not start without it. If they choose a look that is not built, stop after the scout and say so in the report: never make it in 3D instead unless they say so. A format whose clips were real footage may be built in 3D once the user was told that and chose 3D. When the standing notes already give the look, write that note into `art_style` and do not ask |
| 2c. Voice | `batch.json` | The narrator is the free local voice unless the brand's standing notes name another, or the user asks for a better one. A bought voice (ElevenLabs through fal.ai, about 5 US cents a film) is picked by ear, once per brand: write `voices.json` with a few lines of a real script and two to four voices, `python -B -X utf8 adapters/voice_sample.py RUN` prints the cost and makes nothing, tell the user, and on their yes run it with `--make` and send them the files. Their pick goes into the brand's standing notes and into `batch.json`: `"voice": "fal:eleven-v3:NAME"`, `"voice_yes"`: their own words, `"speed"` (1.1 is usual), and `"spend_limit_usd"` when they named a limit. The batch refuses a bought voice without `voice_yes`. Ask about the voice together with the art style, never as a third question |
| 3. Direction | `choices.json` | Take the scout's first recommendation for each film, `"by": "delegated"`, `"authority"`: the user's yes to the plan. Do not ask |
| 4. Films | nothing | `python -B -X utf8 scripts/shorts.py batch RUN`, in the background. [What it does](references/batch.md) |
| 5. Deliver | nothing | When every batch of the order is DONE: `python -B -X utf8 adapters/deliver.py RUN [RUN ...]` prints every film with the title and caption it would go out with. Show the user that list and ask one thing: upload or cancel. Upload: the same command with `--upload --yes "their words"` (a dry run first, the upload, every film read back, the team's list marked shared). Cancel: `--cancel` (nothing goes out, rows claimed for these films are marked dropped). `--claim --yes "their words"` writes the films into the team's list as built without uploading; run it only when the user asked for it or the brand's deliver line says `"claim": true` (then right after the batch, before the upload question). Where it uploads to comes from one private line in the brand's standing notes (`- deliver: {...}`, see the top of the adapter); without it this step only shows the list. An upload cannot be undone |

Steps 1 to 3: after each file you write, call `python -B -X utf8 scripts/shorts.py advance RUN`. It says what is needed next. Stop calling it as soon as `runs/RUN/binding.json` exists, and start step 4. With more than 10 films, run step 4 once for each part, one after another.

The first film of a format builds that format's stage (its cast, props, set and moves) and keeps it in `state/stages/`. The stage then gets a board: the list of what it can draw, tested once. Every later film of that format, in this run and in later ones, is no longer coded: a writer sends a short shot list (who is where, which move, when, what the camera must see) and a tested player draws it (`references/shots.md`). Its idea and script are written for what the stage already has: its cast, props and moves, plus at most one simple new thing. That is why the other films of a new format wait with their scripts until the first film has left its stage.

Two things the batch takes from the brief. **Language:** when `language` says Hindi or Hinglish, the narrator is a free Hindi voice and the captions are the lines in Roman letters. **Real pictures:** when the product is a real place or thing, save its own pictures while you research it: `python -B -X utf8 adapters/brand_photos.py RUN "IMAGE-LINK::what it shows" ...` (up to eight, only from the pages the brief's facts were read from). What is found during the research for a brand may be used for that brand's own videos; the answerer clears it and nobody is asked. The command writes them into the brief's `assets` and says in its answer what it took. Never a creator's, a news site's or another brand's picture. A film may then show one, only as a thing inside the drawn world, never as a card and never as its ending. Old campaign results say what was already made and which number to beat; they never choose the format, the scout does.

Step 4 writes ideas, scripts, voice, scenes and films, has them read and watched by fresh blind readers, and lets the **answerer** decide every finding: ship, fix or replace. A film that cannot pass is replaced by a new idea, so the number asked for is the number delivered. It asks nothing and it never stops for a yes. When it ends, read `runs/RUN/films/report.md` and tell the user what it says: how many films, where they are, what was decided for them, what nobody checked.

- PAUSED: nothing is broken, it used up its number of jobs. Start the same command again.
- SHORT: some films are missing. Start the same command again once: it only makes what is missing. If it is short again, tell the user how many and why.
- STOPPED: start the same command again once. If it stops the same way, a part of the skill is broken. Tell the user the fault in one line. **Never edit the skill's scripts, rules or tests during a run.** That is a separate job, with its tests, that the user starts.
- A surprise line ("Oh look. A log.") gets a pause before it and a slower read, and the picture holds still and then reacts. The script marks it. If the user says a line sounded flat, that is the place to look.

The old step-by-step way (`advance` after the binding, `accept`, the blind review queue) still works for a single film the user wants to steer by hand. It is not used for "make N videos".

## Rules that do not bend

- **Honest.** Nothing the film implies about the product may be untrue. Jokes may exaggerate feelings and sizes, never what the product does. No product claim in a title or description unless the brief clears it.
- **What may ship is decided in one place, [taste](references/taste.md).** A script a young reader cannot follow, or the fact checker did not clear, is never built. Whether it is liked and makes curious is the answerer's call. The dealbreakers listed there are never shipped, whatever else is good. A film is fixed or replaced, never left as a gap.
- **Watched, not guessed.** A format nobody watched here cannot be used. Titles and view counts explain nothing.
- **No end card, no sales line, no spoken brand name.** The name sits on something in the story, with the word for what it is.
- **The number asked for is the number delivered.** Nobody approves scripts or films on the way. The readers and the answerer do, and the report says what they decided.
- **The user decides** on paid voices, paid pictures and uploads. An upload happens only in step 5, on the user's typed word, after they saw titles and captions. The only thing this skill ever pushes is the team's list file in that step; it never commits or pushes itself or a run. Never invent a receipt, a source or an approval.
- **A run never changes the skill.** A fault of the skill is reported, not repaired on the way.

## Reporting

Short and plain: what was found, what was chosen and why, what is waiting on the user. Show the film, not the paperwork. Say what was not checked.

**Looks.** This skill draws in code, in 3D toon, in two grades: plain (quick, shows its seams) and high fidelity (the same style drawn with care, true to the character, about twice the render time: `references/high-fidelity.md`). The user picks the grade at the art style question; write `"grade": "high"` into `runs/RUN/batch.json` for the second. 3D is the default, not the only look that works. After every scout, say for each format worth using which look its watched clips have (in the scout's own words: 3d plain, 3d glossy, 2d flat, anime, real footage, photos, screen recording, mixed) and whether this skill can make that look today (3d plain: yes; 3d glossy: as high fidelity; the others: no). Where a look it cannot make is the one that works, say so plainly, show a sample picture of it if the user wants one (`adapters/look_sample.py`, cost first), and name what films in it would take (a paid picture and clip maker), so the user can choose. Never quietly turn an anime or a realistic format into 3D toon. Offer a look as "working" only when the scout watched it working: it is in `looks_seen_working`, which `recommend RUN` prints from the `look` of each recommended format. Say also what is not there (for example: no anime was found). A look the user names themselves stays an option and is called their own suggestion. A fresh reader or a blind viewer is a separate agent (the Agent tool, or `claude -p`) that gets only the thing to judge and the question, never this conversation. A sample picture of a look, and the first frames of a new character, go to a blind viewer before the user sees them: someone who knows nothing says how a thing is held, whether the limbs look natural for this character, whether anything cuts through anything, and whether any shape looks rude. Show the user only what passed, and say what the viewer saw.
