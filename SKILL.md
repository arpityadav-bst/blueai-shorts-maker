---
name: blueai-shorts-maker
description: "Makes YouTube Shorts and Instagram Reels for any brand: finds formats that work right now, watches them closely, joins them with one true thing about the product, writes, gets blind reviews and builds the film in three.js on this computer. Use for 'make N videos for BRAND', format scouting, brand video ideas or scripts. Works with the brand-integration skill beside it. Never uploads or publishes."
---

# Blue AI Shorts Maker

One idea runs through everything here. Find what people already love to watch, understand why it works, learn the product, and join the two so the product is the reason the story turns. Ask of every film: **would a 12 to 15 year old understand it, and would a person like it?** A film that only copies a title, or only shows a feature, fails both.

Scripts keep the order, the records and the limits. You do the creative work. Fresh readers who never saw your work judge it.

## Before the first run

`python -B ready.py`, and `python -B ready.py --production` before making video. Fix what it lists with [README.md](README.md), then stop checking on later runs. Installs and downloads need the user's yes: offer to do the whole setup for them in one sentence, never read them a list of missing parts. If another folder on the computer already has the renderer, set its paths in `settings.json` instead of installing again.

## The order comes first

Whatever the user asks, one video or a hundred, a new brand, a link, a style: pick a short run name and write `runs/RUN/order.json` with **only what they said**, never a guess ([fields](references/order.md)). Then run

`python -B -X utf8 scripts/shorts.py order RUN`

and do what it returns, until it says GO:

| It says | You do |
|---|---|
| ASK | Ask its questions with its options, all at once. They fit what this computer really has. The user may answer in their own words |
| NEED | Get that one fact or watch that clip |
| PLAN | Show the plan and what can change, in the chat, in full. Wait for a clear yes. A changed wish gives a new plan |
| GO | Start the run below |
| PICK | Show the scouted formats, best first. The user chooses |
| PARTS | More than 10 films become one small run per format. Shows each part and which is next |

Say it in the user's language, not in field names. "You decide" is an answer too: put those words in `decide`. Every recommendation is taken, you show the plan and go on without waiting. After the yes the scripts hold the run to it. Never change it alone. If the scout cannot give what was agreed, say so and ask.

## The run

Every step is `python -B -X utf8 scripts/shorts.py ACTION RUN [SLOT]`. After each file you write, call `advance RUN`. It says exactly what is needed next. Do that, nothing more. `status RUN` only looks.

| Step | You write in `runs/RUN/` | How |
|---|---|---|
| 1. Scope | `brief.json` (the order writes `request.json`) | [the brief](../brand-integration/references/records.md): 15 sourced facts, for a game also 8 recorded moves (before, action, result, limit) |
| 2. Scout | `fresh.json`, `recommendations.json` (the order writes `saved.json` and `reference.json`) | [Scouting](references/scouting.md). Search all three areas. **Watch** two clips of every format worth using: `adapters/watch.py URL URL` |
| 3. Direction | `choices.json` | Show the scout. The user picks, or says you may |
| 4. Ideas | replies to the smart, clever and crazy tickets, `picks.json` | [selection](references/selection.md). A game idea needs a choice, a move and what it changed |
| 5. Scripts | `SLOT/versions.json` with A, B, C | Keep the watched format's rounds and length. Time spoken lines with `adapters/voice.py measure FILE` first |
| 6. Fixes | `resolutions.json`, `director.json`, `plan.json`, `promise.json` | [execution](references/execution.md) |
| 7. Script to the user | `SLOT/script-yes.json` when it asks for it | Always show the winning script in full. Go on with the free voice, unless the user wanted to approve every script. A paid voice always waits for their yes |
| 8. Voice, scene | `voice.wav`, `scene.json` | [production](references/production.md). `adapters/voice.py make`, then drafts, then the sample |
| 9. Film | nothing | `advance RUN --media`. Show the film. `accept` only with the user's own words |

Blind readers wait in the queue at steps 4 to 9. In Claude Code run `adapters/claude_reviews.py RUN --once` in the background after `advance`, until nothing is ready. Another app uses its own fresh sessions, see [independent reviews](../brand-integration/SKILL.md#independent-reviews).

## Rules that do not bend

- **Honest.** Nothing the film implies about the product may be untrue. Jokes may exaggerate feelings and sizes, never what the product does. No product claim in a title or description unless the brief clears it.
- **Hard stops.** A script that no reader is curious about, a child cannot retell, or nobody would like, does not get made.
- **Watched, not guessed.** A format nobody watched here cannot be used. Titles and view counts explain nothing.
- **No end card, no sales line, no spoken brand name unless asked.** The name sits on something in the story.
- **One pass.** One creative repair and one mechanical repair per film, plus up to two staging rounds for what the picture shows. Then `drop RUN SLOT --reason` and take the next idea. The first film of a platform cannot be dropped, it sets the standard.
- **The user decides** on paid voices, paid pictures, other methods, uploads and acceptance. A HOLD is a finding, never something to work around. Never invent a receipt, a source or an approval.
- **One render at a time.** The scripts take the lock. If it says busy, wait.
- A film already open finishes with the version that started it. After an update to these scripts use `adapters/carry_over.py`.

## Reporting

Short and plain: what was found, what was chosen and why, what is waiting on the user. Show the film, not the paperwork. Say what was not checked.
