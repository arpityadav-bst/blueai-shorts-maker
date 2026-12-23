# The batch: every film of a run, without a question

`python -B -X utf8 scripts/shorts.py batch RUN [--lanes 6] [--only ig-01,yt-02]`

Run it in the background, right after the formats are bound (`binding.json` exists). It prints one JSON object at the end. While it runs, look at `runs/RUN/batch/state.json` if asked how far it is. Do not help it, do not answer for it, do not edit its files.

## What it does

| Step | Who | How many jobs |
|---|---|---|
| Ideas, twice as many as films | one writer per format | 1 per format |
| Choose and rank, compare with earlier films | the picker | 1 per format |
| Script, timed from the real voice | one writer per film, side by side | 1 per film |
| A 13 year old reads all scripts, a checker compares them with the true facts | two readers per ten scripts | 0.2 per film |
| Voice | the computer: the free voice, or a bought one the user chose (SKILL.md, step 2c) | none |
| The first film of a format: a scene coded by hand, which looks at its own frames and fixes them, three rounds at most. It also writes the format's stage (cast, props, set, moves), kept in `state/stages/BRAND/FORMAT/` | one scene writer. The other films of that format wait until this first one passed its viewer. If it is replaced, the next one of the format builds the stage | 2 to 4 |
| The board of that stage, once per format: the list of what the stage can draw, tested with a film that shows every kind, pose and walk ([board.md](board.md)) | one writer, who sees the test frames and fixes them, twice at most | 2 to 9 per format |
| Every later film of the format: a shot list, not code ([shots.md](shots.md)). Who is where, which pose, when, and what the camera must see. The computer checks every name and rule and sends what is wrong back, then the player draws it and frames each shot clear of the app's buttons | one shot writer per film, side by side, who gets back by rule what is cut, under the buttons or under the captions, and then looks once at the drawn frames | 2 to 4 per film |
| Safe area, sound cap, build, render | the computer | none |
| A viewer who knows nothing watches the film | one per film | 2 per film |
| Titles and descriptions | one writer for all | 1 per twenty films |

A finding goes to the **answerer**, who decides for the owner from [taste.md](taste.md): ship, fix or replace. Two fixes at most, for a script and for a film. Then the next idea takes the film's place, and when the spares run out new ideas are written. A film gives up after four ideas, or sooner when no usable idea can be written for it. The report says which. Dealbreakers are never shipped, and a script the young reader could not follow or the fact checker did not clear is never built.

It ends with DONE, SHORT (films missing, the report says why), PAUSED (out of jobs, nothing broken) or STOPPED (the same fault on three films, or a job every film needs failed twice). After any of the last three, the same command goes on where it stopped.

## What comes out

- `runs/RUN/films/`: one file per film, `posting.json` (title, description, hashtags, length), `report.md`.
- `report.md`: films made, clock time, jobs per film, every decision the answerer took, every fault, what nobody checked.
- `runs/RUN/batch/`: everything else. `jobs.jsonl` has one line per AI job with its seconds and tokens.

## Rules

- **No question on the way.** If the batch needs something only a person has, it was missing from the order or the brief. Fix that there, not in the middle.
- **Never edit the skill during a run.** A fault is written to `faults.jsonl`. A film that is replaced by its next idea is not a fault. If the batch stops the same way twice, the skill is fixed in a separate job with its tests.
- **An order where the user asked to approve every script** is refused by the batch. That order is made the step by step way.
- **A format whose board could not be made** keeps the coded way for every film (slower, same checks). The reason is in `faults.jsonl` and in `state/stages/BRAND/FORMAT/board.failed`. Delete that file to let the next batch try again.
- **Voice.** The free local voice, unless `batch.json` names a bought one with the user's `voice_yes` (SKILL.md, step 2c). A bought voice is written down line by line in `batch/spend.jsonl`, the report says what it cost, and with `spend_limit_usd` the batch pauses when it would go over. On the newest model (`eleven-v3`) each spoken beat may carry `act`: the same words with a feeling mark in square brackets and one "…" for a breath on the line that lands. A mark that changes a word, is not on the list, or a pause inside an ordinary sentence is dropped by rule, and the plain line is spoken. A beat without words lasts 1.2 seconds at most.
- **Another voice for a run that exists:** `python -B -X utf8 scripts/batch_voice.py RUN VOICE [--yes "the user's words"] [--speed 1.1] [--act] [--rewrite "NOTE"]`, with the batch stopped (`--yes` for a bought voice the run did not have yet). It keeps scripts and shot lists, speaks every line anew, times the beats from the new voice and sets built films to be built again. `--act` has a voice director mark every line; `--rewrite` sends every script back to its writer once with the note.
- **Stopping a running batch:** make the empty file `runs/RUN/batch/stop`. It ends after the jobs in hand with PAUSED and goes on with the same command. Never end its process by hand.
- **Language.** A brief whose `language` says Hindi or Hinglish gets a Hindi narrator. The script writer writes every line twice: `say` in Roman letters (the caption) and `voice` in Devanagari (what is read), as whole spoken sentences with their joining words, never a sound as a spoken word. The speech check listens in Hindi with the speech model `medium` (about 1.5 GB) and compares by sound, not by spelling, because speech to text spells Hindi its own way. A batch never fetches it: when it is missing the batch says so before it makes anything, with the one line that fetches it once the user has agreed. Every other brief is read in English.
- **Real pictures.** Saved with `adapters/brand_photos.py` during the brief (the brand's own pictures, cleared by the answerer by the owner's standing rule). Pictures of the product in the brief's `assets` (type `property` or `photo`; `verified`, `permitted` and `cleared` true and not expired; the platform listed; `sha256` of the very file, which lies inside the run folder; a plain name; and `shows`: what is in it) may appear in a film, only as a thing inside the drawn world (a framed picture, a phone, a postcard, a window). A film never ends on one and it is never a card with words. Whether one is used is the story's choice.
- **Nothing leaves the computer** in a batch. No upload, no registry claim, no post: that is the deliver step afterwards (SKILL.md, step 5), on the user's typed word.
- **What already exists.** The idea picker is shown this skill's own films of the brand, the run's `used-ideas.md`, the other parts of the same large order, and the team's shared list of videos when `settings.json` names it under `"registry"` (a JSON-lines file with id, concept, hook, status). A list that is named but cannot be read stops the batch. Parts of one order are best made one after another; side by side they see each other's ideas each time new ideas are written, not the ones written at the same moment.
- **Titles and captions** are written when a film is done and written again when its idea or its script changes.
- Report times and jobs as they were measured, never as a promise for the next batch.

## Settings

`runs/RUN/batch.json`: `{"lanes": 6, "voice": "am_puck" (Hindi: "hm_omega", "hm_psi", "hf_alpha", "hf_beta"; bought: "fal:eleven-v3:NAME" or "fal:multilingual-v2:NAME" with "voice_yes"), "speed": 1.1, "spend_limit_usd": 5, "art_style": "the user's words", "models": {"writer": "opus", "reader": "sonnet"}, "effort": {"scene": "medium"}, "max_jobs": 200}`. `art_style` is always needed (the user's words on the look, step 2b), `voice_yes` with a bought voice. Everything else is optional and set only when the user asks. `effort` sets how hard one kind of job thinks (low, medium, high), by the job's name in `jobs.jsonl`. `models` takes a job's name too, for example `"scene": "sonnet"` or `"shots": "sonnet"`. `"grade": "high"` draws the run in the high fidelity grade of 3D ([what that is](high-fidelity.md)): a format then has a second stage of its own, built once with more care, and every film on it renders about twice as long. `"looks": 2` gives the shot writer a second look at its drawn frames (one is the rule).
