# The first run, on one page

For somebody with a new computer, or a brand this skill has never made a film for.

## What you need

- A Windows computer. Scouting and ideas run anywhere, scripts and films only there.
- Claude Code, signed in. For the search, the desktop app with its own browser: the search looks at YouTube and Instagram there. Without an Instagram sign-in it looks at Shorts instead and says so.
- About 3 GB of space, and 1.5 GB more for films spoken in Hindi. `setup.py` downloads everything on your yes and ends with a ten second film. READY means that film exists.
- About fifteen true facts, best from the product's public page. With no page, or a thin one, take them from the packaging, the manual, a shop's page or your own written answers, each with where it comes from. A fact nobody can point to is left out. Copy the shape of [the toothpaste brief](references/examples/brief-product.json) or [the app brief](references/examples/brief-app.json): both are invented and complete.
- One or two real seconds of the thing itself, if there are any, for the end of the film.

## Start small

Say "Make 1 YouTube Short for BRAND, from formats already watched". One film in one format is the quickest way to see everything once. For a larger first order the skill itself offers three films first.

## How long it takes

The first film of a new brand is the slowest there is: its people, things and place are drawn from nothing. Every later film of the same format reuses them.

| What | Measured |
|---|---|
| The ten second film of the setup | under half a minute |
| The first film of a new brand on a new setting, the search not counted | two hours: half an hour for the idea, the script and the drawing, the rest for its own looks, the viewers and two mendings. Ten more minutes make its setting ready for the next film |
| The same with a full search of five hunts | not measured yet: it needs a real new brand. Plan a few hours, with you nearby for a sign-in |

Films use your Claude plan, no extra money. When the plan's 5 hour limit is reached the batch waits and goes on by itself. At any other limit it says PAUSED: start the same command again after the time it names.

## What the film ends on

| Your brand is | The last picture can be |
|---|---|
| a place | a clip of the place |
| a thing you hold | the real thing in use, in a hand |
| an app or a site | a clean recording of its real screen doing what the story turned on: no person's data, no store badge, no web address |
| a service | its real result, never a made-up review |

With no such clip it ends on a real photo, or, without one, on its own story, and that is fine.

## Where people get stuck

- **The brief says HOLD.** It names one fault at a time. Mend it and run the check again.
- **"Plain or high fidelity?"** Look at the sheet of pictures that comes with the question, not at the words.
- **"Which look?"** First you say three.js (drawn here, no extra cost) or a bought look. Then comes one picture with numbered looks: say the number. A look that is greyed out on it is not ready and cannot be picked yet.
- **A film exists and nothing is uploaded.** Uploading needs one `- deliver:` line in the brand's notes, which only your team can fill in. Without it the films lie in `runs/RUN/films`, with their titles and captions in `posting.json`, to be posted by hand.
- **"Works in" languages.** The narrator speaks English, Hindi and Hinglish.
- **Something the brand must never show or say.** Tell the skill once. It writes that into the brand's notes and never asks again.
