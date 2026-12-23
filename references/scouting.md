# Local scout and decision records

Carry the observed hook, movement and payoff structure into the choice. Leave the specific ending open. For delegated trend work, shortlist several relevant verified facts before binding. If only one fits despite other available evidence, explain why in `focus_reason`. Respect specific user and campaign directions. Vary the actual decisions across paired seeds. Changing props alone does not count.

`order RUN` writes runs/RUN/request.json from the agreed [order](order.md). Read this to understand it, change the order and not the request. The order also writes `saved.json` from formats already watched and `reference.json` from the user's own link, so neither is typed by hand. This example shows a shared premise, one entry per output.

```json
{
  "brand": "Neuphoria",
  "campaign": "private-study",
  "mode": "private",
  "stage": "ideas",
  "method": "local-with-critiques",
  "platforms": {
    "youtube": [{"source":"saved","pair":"p01"}],
    "instagram": [{"source":"saved","pair":"p01"}]
  }
}
```

The stage is scout, ideas or production. Source is saved, fresh, reference, campaign, campaign+saved or campaign+fresh. Use independent for truly separate creation sessions. The method does not grant consent. A slot may include style, or route_override with the exact user instruction. Use a separate folder for each campaign. Supply brief.json with brand, category, market, language, product_kind and audience for discovery. Fill the [complete brief](../../brand-integration/references/records.md) before selection.

Copy the shapes from `references/examples/` and replace every value: order.json, fresh.json (one format shown), recommendations.json, choices.json. For the brief run `python -B -X utf8 scripts/brand.py template brief` in the brand-integration folder, and `template source` for the fields of each fact.

## Obtain evidence

**Saved.** Formats somebody already watched: the cards in `formats/` that come with the skill, and this brand's own from earlier scouts. Keep the actual date. A historical suggestion is not a mandatory idea. Never refresh saved data, query an office system or substitute a campaign.

**Reference.** The user gave a video. That is the format: no search, no better idea. (A style with only a name sets the look, its formats are scouted as usual.) Watch it, rebuild how it works and how it feels, never its characters, words or plot. It may come from another platform or be longer than the film, then give `duration_reason`.

**Fresh.** For a brand with no scout yet, or one older than 30 days. The yes to the plan allows browsing public pages, research_started is set by the order. Use each requested platform's own results and actual players. Explain which browser is in use. If necessary offer the official login in a visible pane, then verify that same session. Never request secrets. A different background session does not inherit access. If offline or blocked, show the gap. Never present a snapshot as fresh.

**Search words.** What a scout finds depends on what it types, so the words are planned and checked before any search.
- Write the plan from the brief: the kind of product, the place, who the audience is and who they are with when they use it, what goes wrong for them, what they joke about, the season and what is on right now (a festival, a holiday, the weather), and the language of the place itself as well as the country's. Use the words this audience types, in their own language too (for India also Hinglish). Plan at least four searches per area; at least three of them must be run and listed before the area counts.
- Direct: the kind of product and its nearest rivals, and the place. Adjacent: the audience's life around the product, with no product in it. Wildcard: what this audience watches most right now, whatever the subject. **Never choose a search by what this skill can draw** ("3D animation" is not a wildcard, it is a wish).
- A fresh reader (a separate agent that is told only the brand, what it is, where, who it is for and the language) is asked what they would search to learn what this audience watches, and what is missing from the plan. Add what they name. Record it as `search_plan` in fresh.json: `{"checked_by": "a fresh reader", "added": ["the searches they named"], "said": "what they answered, in a line"}`.
- How to search: the platform's own search in the signed-in browser pane, one search at a time (Instagram: `https://www.instagram.com/explore/search/keyword/?q=WORDS`). Read the top 8 to 12 results of each: creator, date, likes or views, caption. A grid that stays empty is a failed load, not "no results": load it once more.
- Run every search the fresh reader names: `scout RUN` refuses a plan whose `added` searches are not all in `coverage`. It also refuses a search that names a look (3D, animation, anime, cartoon and the like): a look search the reader names is left out, not run. Only when the product itself is that look (an animation app, say) put the reason in `search_plan.look_is_the_subject`.
- A search that shows nothing is tried again or replaced. An area counts as searched, or as having no matches, only after at least three different searches (different ideas, not one idea respelled), and about eight clips read in it. Write every search into `coverage`, also the ones that found little.

Use three distinct search areas per platform. Direct covers comparable products and audience, adjacent covers related motivations or formats, wildcard covers unrelated trends with a plausible transfer. Include strong and weak examples. Compare similar ages and measures within platform. No aggregate popularity score. Ignore wrong players, obstructed frames and ads. Record missing access honestly. Never reuse a creator's media in our own video.

**Watch before you use.** Titles, view counts and a few stills do not explain a format. For every format worth using, direct, adjacent or wildcard, watch at least two clips in full (one, if only one exists):

`python -B -X utf8 adapters/watch.py URL [URL ...]`

Any normal link works. It needs Claude Code, ffmpeg and yt-dlp, no other account. Several watch commands may run at once: they wait for each other. A clip without captions (most Reels) also needs the local speech model, which `python -B ready.py` lists when it is missing: fetching it is a download the user allows. Over 4 minutes, cut out the part that is meant. A fresh reader gets two pictures a second, every spoken word with its second, and the loudness of the sound. `--gemini` is an extra for whoever has a key: it also hears music and effects. The viewing copy is deleted at once. A clip the watcher cannot open (closed to it, or behind a login) is replaced by another clip of the same format. If none opens, say so: the format cannot be used until the user records one and gives `LINK::FILE`. Fill opening, pacing, voice and payoff in the scout file from what was watched. `bind` stops until the clips of each chosen format are in `state/watched`, and passes on how each works: its goal, engine, rounds, best moment, ending and what must not be dropped.

**Rebuild the engine, not the title.** Name the product's own problem that can drive it. Keep the format's number of rounds and its length. If the product has no such problem, say so under `passed_over` and take another format.

Use fresh.json or saved.json with brand and formats keyed by platform then format ID. Each format has observed date, opening, pacing, payoff, voice, structure_basis, transfer and examples. Transfer records area, query, driver and risk. Examples record url, creator, posted date or null, metric including unit, seconds or null, viewed, opening, middle, ending and audio. Unknown timing stays unknown and blocks selection. Fresh examples also need observed_at with offset (the time the watched file was written), access, metric_type and samples as observed timestamps in seconds. For a clip watched with `adapters/watch.py` leave `seconds`, `samples` and `observed_at` out: `scout RUN` takes them from the watched file. A clip watched in the last 30 days counts, also when another run watched it: never watch one twice (`--again` only for one older than that). `transfer.query` is one of the searches in `coverage`, letter for letter. Each fresh format also needs `look`: one of 3d plain, 3d glossy, 2d flat, anime, real footage, photos, screen recording, mixed, or a list of them when its clips differ. Take it from the `look` line of the watched files, never from what this skill draws. `recommend` prints the look of every recommended format and `looks_seen_working`. Fresh data needs coverage by platform then direct, adjacent and wildcard. Include unique queries, access, finding, limits and status observed, no matches or inaccessible. Include contradictions and uncertainty. For a blocked platform keep its format map empty.

**Scouts choose the format, campaign results do not.** A brand's own results show only what it already tried. Use them to avoid repeats and flops. A slot with campaign as its only source stops, unless request.json holds the user's own words asking for it in `campaign_only`. Give each scouted format a short, stable `name`, such as "How a X becomes a Y". Every format that worked for three or more separate creators is remembered in `state/formats` for the brand, with links and lengths, and shown as `strong_formats` in advice.json. For 30 days binding stops until a slot really uses each one, or choices.json gives the reason under `passed_over`, by platform and name. Tell the user those reasons. To give a watched format to colleagues, `adapters/share_format.py "NAME" LINK LINK`, without the makers' words. Pushing it is the user's call. A length under three quarters of the scouted middle needs `duration_reason`, campaign lengths do not count beside a scout. Until binding, sources and scout files may still be changed: recommendations and choices are then written again.

**Campaign.** The user never has to prepare a file. For YouTube `adapters/channel_results.py LINK` reads the public numbers of their channel. For Instagram they paste titles and views, or give any file. Group the videos by format, watch one or two of the best so the hook and payoff are seen and not guessed, then write campaign.json with brand, campaign and platforms keyed by platform then format ID. Require source, settled true, cohort, result, limit, hook, progression, payoff, voice and measured seconds array. Use comparable mature cohorts. Record what the data cannot establish.

## Report and decide

- `scout RUN` compiles the supplied observations, checks dates and player evidence, freezes observations.json and writes a local scout.html with links. This command does not browse. Show the report and the access gaps.
- For each source, compare independent support, weak counterexamples, originality, audience fit, useful consequence, feasibility and breadth across the brand. In recommendations.json keep evidence_id from scout plus platforms indexed by platform, source and format ID. Each recommendation needs status recommend, unique positive rank, subject, reason, transfer, payoff and risk. Use status skip and a reason for weak examples. Never pad. `recommend RUN` returns the ranked advice separately from measurements. Show it before production. Stop here for research only.
- In choices.json put evidence_id, recommendation_id and slots keyed yt-01, ig-01 or tt-01 in platform order. Each choice names the selected ID under each actual source key and gives contributions keyed the same way. Include hook, progression, voice, payoff, audience_question, reason, style, timing_basis, seconds, facts (brief IDs), by (user or delegated) and authority. Record departure when diverging from the top recommendation. A blend adds priority and tradeoff. A timing departure adds duration_reason, changed_beat and preserved_rhythm. Never resolve conflicting instructions silently.
- For pairs also supply pairs keyed by pair ID. Each value maps at least four stable premise IDs to distinct shared story seeds. Generate these as alternatives from the evidence before adapting them. Preserve independent lenses and anonymous control on each platform. No reused premises across slots. `bind RUN` writes the versioned slot handoffs. Keep any changed direction as a new revision.
