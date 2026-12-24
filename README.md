<img src="https://raw.githubusercontent.com/arpityadav-bst/arpityadav-bst/main/art/banner-blueai-shorts-maker.webp" width="100%" alt="Blue AI Shorts Maker: a brand and a number in, finished Shorts and Reels out" />

**[Watch what it makes](https://appyships.pages.dev/work/shorts-maker)** &nbsp; **[More of my work](https://appyships.pages.dev)**

A skill for Claude Code or Codex that makes short videos for a brand. It finds formats that work right now, watches them, joins them with something true about the product, has the script judged by fresh readers, and builds the film in three.js on your own computer. The free setup needs no paid account besides the app you already use. It uploads only at the very end, on your typed word, after you saw every title and caption, and only when your notes say where to. In Codex the order, the scout's checks and the step by step way work; watching clips and the whole batch (its writers, readers and viewers) call the `claude` command, so finished films need Claude Code.

## Install

You need Python 3.10 or newer and Git to begin. FFmpeg, [Node.js](https://nodejs.org), the renderer and the free voice are installed by the skill itself. Film making is set up for Windows. Scouting, ideas and scripts run anywhere.

Two skills, side by side. For Codex use `.codex` instead of `.claude`.

```sh
git clone https://github.com/arpityadav-bst/brand-integration.git "$HOME/.claude/skills/brand-integration"
git clone https://github.com/arpityadav-bst/blueai-shorts-maker.git "$HOME/.claude/skills/blueai-shorts-maker"
```

Then start it. The skill looks at what your computer has, offers to download the rest in one go and does it on your yes. By hand, from the `blueai-shorts-maker` folder:

```sh
python -B -X utf8 setup.py
python -B -X utf8 setup.py --yes "yes, install it"
```

READY means ideas, scripts and films all work. What it installs is listed in the [renderer notes](renderer/README.md).

## Your first run

Start a new session and say, for example:

> Use blueai-shorts-maker. Make 2 YouTube Shorts for BRAND. Stop at the ideas.

It tells you what it already has, asks what you left open with real options, shows a short plan and waits for your yes (say "you decide" and it goes on by itself). Then it keeps to that plan. It asks once more after the scout, which art style to draw in and which voice, and then runs to the finished films without a question: test readers and a blind viewer check every script and film, and what they find is decided the way you would decide it. The report at the end says what was decided.

What it needs from you is the product's public page and anything you may use freely. It works from public sources otherwise, and no recordings are required.

Other ways to ask, all fine:

> Make 1 YouTube Short and 1 Reel for Audi's latest car.

> Make 2 YouTube videos for Neuphoria like this one: LINK

> Fresh scout, make 100 videos for Neuphoria.

> Make 5 Reels for BRAND, you decide everything.

A new brand is scouted first. A link becomes the format, no scouting. For more than 10 films you choose where formats come from and how many, then each format is its own small run, and a film that cannot pass is replaced, so a stuck film never stops another. The first film of a format is built by hand and takes longest; the films after it are played from short shot lists on the stage it left.

## Good to know

- Past results need no file: give your YouTube channel link, or paste titles and views.
- `formats/` holds formats we already watched, with dates, so nobody starts from zero. One so far.

- Neuphoria, a game, has ready characters and scenes in `brands/` and `templates/`. A new brand starts with its own simple shapes, and every piece made is kept for the next film.
- Food, clothes, home goods and similar products use the category `general`. A bank, a health snack or a beer works too: the truth check is then stricter about promises. An app that only counts what somebody spends is `software`.
- Runs, briefs and films stay in `runs/`, which Git ignores. Never commit client material.
- If this folder, the other skill or the renderer live somewhere else, copy `settings.example.json` to `settings.json` and set the paths.
- Sample pictures of looks the skill does not draw (real footage, photos, anime, flat 2D, glossy film 3D, screen recording) and films made in such a look are what needs a fal.ai key (they cost money, and nothing is bought before you say yes to the amount): set `FAL_KEY` in the environment, or `"fal_env"` in `settings.json` to the file that holds it. The same key buys a better narrator's voice when you choose one (about 5 US cents a film). Without a key everything else works, with the free voice. `"registry"` in `settings.json` names your team's shared list of videos (JSON lines), so no idea repeats one. At the upload step that list gets a row for every film, and the change is committed alone and pushed, as such lists ask. A picture costs about 4 US cents and is made only after you said yes to the cost.

How it works inside: [the skill](SKILL.md), [scouting](references/scouting.md), [selection](references/selection.md), [production](references/production.md), [execution](references/execution.md).

## Tests

```sh
python -B -X utf8 tests/offline.py
```
