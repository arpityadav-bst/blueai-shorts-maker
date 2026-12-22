# Local scout and decision records

Carry the observed hook, movement and payoff structure into the choice. Leave the specific ending open. For delegated trend work, shortlist several relevant verified facts before binding. If only one fits despite other available evidence, explain why in `focus_reason`. Respect specific user and campaign directions. Vary the actual decisions across paired seeds. Changing props alone does not count.

Create runs/RUN/request.json only for a requested run. This example requests a shared premise. Use strings instead of objects for independent slots. Use one entry per output.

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

The stage is scout, ideas or production. Source is saved, fresh, campaign, campaign+saved or campaign+fresh. Use independent for truly separate creation sessions. The method does not grant consent. A slot may include style, or route_override with the exact user instruction. Use a separate folder for each campaign. Supply brief.json with brand, category, market, language, product_kind and audience for discovery. Fill the [complete brief](../../brand-integration/references/records.md) before selection.

## Obtain evidence

**Saved.** Copy only the chosen local scout.json into saved.json. The existing Neuphoria snapshot under work/saved-neuphoria-1220 (local only, not in the repository) is compatible with the observation fields. Keep the actual date. A historical suggestion is not a mandatory idea. Never refresh saved data, query an office system or substitute a campaign.

**Fresh.** Only when explicitly requested and browser research is permitted, record research_started with offset before collection. Use each requested platform's own results and actual players. Explain which browser is in use. If necessary offer the official login in a visible pane, then verify that same session. Never request secrets. A different background session does not inherit access. If offline or blocked, show the gap. Never present a snapshot as fresh.

Use three distinct search areas per platform. Direct covers comparable products and audience, adjacent covers related motivations or formats, wildcard covers unrelated trends with a plausible transfer. Include strong and weak examples. Compare similar ages and measures within platform. No aggregate popularity score. Observe beginning, middle, ending and audio where available. Ignore wrong players, obstructed frames and ads. Record missing access honestly. Do not download or reuse a creator's media.

Use fresh.json or saved.json with brand and formats keyed by platform then format ID. Each format has observed date, opening, pacing, payoff, voice, structure_basis, transfer and examples. Transfer records area, query, driver and risk. Examples record url, creator, posted date or null, metric including unit, seconds or null, viewed, opening, middle, ending and audio. Unknown timing stays unknown and blocks selection. Fresh examples also need observed_at with offset, access, metric_type and samples as observed timestamps in seconds. Fresh data needs coverage by platform then direct, adjacent and wildcard. Include unique queries, access, finding, limits and status observed, no matches or inaccessible. Include contradictions and uncertainty. For a blocked platform keep its format map empty.

**Scouts choose the format, campaign results do not.** A brand's own results show only what it already tried. Use them to avoid repeats and flops. A slot with campaign as its only source stops, unless request.json holds the user's own words asking for it in `campaign_only`. Give each scouted format a short, stable `name`, such as "How a X becomes a Y". Every format that worked for three or more separate creators is remembered in `state/formats` for the brand, with links and lengths, and shown as `strong_formats` in advice.json. For 30 days binding stops until a slot really uses each one, or choices.json gives the reason under `passed_over`, by platform and name. Tell the user those reasons. A length under three quarters of the scouted middle needs `duration_reason`, campaign lengths do not count beside a scout. Until binding, sources and scout files may still be changed: recommendations and choices are then written again.

**Campaign.** Read only a supplied local campaign.json with brand, campaign and platforms keyed by platform then format ID. Require source, settled true, cohort, result, limit, hook, progression, payoff, voice and measured seconds array. Use comparable mature cohorts. Record what the data cannot establish.

## Report and decide

- `scout RUN` compiles the supplied observations, checks dates and player evidence, freezes observations.json and writes a local scout.html with links. This command does not browse. Show the report and the access gaps.
- For each source, compare independent support, weak counterexamples, originality, audience fit, useful consequence, feasibility and breadth across the brand. In recommendations.json keep evidence_id from scout plus platforms indexed by platform, source and format ID. Each recommendation needs status recommend, unique positive rank, subject, reason, transfer, payoff and risk. Use status skip and a reason for weak examples. Never pad. `recommend RUN` returns the ranked advice separately from measurements. Show it before production. Stop here for research only.
- In choices.json put evidence_id, recommendation_id and slots keyed yt-01, ig-01 or tt-01 in platform order. Each choice names the selected ID under each actual source key and gives contributions keyed the same way. Include hook, progression, voice, payoff, audience_question, reason, style, timing_basis, seconds, facts (brief IDs), by (user or delegated) and authority. Record departure when diverging from the top recommendation. A blend adds priority and tradeoff. A timing departure adds duration_reason, changed_beat and preserved_rhythm. Never resolve conflicting instructions silently.
- For pairs also supply pairs keyed by pair ID. Each value maps at least four stable premise IDs to distinct shared story seeds. Generate these as alternatives from the evidence before adapting them. Preserve independent lenses and anonymous control on each platform. No reused premises across slots. `bind RUN` writes the versioned slot handoffs. Keep any changed direction as a new revision.
