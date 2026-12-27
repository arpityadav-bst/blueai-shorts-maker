"""What a run's settings must say before a batch may start: the look and the voice were chosen by the user, the voice is the one the run's
lines were timed from, and the narrator speaks the language the order names."""
import math, re
import core

NOT_BUILT = r"\b(anime|real footage|(?:ultra |photo ?)?realistic|live action|photo ?real|photos?|photograph\w*|2d|flat cartoon|screen recording|(?:hand.?)?painted|watercolou?r)\b"
DRAWN = r"(?<!not )(?<!no )(?<!never )\b(three\.?js|plain 3d|3d plain|high.fidelity|toon|drawn here|made in code)\b"  # words that choose what this skill draws itself


def settings(root, name, cfg, state, lang):
    request = core.read(root / "request.json") if (root / "request.json").is_file() else {}
    if (root / ".work/identity.json").is_file():  # `extend RUN --to production` on a person's words: the run goes further than its order did
        from ledger import load_ledger
        more = load_ledger().get("extensions", {}).get(core.read(root / ".work/identity.json")["id"])
        if more and more["request"] == core.digest(request):
            request = dict(request, stage=more["to"])
    core.check(request.get("stage", "production") != "scout", "This order stops at the scout: the plan the user said yes to makes no ideas and no films. Change stop in order.json and get a new yes, or end here")
    if request.get("stage") == "ideas":  # no look, no voice and no film: the same writer and picker, and then it ends
        cfg["until"] = "ideas"; return
    look = str(cfg.get("art_style", "")).strip()
    core.check(look, f'runs/{name}/batch.json needs "art_style": the user\'s own words on the look, from the one question after the scout (SKILL.md, step 2b), '
               "or the standing note that already answers it. Films are not made in a look nobody chose")
    core.check(str(cfg.get("way") or "") in ("", "clips"), f'batch.json says "way": "{cfg.get("way")}". There is one other way than drawing in 3D: "clips", moving clips in a bought look. A film from still pictures is never made: every film moves')
    bought = str(cfg.get("way") or "") == "clips"  # a look made from moving clips bought on fal.ai: only with the look named, the cost agreed in the user's words, and a limit
    core.check(bought or not cfg.get("bought_from"), 'batch.json says "bought_from" but not "way": "clips": the film would be drawn in 3D and the files never used. Add "way": "clips", or take bought_from out')
    wanted = str(cfg.get("look") or "")
    core.check(not bought or not re.search(DRAWN, look, re.I) or wanted.lower() in look.lower(), f'batch.json: the user\'s words on the look are "{look[:80]}", and "way": "clips" would make "{wanted}" instead. Take way out, or put their words choosing {wanted} into art_style')
    limit = cfg.get("spend_limit_usd")
    core.check(limit is None or type(limit) in (int, float) and math.isfinite(limit) and limit >= 0, 'batch.json: "spend_limit_usd" is an amount in US dollars, a plain number')
    core.check(str(cfg.get("bought_from") or "") in ("", "files"), f'batch.json says "bought_from": "{cfg.get("bought_from")}". There is one other way than buying on fal: "files", pictures and clips handed in (references/bought-looks.md)')
    handed = bought and str(cfg.get("bought_from") or "") == "files"  # nothing is bought: no key, no cost and no limit is asked for. A paid voice keeps its own agreement
    core.check(not handed or str(cfg.get("look") or "").strip(), 'batch.json says "bought_from": "files". It also needs "look": which look the handed-in clips are in')
    if handed and cfg.get("maker"):
        import sys
        sys.path.insert(1, str(core.HOME / "adapters"))
        import makers
        core.check(makers.find(cfg["maker"]), f'batch.json: the maker "{cfg["maker"]}" is not in references/makers.json. There are: ' + ", ".join(dict.fromkeys(r["name"] for r in makers.load() if r["kind"] == "clip")))
    core.check(not bought or handed or str(cfg.get("look") or "").strip() and core.agrees(cfg.get("cost_yes") or "") and type(cfg.get("spend_limit_usd")) in (int, float),
               'batch.json says "way": "clips". A bought look also needs "look" (which one), "cost_yes" (the user\'s own words agreeing to the cost this order was told: a shrug, a doubt or a no is no agreement, '
               'python -B -X utf8 adapters/fal_media.py RUN) and "spend_limit_usd" (that amount as a number). Nothing is bought without the three')
    if bought:
        import sys
        sys.path.insert(1, str(core.HOME / "adapters"))
        import look_sample
        core.check(not look_sample.NAMED.search(wanted), f'batch.json: the look "{wanted[:80]}" names a studio, a film or a known character. A maker is never told one: say the look in plain words (soft hand-painted backgrounds, warm light)')
        core.check(handed or look_sample.key(), 'A bought look needs a fal.ai key before anything starts: FAL_KEY in the environment, or "fal_env" in settings.json naming the file that holds it')
    import look_pick
    drawn = core.switches(cfg)["look3d"]; sheet = drawn in core.DRAWN  # a look of the three.js sheet was picked: it is drawn here, whatever its name or the user's words say (watercolour, pencil, "like an anime")
    picked = re.match(r"three\.js, look (\d+): ", look); meant = next((k for k, r in core.DRAWN.items() if picked and r["number"] == int(picked[1])), None)  # what look_sample.py --pick wrote into the words
    core.check(bought or not picked or drawn == meant, f'batch.json: "art_style" says look {picked[1] if picked else ""} of the three.js sheet, and "build" holds no "look3d": "{meant}" beside it (it holds {drawn!r}), so the films would not be drawn in that look. '
               'The look was lost on the way (a run taken over from another one, notes without the "build" block). Pick it again: python -B -X utf8 adapters/look_sample.py RUN --pick threejs NUMBER --words "the user\'s own words"')
    core.check(not sheet or bought or core.is_test(cfg) or look.startswith(look_pick.stamp(core.DRAWN[drawn])),
               f'batch.json: "look3d" says {drawn}, look {core.DRAWN.get(drawn, {}).get("number")} of the three.js sheet, and "art_style" does not begin with that look\'s number and name. '
               'A look of the sheet is written by: python -B -X utf8 adapters/look_sample.py RUN --pick threejs NUMBER --words "the user\'s own words", never by hand')
    core.check(bought or sheet or not re.search(NOT_BUILT, look, re.I) or re.search(r"\b3d\b", look, re.I),
               f'batch.json: the chosen look is "{look[:80]}". This skill draws 3D only (plain or high fidelity): it never turns another look into 3D by itself. '
               "Stop after the scout and say so, or write the user's words choosing 3D")
    core.check("art_style_by" not in cfg or str(cfg["art_style_by"]).strip(), 'batch.json: "art_style_by" says who chose the look when the user handed that choice over, with the words that handed it over. Leave it out when the user chose it themselves')
    grade = str(cfg.get("grade", "plain")).strip().lower()
    core.check(not re.search(r"high.fidelity", look, re.I) or re.search(r"\b(no|not|without)\s+high.fidelity", look, re.I) or grade in ("high", "fine", "high fidelity", "high-fidelity"),
               'batch.json: the look says high fidelity, so it also needs "grade": "high". Without it the films would be drawn in the plain grade')
    core.check(bought or sheet or not re.search(r"\bglossy\b", look, re.I) or grade in ("high", "fine", "high fidelity", "high-fidelity") or drawn == "pristine",
               'batch.json: the look says glossy. Drawn here that is "grade": "high" (high fidelity) or look 1 of the three.js sheet (adapters/look_sample.py RUN --pick threejs 1); bought it is "way": "clips" with "look": "3d glossy". Write down which of them the user chose')
    core.check(not re.search(r"\bclaymation\b", look, re.I) or bought or sheet or drawn == "clay", 'batch.json: the look says claymation. The clay look is from before the sheet of looks and is no longer offered: a run that has it keeps "build": {"look3d": "clay"}; for a new run ask the user for a look of the sheet (adapters/look_sample.py RUN --catalogue threejs)')
    named = [] if sheet else [x for x in core.OLD_LOOKS if re.search(rf"(?<!no )(?<!not )\b{x}\b", look, re.I)]  # the two looks from before the sheet, by their word. A look of the sheet is never read out of a sentence: it is picked by number
    core.check(bought or len(named) != 1 or drawn in named, f'batch.json: the chosen look says {" ".join(named)}, so it also needs "build": {{"look3d": "{" ".join(named)}"}} (add it to the block that is there). Without it the films would be drawn as the setting was made. That look is from before the sheet of looks and is no longer offered: for a new order ask the user for a look of the sheet instead (adapters/look_sample.py RUN --catalogue threejs)')
    core.check(not (bought and drawn), 'batch.json: "look3d" is a look this skill draws, and "way": "clips" buys another one. Keep one of the two')
    core.check(drawn not in core.DRAWN or drawn in core.READY or core.is_test(cfg), f'batch.json: "look3d" says {drawn}. That look of the three.js sheet is not ready: {core.DRAWN.get(drawn, {}).get("why_not") or "it was not yet seen moving on a finished film"}. '
               f'Ready are: {", ".join(core.READY) or "none yet"}. Only a test run ("purpose": "test") may draw the others')
    voice, speed = str(cfg.get("voice") or ""), cfg.get("speed", 1.1)
    import order
    brief = core.read(root / "brief.json")
    noted = order.noted(brief.get("brand", ""), "batch").get("voice")
    core.check(not brief.get("made_up") or core.is_test(cfg), 'brief.json says "made_up": true, it is an invented example. Films about it are only made as a test ("purpose": "test" in batch.json). For a real brand write a real brief and take that line out')
    core.check(not voice.startswith("fal:") or (str(cfg.get("voice_yes", "")).strip() if noted == voice else core.agrees(cfg.get("voice_yes") or "", voice.rsplit(":", 1)[-1])),
               f'runs/{name}/batch.json names a paid voice. It needs "voice_yes": the user\'s own words choosing that voice (its price, about 10 US cents a film, is not asked about: the report says what it cost), '
               "or the standing note that already says so (SKILL.md, step 2c)")
    core.check(state.setdefault("voice", voice) == voice and state.setdefault("speed", speed) == speed,
               f"This run's lines were spoken and timed in the voice {state.get('voice') or 'free'!r} at speed {state.get('speed')}. A voice or speed changed by hand in batch.json would put new sound on old timing: "
               f"use `python -B -X utf8 scripts/batch_voice.py {name} VOICE --speed N`, or put batch.json back")
    dress = [str(cfg.get("way") or ""), str(cfg.get("look") or "") if cfg.get("way") == "clips" else "", drawn]  # how its films are made, the bought look, the drawn look
    if not any(f.get("seen") or f.get("state") == "done" for f in (state.get("films") or {}).values()): state["dress"] = dress
    else:  # films of this run exist: a drawn one is never finished as a bought one, nor the other way round
        was = list(state.setdefault("dress", dress))  # a run from before the sheet of looks kept two words: its drawn look is not held against it
        core.check(was[:2] == dress[:2] and (len(was) < 3 or was[2] == dress[2]), f"Films of this run were made in another look (way, bought look, drawn look: {was}, now {dress}). Films of one run all look the same way: put batch.json back, or start a new run for the other look (its order names this run under scout_from, so nothing is searched again)")
    core.check(not noted or noted == voice or str(cfg.get("voice_yes", "")).strip(), f"The brand's standing notes name the voice {noted!r}, batch.json has {voice or 'the free one'!r}. Use the noted voice, or put the user's own words choosing another into voice_yes")
    agreed, asked = root / ".work/agreed.json", root / "order.json"
    market = str((core.read(agreed).get("order") or {}).get("market") or "") if agreed.is_file() else ""
    market = market or (str(core.read(asked).get("market", "")) if asked.is_file() else "")  # the agreed order holds what the standing notes filled in
    spoken = str(brief.get("language") or (market.split(",", 1)[1] if "," in market else "")).strip()
    core.check(not spoken or re.match(r"\W*(english|hindi|hinglish|no words)\b", spoken, re.I), f'The narrator speaks English or Hindi (Hinglish) only, and this order asks for "{spoken}". Tell the user before anything is made: a film in English, or no film')
    core.check(lang == "hi" or not re.search(r"(?<!no )(?<!not )\b(hindi|hinglish)\b", market, re.I),
               f'The order says "{market}" but brief.json has no "language": "Hinglish" (or "Hindi"), so the narrator would speak English. Put the language into the brief')
