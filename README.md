# Blue AI Shorts Maker

A skill for Claude Code or Codex that makes short videos for a brand. It finds formats that work right now, watches them, joins them with something true about the product, has the script judged by fresh readers, and builds the film in three.js on your own computer. The free setup needs no paid account besides the app you already use. It never uploads anything. In Codex everything works except watching clips and the automatic readers, which call the `claude` command.

## Install

You need Python 3.10 or newer, Git, [FFmpeg](https://ffmpeg.org) and, for making films, [Node.js](https://nodejs.org). Film making is set up for Windows. Scouting, ideas and scripts run anywhere.

Two skills, side by side. For Codex use `.codex` instead of `.claude`.

```sh
git clone https://github.com/arpityadav-bst/brand-integration.git "$HOME/.claude/skills/brand-integration"
git clone https://github.com/arpityadav-bst/blueai-shorts-maker.git "$HOME/.claude/skills/blueai-shorts-maker"
python -m pip install -U yt-dlp
```

Check it from the `blueai-shorts-maker` folder:

```sh
python -B ready.py
```

`"missing": []` means ideas and scripts are ready. For films do the one-time [renderer setup](renderer/README.md) and run `python -B ready.py --production`.

## Your first run

Start a new session and say, for example:

> Use blueai-shorts-maker. Make 2 YouTube Shorts for BRAND. Stop at the ideas.

It asks for what it needs, looks for formats, shows what it found and stops where you said. To go on, say so. You see the script before a voice is made, and the film before anything counts as finished.

What it needs from you is the product's public page and anything you may use freely. It works from public sources otherwise, and no recordings are required.

## Good to know

- Neuphoria, a game, has ready characters and scenes in `brands/` and `templates/`. A new brand starts with its own simple shapes, and every piece made is kept for the next film.
- Food, clothes, home goods and similar products use the category `general`. Health, money, alcohol and gambling stop until a person clears them.
- Runs, briefs and films stay in `runs/`, which Git ignores. Never commit client material.
- If this folder, the other skill or the renderer live somewhere else, copy `settings.example.json` to `settings.json` and set the paths.

How it works inside: [the skill](SKILL.md), [scouting](references/scouting.md), [selection](references/selection.md), [production](references/production.md), [execution](references/execution.md).

## Tests

```sh
cd tests && python -B -X utf8 -m unittest
```
