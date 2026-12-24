"""What a run's settings must say before a batch may start: the look and the voice were chosen by the user, the voice is the one the run's
lines were timed from, and the narrator speaks the language the order names."""
import re
import core

NOT_BUILT = r"\b(anime|real footage|realistic|live action|photo ?real|2d|flat cartoon|screen recording)\b"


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
    core.check(not bought or all(str(cfg.get(k) or "").strip() for k in ("look", "cost_yes")) and type(cfg.get("spend_limit_usd")) in (int, float),
               'batch.json says "way": "clips". A bought look also needs "look" (which one), "cost_yes" (the user\'s own words agreeing to the cost this order was told, '
               'python -B -X utf8 adapters/fal_media.py RUN) and "spend_limit_usd" (that amount as a number). Nothing is bought without the three')
    if bought:
        import sys
        sys.path.insert(1, str(core.HOME / "adapters"))
        import look_sample
        core.check(look_sample.key(), 'A bought look needs a fal.ai key before anything starts: FAL_KEY in the environment, or "fal_env" in settings.json naming the file that holds it')
    core.check(bought or not re.search(NOT_BUILT, look, re.I) or re.search(r"\b3d\b", look, re.I),
               f'batch.json: the chosen look is "{look[:80]}". This skill draws 3D only (plain or high fidelity): it never turns another look into 3D by itself. '
               "Stop after the scout and say so, or write the user's words choosing 3D")
    core.check("art_style_by" not in cfg or str(cfg["art_style_by"]).strip(), 'batch.json: "art_style_by" says who chose the look when the user handed that choice over, with the words that handed it over. Leave it out when the user chose it themselves')
    grade = str(cfg.get("grade", "plain")).strip().lower()
    core.check(not re.search(r"high.fidelity", look, re.I) or re.search(r"\b(no|not|without)\s+high.fidelity", look, re.I) or grade in ("high", "fine", "high fidelity", "high-fidelity"),
               'batch.json: the look says high fidelity, so it also needs "grade": "high". Without it the films would be drawn in the plain grade')
    voice, speed = str(cfg.get("voice") or ""), cfg.get("speed", 1.1)
    core.check(not voice.startswith("fal:") or str(cfg.get("voice_yes", "")).strip(),
               f'runs/{name}/batch.json names a paid voice. It needs "voice_yes": the user\'s own words choosing that voice and agreeing to its cost (about 5 US cents a film), '
               "or the standing note that already says so (SKILL.md, step 2c)")
    core.check(state.setdefault("voice", voice) == voice and state.setdefault("speed", speed) == speed,
               f"This run's lines were spoken and timed in the voice {state.get('voice') or 'free'!r} at speed {state.get('speed')}. A voice or speed changed by hand in batch.json would put new sound on old timing: "
               f"use `python -B -X utf8 scripts/batch_voice.py {name} VOICE --speed N`, or put batch.json back")
    import order
    brief = core.read(root / "brief.json")
    noted = order.noted(brief.get("brand", ""), "batch").get("voice")
    core.check(not noted or noted == voice or str(cfg.get("voice_yes", "")).strip(), f"The brand's standing notes name the voice {noted!r}, batch.json has {voice or 'the free one'!r}. Use the noted voice, or put the user's own words choosing another into voice_yes")
    agreed, asked = root / ".work/agreed.json", root / "order.json"
    market = str((core.read(agreed).get("order") or {}).get("market") or "") if agreed.is_file() else ""
    market = market or (str(core.read(asked).get("market", "")) if asked.is_file() else "")  # the agreed order holds what the standing notes filled in
    spoken = str(brief.get("language") or (market.split(",", 1)[1] if "," in market else "")).strip()
    core.check(not spoken or re.match(r"\W*(english|hindi|hinglish|no words)\b", spoken, re.I), f'The narrator speaks English or Hindi (Hinglish) only, and this order asks for "{spoken}". Tell the user before anything is made: a film in English, or no film')
    core.check(lang == "hi" or not re.search(r"(?<!no )(?<!not )\b(hindi|hinglish)\b", market, re.I),
               f'The order says "{market}" but brief.json has no "language": "Hinglish" (or "Hindi"), so the narrator would speak English. Put the language into the brief')
