# The order

`runs/RUN/order.json` holds what the user said. Copy `references/examples/order.json`. Write only what they said, leave everything else out: `order RUN` asks for it. `brand` and `said` are always needed.

| Field | Value |
|---|---|
| `brand` | The brand or game |
| `said` | The user's sentence, word for word |
| `videos` | `{"youtube": 2, "instagram": 1}`. No platform named: `{"any": 100}`. No number named: `{}` |
| `references` | `[{"link": "..."}]` or `[{"style": "their name for it"}]`. Link and style may both be given. `means` holds the answer about an unknown style |
| `formats_from` | `fresh`, `known` (already watched), `known+fresh`, `campaign` (their own past results), `fresh+campaign`, `known+campaign`, `reference`, `reference+fresh`. "Fresh scout" said by the user is `fresh` |
| `formats` | How many different formats. Left out, the order suggests them by its own rule (one for each film up to 3 films, fewer when fewer formats have been watched for that platform, 3 under 30, 4 under 50, 5 under 60, then one for every ten) and never more than ten. It is never asked: the plan shows the number and the user can change it there. A higher number is used only when the user names it themselves |
| `split` | How many films from each source, when the user said it: `{"reference": 1, "fresh": 3}`. With two platforms `{"youtube": {...}, "instagram": {...}}`. Left out, they are shared evenly and the plan says how |
| `product`, `product_source` | The exact product, and the page that proves the name, best the brand's own. "Latest car" goes in as said, the order asks for the real name |
| `market` | Country and language |
| `look` | How the product appears, asked for a new brand |
| `stop` | `scout`, `ideas` or `films`. "Make" means `films`. After `ideas` the batch lists the picked ideas; when the user wants the films too, `shorts.py extend RUN --to production --words "their words"`, then the look and the voice, then `batch RUN` again, which builds those ideas |
| `results` | Where their past results are, per platform: `{"youtube": "their channel link", "instagram": "the pasted titles and views"}`. A channel link is read with `adapters/channel_results.py` |
| `scripts` | `wait` only when the user says, unasked, that they want to approve every script. That switches to the slow step by step way. Left out, the batch has every script read by a test reader and a fact checker and asks nobody |
| `shape` | The kind of set, only when the user named one: `test` (every film another story), `variations` (one film told in other ways), `series` (the same people come back), `stock` (films for many weeks). Left out, the plan says `test` while the brand has no posted results. Variations and a series use one format |
| `first_set` | `no` when the user does not want the small set first. The plan offers it by itself for more than 3 films, while no film of the brand (or none in the chosen look) was finished on this computer |
| `same_story` | `true` for one story made for two platforms, each in a format of its own |
| `end_card` | `no` or `yes`. Asked with the other questions, `no` is recommended: the owner finds a card salesy, and the brand is meant to be remembered through its job in the story. `yes`: code adds a two second card after each film's story: a real photo of the brand as a postcard when the brief has one, the brand's name and what it is, nothing else |
| `decide` | The user's words when they leave a choice to you |
| `decide_covers` | What those words cover, a list from `formats`, `voice`, `look`, `all`. "You decide" about everything is `["all"]`; "you choose yourself if they need voice or not" is `["voice"]`. Never more than they said: the rest is asked, and only `all` counts as their yes to the plan |
| `campaign` | A name for this set, only when the user has one |
| `scout_from` | The name of an earlier run of the same brand whose fresh scout, not older than 30 days, this order takes over (with `formats_from` `fresh`): its scout file, its advice, its brief, the look and the voice are copied and nothing is searched or watched again. A yes to money and its limit are never taken over: ask again for a bought look. Use it for a second order soon after the first |
| `agreed` | `{"plan": "the id shown", "words": "their yes"}`. Only words the user really typed after seeing the plan. Left out when `decide_covers` holds `all` |

**Formats age.** A watched format is offered for 30 days as it is, from then on with "may be tired by now", and after 60 days without anybody seeing it work again it is taken out of the offer and named as such. A fresh scout that finds it still working puts it back with new clips, and what the scout finds new takes its place.

**Changing it.** Before the direction is bound, change a field and run `order RUN` again: it shows the new plan and asks for a new yes. After that this run stays as agreed, and a new wish is a new run. A large order may still grow: raise `videos` and `formats`, get the yes, and it offers what is left from the scout, or says that more must be scouted.

**Large orders.** Over 10 films, the main run only scouts. Then `order RUN` offers the formats. Write the picks in formats.json as it shows: the best formats in the order shown (it asks for `shorts.py trial RUN` first, see SKILL.md, step 2a), unless the user said they want to pick themselves. It makes one run per format, `RUN-f01` and so on, each with its evidence, brief and advice ready. Work on each like any run: `advance PART` writes the part's format choices itself (a part has one format, already chosen with the plan), so nothing is typed for it, then `batch PART`. `order RUN` always shows all parts, what each waits for and every part that is free: start those side by side, each batch in the background. The user leaves a format out with `"skip": "their words"` in its pick. Films move by changing `videos` in the picks. Films without a format are always named, with the ways to place them: a new format, more of a chosen one, or fewer films. A part whose direction is bound keeps its films, extra ones become a second part of that format. Stopped at ideas and they want films: `extend` each part.
