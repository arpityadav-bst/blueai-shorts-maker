"""One bounded pass through the current dependency graph, no polling."""
from core import *
from opening import beats, decide, images
import concerns
from ledger import close_fund, rounds, summary
from work import Work, dropped, publish
from selection import bind, bound, creative, finalists, slate, selection, units, available, complete_history, repeat_options, repeat_binding
from scout import collect, report, recommend, scout_sources, strong_formats
from production import adaptation, seed, contract_for, group
import order
from subprocess import SubprocessError

LENSES=brand.MINDS
ERRORS=(ValueError,TypeError,KeyError,AttributeError,IndexError,OSError,ArithmeticError,SubprocessError)


def observations(w):
    run=w.run
    fresh=not (run.root/"binding.json").exists()
    if fresh:
        order.followed(run)
    sources={s for row in run.slots.values() for s in row["source"].split("+")}
    if not w.required(*(src+".json" for src in sorted(sources))):
        return False
    marker=digest(collect(run))
    if fresh:
        scout_sources(run)
        check(w.intent=="scout" or run.b["category"]!="other", "Category other has no script rules yet and would stop after paid reviews. Use game, travel, software or general if one fits")
    if not (run.root/"scout.html").exists() or not (run.root/"observations.json").exists() or (fresh and marker!=digest(read(run.root/"observations.json"))):
        report(run)
    check(marker==digest(read(run.root/"observations.json")),"Observations changed. Keep this run and bind a new revision.")
    w.done.append("scout.html")
    if not (run.root/"recommendations.json").exists():
        w.need(("The format is the user's own reference, already watched. Write" if sources=={"reference"} else "Watch two clips of every format you will recommend (adapters/watch.py), then write")+" recommendations.json with evidence_id "+marker)
        return False
    recommendations=recommend(run)
    if fresh:
        recommendations=dict(recommendations,strong_formats=strong_formats(run,collect(run)))
    shut=[p for p,rows in ((run.load("fresh.json").get("coverage") or {}) if (run.root/"fresh.json").is_file() else {}).items() if isinstance(rows,dict) and (rows.get("breakout") or {}).get("status")=="inaccessible"]
    if shut:
        recommendations=dict(recommendations,breakouts_not_searched=f"The hunt for what is breaking out right now did not open on {', '.join(shut)}. Tell the user, and do it when the site opens again")
    if w.intent!="scout" and not (run.root/"binding.json").exists():
        run.bi("brief")
        recommendations=dict(recommendations,before_ideas=brand.product_context(run.b,{}),
            decision="Transfer the scout's appeal and pace. Keep several verified activities in play before choosing a plot. Vary the decisions and stakes. "+brand.CAUSE)
        import batch_film
        for p in run.req["platforms"]:
            if not batch_film.clips(run.b,run.root,p):  # a note, it stops nothing
                recommendations["real_shot"]=("The brief has no real clip of the place or product"+(", so films end on a real photo with a slow camera." if batch_film.photos(run.b,run.root,p) else
                    " and no real photo either, so films end without the real thing.")+" Look for one now, on the brand's own site or account: for a place a clip of the place, for a thing you hold the real thing in use in a hand, for an app or a site a clean recording of its real screen doing what the story is about (no person's data, no web address), for a service its real result. adapters/brand_clip.py RUN LINK or FILE ... (or adapters/brand_photos.py). A film may also end without one")
    if w.intent!="scout" and not run.req.get("order",{}).get("part") and not (run.root/"binding.json").exists():
        import scout_marks
        agreed=read(run.work/"agreed.json").get("order",{}) if (run.work/"agreed.json").is_file() else {}
        films={p:n for p,n in (agreed.get("videos") or {}).items() if p in recommendations["platforms"]}
        from choices_auto import shared
        thin=scout_marks.nothing_to_drop(recommendations["platforms"],shared(int(agreed.get("formats") or 1),films,films)) if films else ""
        if thin:
            recommendations=dict(recommendations,nothing_to_drop=thin)
    if switches(read(run.root/"batch.json") if (run.root/"batch.json").is_file() else {})["upstream"] and run.b:
        import batch_upstream
        recommendations=dict(recommendations,**batch_upstream.advice(run.root,run.b))  # what the films are for and what only this brand has: read before the first idea
    if run.b:
        import posted
        recommendations=dict(recommendations,**posted.advice(run.b["brand"]))  # what our own posted films did: it informs, the search chooses
    if not (run.root/"binding.json").exists():
        publish(run,run.work/"advice.json",recommendations)
    w.done.append(".work/advice.json")
    if w.intent=="scout":
        return False
    if not (run.root/"choices.json").exists() or run.req.get("delegate_picks") and not (run.root/"binding.json").exists():  # choices typed by hand do not skip the trial when the user left the formats to the skill
        import trial
        if trial.needed(run,recommendations):  # the formats are chosen by the best story this brand can tell in them, not by their numbers alone
            w.need(trial.ask_for(run)+(". Before that: "+recommendations["nothing_to_drop"] if recommendations.get("nothing_to_drop") else ""))
            return False
    if not (run.root/"choices.json").exists() and (run.req.get("order",{}).get("part") or run.req.get("delegate_picks")) and "+" not in "".join(sources) and sources!={"reference"}:
        import choices_auto
        choices_auto.write(run,marker,recommendations)  # a part has one format, and an order the user left to the skill follows the scout: nobody types these choices
        w.done.append("choices.json")
    if not (run.root/"choices.json").exists():
        w.need(("The user already chose this format, do not ask again." if run.req.get("order",{}).get("part") or sources=={"reference"} else "Show scout results. Name every entry of strong_formats to the user, used or passed over. Ask the one art style question now, from looks_seen_working in .work/advice.json: first the kind of look (three.js or bought), then the sheet of that kind and a number (adapters/look_sample.py RUN --catalogue threejs or bought, then --pick, which writes a three.js look into batch.json itself; a bought look goes on as before) (SKILL.md, step 2b).")+
               " Check before_ideas in .work/advice.json before proposing premises. Record choices.json with evidence_id "+marker+" and recommendation_id "+recommendations["recommendation_id"])
        return False
    if not (run.root/"binding.json").is_file():
        bind(run)
    return True


# Each invocation advances through all eligible work once, including unaffected siblings.
def progress(w,args):
    from media_flow import media, accept
    run=w.run
    if not observations(w) or not choose(w) or w.intent=="ideas":
        return
    w.ideas=False
    batches=[run.pilots]
    remaining=set(run.slots)-set(run.pilots)
    for ids in batches:
        ids=[k for k in ids if k not in dropped(run)]
        w.keys=ids
        ready=[key for key in ids if isolate(w,key,script)]
        if len(ready)<len(ids):
            if w.failed and not w.waiting and all(set(keys)<=w.failed.keys() for issue,keys in w.needs.items() if issue.startswith("HOLD")):
                from recovery import promote
                promote(w)
                return
        checks=[isolate(w,key,media,args.media) for key in ready]
        w.done.extend(k for k,x in zip(ready,checks) if x)
        if len(ready)<len(ids) or not all(checks):
            return
        if ids==run.pilots:
            if not accept(w,args):
                return
            if remaining:
                if not (run.root/"groups.json").exists():
                    if not run.req.get("group_size"):
                        w.need("Choose the next group size or supply groups.json")
                        return
                    n=run.req["group_size"]
                    check(type(n) is int and n>0,"Invalid group size")
                    rest=[k for k in run.slots if k in remaining]
                    stable(run.root/"groups.json",dict(groups=[rest[i:i+n] for i in range(0,len(rest),n)]))
                group(run,next(iter(remaining)))
                batches.extend(run.load("groups.json")["groups"])


def metrics(w):
    run=w.run
    data={}
    rows_by_slot={}
    for job in w.state["jobs"].values():
        if job["uid"]==run.uid:
            rows_by_slot.setdefault(job["slot"],[]).append(job)
    for key in run.slots:
        rows=rows_by_slot.get(key)
        if not rows:
            continue
        usage=[r.get("usage",{}) for r in rows if r["state"]=="returned"]
        def total(name):
            return sum(x[name] for x in usage) if usage and all(type(x.get(name)) in (int,float) for x in usage) else None
        slot=run.folder(key)
        renders=len(list((slot/".operations").glob("render-*.json")))
        host=read(slot/"host-usage.json") if (slot/"host-usage.json").exists() else {}
        fixes=rounds(w.state["repairs"].get(w.subject(key),{})) if key in w.meta else None
        data[key]=dict(jobs=len(rows),input_tokens=total("input"),output_tokens=total("output"),reader_cost=total("cost"),
             host_credits=host.get("credits"),host_tokens=host.get("tokens"),minutes=host.get("minutes"),
             attempts=renders,fixes=fixes,unique_catches=host.get("unique_catches"),first_pass=host.get("first_pass"),
             checked=key in w.done,approved=host.get("approval"))
    return data


def shared_move(drafts):
    """Schedule the first existing critique early only for a repeated demonstration."""
    rows=[x for lens in LENSES for x in drafts[lens]["expanded"]]
    fields=("fact","player_action","visible_result")
    return (len(rows)==9 and all(text(x.get(k)) for x in rows for k in fields)
            and len({tuple(norm(x[k]) for k in fields) for x in rows})==1)


def review_material(draft):
    # The full exercise stays in the receipt. These excerpts already occur in the visual story.
    return dict(draft,expanded=[{k:v for k,v in row.items()
                if k not in ("visible_before","player_action","visible_result") or norm(v) not in norm(row["story"])}
                for row in draft["expanded"]])


def sequence_pair(w):
    """Do not buy downstream judgments for a pair that cannot advance together."""
    held={key for issue,keys in w.needs.items() if issue.startswith("HOLD") for key in keys}
    for group in w.run.groups.values():
        blocked=bool(held.intersection(group))
        first=bool(w.first_reviews.intersection(group))
        if not (blocked or first):
            continue
        for token,(task,_) in list(w.tasks.items()):
            if task["slot"] in group and (blocked or task["role"] not in (*LENSES,"smart-critique")):
                del w.tasks[token]


def advance(run,args):
    w=Work(run)
    try:
        progress(w,args)
    except ERRORS as exc:
        w.need(f"HOLD {type(exc).__name__} {exc}")
    sequence_pair(w)
    # A held film loses its own tasks (isolate). The others keep theirs, whatever the held ones have in common.
    if any(problem.startswith("HOLD") and len(slots)>1 for problem,slots in w.needs.items()):
        w.need("Several films are held for the same reason. Look for one common cause. The others go on.")
    state=w.describe()
    if state["state"]=="DONE":
        close_fund(run)
    state["budget"]=summary(run)
    state["local_media_authorized"]=run.allow_media
    state["media_flag_persisted"]=False
    write_json(run.work/"queue.json",{k:v[0] for k,v in w.tasks.items()},replace=True)
    write_json(run.work/"metrics.json",metrics(w),replace=True)
    write_json(run.work/"checkpoint.json",state,replace=True)
    if args.action=="take":
        return w.take(args.ticket) if len(args.tickets)==1 else w.take_many(args.tickets)
    if args.action=="accept":
        check((run.root/"acceptance.json").exists() and read(run.root/"acceptance.json")["bundle"]==args.bundle,
              "Acceptance was not recorded. See the current checkpoint.")
    return state


def ideas(w,key):
    run=w.run
    slot=bound(run,key)
    local_ideas=slot["method"]=="local-with-critiques"
    def ask(role,token,material,blind=True):
        return w.job(key,role,token,material,dest=f"{key}/records/{role}.json",native=True,blind=blind)
    minds={}
    for lens in LENSES:
        pkt=creative(run,"packet",key,lens)
        minds[lens]=ask(lens,pkt["input_id"],pkt["material"],not local_ideas)
    if not all(minds.values()):
        return False
    if local_ideas:
        binding=creative(run,"critiques",key)
        ids=binding["input_ids"]
        from creative import exclusions,bundled
        staged=not run.combined() and not run.legacy and shared_move({k:v["output"] for k,v in minds.items()})
        replies={}
        packets={}
        instructions=("Judge each idea independently on creativity, fit, payoff and implied promises. "
                      "Hold misleading claims, missing evidence for a promised result, a broken story or no product connection. "
                      "A personal preference is a suggestion in the reason, not a veto. "
                      "Return PASS or HOLD as verdict and one concrete reason.")
        detail=" Return three ordered items with verdict and reason each. Set scope to items or shared. Overall HOLD for any hold."
        if binding["game_check"] and not run.legacy:
            detail+=" "+binding["game_check"]
        if not run.legacy:
            detail+=" Compare reasonable expectations with evidence. Allow staged reactions. Verify implied features and results. "+brand.CAUSE+brand.CURIOUS+" If nothing in the product draws you, hold that idea and say what is missing."
        if run.combined():
            packet=dict(task=instructions+detail+" Return one object keyed smart, clever, crazy. Each value follows the same format. Reserve shared for a common defect. Never average the verdicts.",
                        platform=slot["platform"],recipe=slot["recipe"],constraints=run.b.get("no_go",[]),
                        context=brand.product_context(run.b,slot),
                        exercises={k:review_material(minds[k]["output"]) for k in LENSES})
            receipt=ask("concepts",binding["combined_id"],packet)
            if receipt is None:
                return False
            panel=bundled(receipt["output"])
        for k in LENSES:
            draft=minds[k]["output"]
            refs=set(slot["direction"]["facts"])|{x["fact"] for x in draft["expanded"]}
            packets[k]=dict(
                task=instructions if run.legacy else instructions+detail,
                exercise=draft if run.legacy else review_material(draft),
                platform=slot["platform"],recipe=slot["recipe"],constraints=run.b.get("no_go",[]),
                facts={i:describe(run.b["facts"][i]) for i in sorted(refs)})
            if run.combined():
                replies[k]=receipt
                continue
            replies[k]=ask(k+"-critique",ids[k],packets[k])
            if staged and k=="smart" and replies[k] is None:
                w.first_reviews.add(key)
                return False
            if replies[k] and replies[k]["job"] not in run.legacy.get("receipts",{}):
                reply=replies[k]["output"]
                check("items" in reply,"Missing individual critique verdicts")
                if reply.get("scope")=="shared":
                    require(reply,"reason",k)
                    raise ValueError(f"Shared {k} critique: {reply['reason']}")
                exclusions(reply,k)
        if not all(replies.values()):
            return False
        amend=w.state.get("idea_repairs",{}).get(run.uid,{}).get(key)
        for k in LENSES:
            path=run.folder(key)/"records"/(k+"-change.json")
            if not amend or amend["lens"]!=k:
                check(not path.exists(),"Unregistered idea correction")
                continue
            from creative import corrected
            change=amend["change"]
            critique=panel[k] if run.combined() else replies[k]["output"]
            draft=corrected(minds[k]["output"],critique,change,k,run.b["facts"])
            stable(path,change)
            token=digest([digest([replies[k]]),change])
            if ask(k+"-recheck",token,dict(packets[k],exercise=draft,task=instructions+detail)) is None:
                return False
    result=creative(run,"minds",key)
    material=dict(task="Keep or combine distinct choices a friend would retell. Reject cosmetic swaps. Include the anonymous control. "+brand.CAUSE,
           candidates=result["candidates"],premises=slot.get("premises"),
           direction=slot["direction"],constraints=run.b.get("no_go",[]))
    if result["excluded"]:
        material["must_reject"]=result["excluded"]
    kill=ask("kill",result["input_id"],material,False)
    if kill is None:
        return False
    packet=creative(run,"kill",key)
    jury=ask("jury",packet["input_id"],dict(task=packet["task"],
                                            pitches=packet["material"]))
    if jury is None:
        return False
    creative(run,"jury",key)
    return True


def isolate(w,key,fn,*args):
    try:
        return fn(w,key,*args)
    except ERRORS as err:
        for token in [t for t,(job,_) in w.tasks.items() if job["slot"]==key]:
            del w.tasks[token]
        w.need(f"HOLD {type(err).__name__} {err}",key)
        return False


def choose(w):
    run=w.run
    left=dropped(run,early=True)
    if not all([isolate(w,key,ideas) for key in run.slots if key not in left]):
        return False
    result=finalists(run)
    publish(run,run.work/"finalists.json",result)
    if any(x["status"]!="CHOOSE" for x in result.values()):
        w.need("Review shortlist gaps in .work/finalists.json")
        return False
    if not (run.root/"picks.json").exists():
        if not text(run.req.get("delegate_picks")):
            w.need("Select from .work/finalists.json and record picks.json")
            return False
        stable(run.root/"picks.json",{ids[0]:dict(premise=available(run,ids[0])[0],by="delegated",
                authority=run.req["delegate_picks"]) for ids in units(run)})
    data=slate(run)
    publish(run,run.work/"slate.json",data)
    from selection import TAGS
    options=repeat_options(run)
    def packet(batch):
        return {k:{f:x[f] for f in (*TAGS,"pitch","outcome","history","nearby")}
                for k,x in batch["selected"].items()}
    material=dict(task="Compare story meaning against permitted history. Within each declared pair expect a shared premise but flag identical edits. Expand for uncertainty. Report shortfalls and close matches. Return diversity_reason and results by slot with verdict NEW, CLOSE or REPEAT, reason, ambiguous and expanded.",
                  paired_slots=list(run.groups.values()),proposals=packet(data),
                  concentration=data["concentration"],history_gap=data["history_gap"])
    if rows:=complete_history(run):
        material["complete_history"]=rows
        material["task"]+=" complete_history lists every earlier idea, history only the nearest five. Compare each proposal with all of it. Set expanded true only for a film where you did."
    if run.req.get("format_series") is True:
        material["task"]+=" The format was chosen on purpose. A shared title pattern, layout or kind of question is never closeness by itself. Judge the subject, decision, reversal and payoff."
    if len(options)>1:
        material["alternatives"]={n:packet(o) for n,o in options.items() if n!="primary"}
        material["task"]+=" Review each alternative independently against its own history. Return alternatives keyed by backup ID, each containing the same per-slot decisions. Never invent user approval."
    binding=repeat_binding(options)
    review=w.job("batch","repeat",binding,material)
    if review is None:
        return False
    publish(run,run.root/"repeat.json",dict(review,input_id=binding))
    if run.uid in w.state.get("fallbacks",{}):
        from recovery import archive
        archive(run,w.state["fallbacks"][run.uid])
    w.meta=selection(run)
    publish(run,run.work/"selected.json",w.meta)
    w.done.append("selected")
    return True


def opening_check(w,key,source):
    run=w.run
    folder=run.folder(key)
    def ask(role,material,after,blind):
        row=w.job(key,role,digest(material),material,native=True,blind=blind,dest=f"{key}/records/{role}.json")
        if row is None:
            return
        if role=="opening":
            publish(run,folder/".opening.json",row["output"])
        return row["output"]
    def stills(options):
        publish(run,folder/".opening-pair.json",dict(input_id=digest(options),options=options))
        if not run.allow_media or not (folder/"opening-stills.json").is_file():
            w.need("Require local media permission and two isolated sheets for .opening-pair.json",key)
            return
        return images(folder,options)
    fits=None
    if run.b["category"]=="game" and not run.legacy:
        from story import opening_guard
        fits=opening_guard(source["beats"],run.b["facts"],run.load(key+"/plan.json")["representation"]=="illustration",
                           run.b["brand"],brand.purpose(bound(run,key))=="story")
    decision=decide(source,run.req["method"],ask,stills,fits)
    if decision:
        publish(run,folder/".opening-decision.json",decision)
    return decision


def votes(w,key,versions,left,right,criterion):
    judges=[]
    for i in range(3):
        a,b=(left,right) if i<(2 if right=="B" else 1) else (right,left)
        pair=[beats(versions[a]),beats(versions[b])]
        role=right+str(i+1)
        task="Choose pick 1, 2 or NONE. Give a concise reason, margin clear or close, and boolean objection for serious defects. Check hook, progression, payoff and implied promises. For each script give risks keyed 1 and 2 as lists of specificity, interruption, claim, pacing or clarity. Empty lists mean no concerns."
        task+=" Put preferences in reason. Flag implied features with their cues. Missing access to facts alone is no objection. Object to concrete deception, safety, meaning or comprehension failures."+brand.CURIOUS+" Return curiosity keyed 1 and 2 as PASS or HOLD."+criterion
        row=w.job(key,role,digest(pair),dict(task=task,scripts=pair),native=True)
        if row is not None:
            out=row["output"]
            check(str(out["pick"]) in ("1","2") and out.get("objection") is False and text(out["reason"]),
                  "Abstention or critical objection. No replacement ballots.")
            check(out.get("margin") in ("clear","close") and set(out["risks"])=={"1","2"} and
                  all(isinstance(tags,list) and set(tags)<=concerns.PATTERNS.keys() for tags in out["risks"].values()),
                  "Need margin and concerns for both scripts")
            curious=out.get("curiosity")
            check(isinstance(curious,dict) and set(curious)=={"1","2"} and set(curious.values())<={"PASS","HOLD"},
                  "Say PASS or HOLD on curiosity for both scripts")
            judges.append(dict(read_first=a,pick=(a,b)[int(out["pick"])-1],session=row["session"],
                               objection=False,reason=out["reason"],margin=out["margin"],
                               risks={a:out["risks"]["1"],b:out["risks"]["2"]},
                               curiosity={a:curious["1"],b:curious["2"]}))
    if len(judges)<3:
        return None
    winner=left if sum(j["pick"]==left for j in judges)>=2 else right
    check(right=="B" or sum(j["curiosity"][winner]=="PASS" for j in judges)>=2,
          "The winning script leaves the judges curious about the story, not the product. Rework the idea before more reviews")
    return dict(stage="script",champion=left,challenger=right,winner=winner,judges=judges)


def rank_scripts(w,key,versions,criterion):
    import ranking
    task=("Rank all three scripts best first. Return ranking as integers 1,2,3 in preferred order, "
          "margin clear or close, boolean objection for any critical defect, reasons and risks both keyed "
          "1,2,3. Give a specific reason for each and lists of specificity, interruption, claim, pacing "
          "or clarity. Judge hook, progression, payoff, credible product use and reason to explore. "
          "Put each concern under the affected script, even on favorites. Flag lost meaning, promotional interruptions and unsupported implications. "
          "Use an empty ranking to abstain. "+ranking.GUIDANCE)+brand.CURIOUS+(
          " Return curiosity keyed 1,2,3 as PASS or HOLD for each script.")+criterion
    if not w.run.replay or w.run.replay.get("kind")=="review-routing" or w.run.uid in w.state.get("fallbacks",{}):
        task+=" For a script-only objection identify one numbered position in blocker.script and tag the corresponding risk."
    replies=[]
    for role,order,scripts in ranking.panels(versions):
        receipt=w.job(key,role,digest(scripts),dict(task=task,scripts=scripts),
                      native=True,dest=f"{key}/records/{role}.json")
        if receipt:
            replies.append((order,receipt))
    judges=[ranking.ballot(order,row,inspect=True) for order,row in replies]
    blocks=[j["blocker"] for j in judges if j["objection"]]
    if blocks and any(b["scope"]!="script" or b["code"]=="safety" for b in blocks):
        if (len(blocks)==3 and len({b["code"] for b in blocks})==1
                and all(b["scope"]=="premise" and b["code"]!="safety" for b in blocks)):
            w.failed[key]=blocks
        raise ValueError("Script objection. "+blocks[0]["evidence"])
    choice=w.run.folder(key)/"split.json"
    return ranking.decide(judges,read(choice) if choice.is_file() else None) if len(judges)==3 else None


def script(w,key):
    run=w.run
    folder=run.folder(key)
    c=contract_for(bound(run,key),w.meta[key])
    if not (folder/"plan.json").exists():
        seed(run,key)
        run.load.cache_clear()
    if not (folder/"versions.json").exists():
        w.need("Draft A for the selected pitch, B with a different dramatic choice and C combining the strongest insights. Keep all three distinct." if run.ranked(key)
               else "Develop the seeded story and original A and challenger B",key)
        return False
    p=run.load(key+"/plan.json")
    adaptation(run,key)
    story_check=run.bi("story",key)["game_check"]
    criterion=(" "+story_check+" Flag implied controls, timing, abilities or rewards even in jokes.") if story_check and not run.legacy else ""
    versions=run.load(key+"/versions.json")
    for label,v in versions.items():
        require(v,"hook progression payoff",label)
        if run.b["category"]=="game" and not run.legacy:
            from story import gameplay, no_intro
            gameplay(v["beats"],run.b["facts"],p["representation"]=="illustration",choice=brand.purpose(bound(run,key))=="story")
            no_intro(v["beats"],run.b["brand"])
        check(v["direction"]==c and v["beats"][0]["start_s"]==0 and v["beats"][-1]["end_s"]==c["seconds"],
              f"{label} changed the selected contract")
    check(set(versions) in ({"A","B"},{"A","B","C"}),"Supply A and B, then C")
    unique([digest(beats(v)) for v in versions.values()],len(versions),"Distinct scripts")
    if run.ranked(key):
        if "C" not in versions:
            w.need("Complete C before the three-way ranking",key)
            return False
        contest=rank_scripts(w,key,versions,criterion)
        if not contest:
            return False
        rounds=[contest]
    else:
        first=votes(w,key,versions,"A","B",criterion)
        if first is None:
            return False
        publish(run,folder/".round-one.json",first)
        if "C" not in versions:
            w.need("Develop C from .round-one.json",key)
            return False
        second=votes(w,key,versions,first["winner"],"C",criterion)
        if second is None:
            return False
        rounds=[first,second]
    winner=rounds[-1]["winner"]
    publish(run,folder/".vote.json",dict(winner=winner,rounds=rounds))
    winning=versions[winner]
    changed=p["beats"]!=winning["beats"]
    if changed and w.revision(key,"script"):
        publish(run,folder/".revision-needed.json",dict(original=digest(winning["beats"]),corrected=digest(p["beats"])))
    source=winning
    if changed and w.revision(key,"script"):
        source=run.load(key+"/records/opening-source.json") if p["opening"]["kept_or_new"]=="new" else p
    report=concerns.collect(rounds,winner,source["beats"])
    if report["issues"]:
        publish(run,folder/".concerns.json",report)
        if not (folder/"resolutions.json").is_file():
            w.need("Resolve the winning script's flagged concerns in resolutions.json before the opening review",key)
            return False
        concerns.validate(report,run.load(key+"/resolutions.json"),source["beats"],run.b["facts"])
    decision=opening_check(w,key,source)
    if decision is None:
        return False
    if decision["kept_or_new"]=="new":
        publish(run,folder/"records/opening-source.json",dict(beats=source["beats"]))
    if not (folder/"director.json").exists():
        w.need("Resolve .vote.json and .opening-decision.json, complete plan and director.json",key)
        return False
    director=run.load(key+"/director.json")
    check(director["winner"]==winner and (not changed or w.revision(key,"script") or
          decision["kept_or_new"]=="new"),"Update the exact winning story")
    if run.ranked(key):
        rounds[0]["kept_from_loser"]=director["notes"]
    else:
        for row in rounds:
            row["kept_from_loser"]=director[row["challenger"]]
    if p.get("comparisons")!=rounds or p.get("version")!=winner:
        p=dict(p,version=winner,comparisons=rounds)
        publish(run,folder/"plan.json",p)
    adaptation(run,key,True)
    check_plan=run.bi("plan",key)
    reply=w.job(key,"script",check_plan["input_id"],dict(task=check_plan["script_task"],
                    beats=beats(p)),dest=f"{key}/records/script.json",native=True)
    if reply is None:
        return False
    review=run.bi("script",key)
    publish(run,folder/".perception.json",dict(input_id=review["promise_id"],perceived_promise=review["perception"],
                                             interest_reason=review["interest_reason"],notes=review["notes"],facts=review["facts"]))
    if not (folder/"promise.json").exists():
        w.need("Read .perception.json. "+review["remaining"],key)
        return False
    brand.verify_promise(review,run.load(key+"/promise.json"))
    return agreed(w,key,digest(beats(p)))


def agreed(w,key,story):
    """The user asked to approve every script: this exact one needs their words before anything is built."""
    if w.run.req.get("order",{}).get("scripts")!="wait":
        return True
    path=w.run.folder(key)/"script-yes.json"
    said=read(path) if path.is_file() else {}
    if said.get("script")==story and text(said.get("words")):
        return True
    w.need("Show the user this script in full and wait for their yes. On a yes write script-yes.json: "
           +'{"script": "'+story+'", "words": "their exact words"}. A changed script needs a new yes',key)
    return False
