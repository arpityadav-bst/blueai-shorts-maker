"""Per-slot creative selection. Jury labels never convey the hidden premise IDs."""
from collections import defaultdict
from core import *
from scout import collect, direction, passed_over, recommend, scout_sources, studied

TAGS = ("subject","decision","emotion","hook","reversal","payoff")


def bind(run):
    run.stage("ideas")
    import order
    from batch_parts import facts_id
    first = not (run.root/"binding.json").exists()
    if first:
        order.followed(run)
        scout_sources(run)
    advice=recommend(run)
    check(advice["recommendation_id"]==run.load("choices.json")["recommendation_id"],"Show the latest recommendations first")
    observed = collect(run)
    check(digest(observed) == digest(run.load("observations.json")) == run.load("choices.json")["evidence_id"],
          "Show the current research before binding")
    check(run.req["method"] in ("independent","local-with-critiques"), "Specify the actual exercise method")
    brief_id = run.bi("brief")["brief_id"]
    slots = {k: direction(run,k,observed) for k in run.slots}
    if first:
        order.kept(run, advice)
    left = passed_over(run,observed) if first else {}
    study = studied(run,observed) if first else {}
    owner = {}
    for key, slot in slots.items():
        c=slot["direction"]
        for src in slot["source_mode"].split("+"):
            options=advice["platforms"][slot["platform"]][src]
            import trial
            tried = trial.ranked(run, advice, slot["platform"], src, options) if options and src != "reference" else options  # where the formats were tried on this brand, that order is the one a film departs from
            if first and (not tried or c[src]!=tried[0]["format"]):  # what is bound was checked when it was bound: a date that passed since then changes no order under a film
                require(c,"departure",key)
        for pid in slot.get("premises", {}):
            check(owner.setdefault(pid, slot["pair"]) == slot["pair"], "Shared premise assigned twice")
        slot["brief_id"] = brief_id
        stable(run.folder(key) / "slot.json", slot)
    stable(run.root / "binding.json", dict(request=digest(run.req), slots={k:digest(x) for k,x in slots.items()},studied=study,facts_id=facts_id(read(run.brief)),**({"passed_over":left} if left else {})) if first else run.load("binding.json"))
    return {k:dict(source=v["source_mode"], seconds=v["direction"]["seconds"],recipe=v["recipe"],
                   observed=v["observed_seconds"],reason=v["direction"]["reason"]) for k,v in slots.items()}


@lru_cache(maxsize=None)
def bound(run, key):
    run.stage("ideas")
    binding = run.load("binding.json")
    check(digest(run.req)==binding["request"], "Changed request needs a new selection")
    saved = run.load(key+"/slot.json")
    check(digest(saved)==binding["slots"][key], "Slot changed since selection")
    check(saved["brief_id"]==brief_key(run), "Changed brand evidence. Revisit affected selection")
    check(digest(direction(run,key,collect(run)))==digest({k:v for k,v in saved.items() if k!="brief_id"}),
          "Direction or source changed")
    return saved


@lru_cache(maxsize=None)
def brief_key(run):
    return run.bi("brief")["brief_id"]


def creative(run, action, key, lens=None):
    slot = bound(run,key)
    result = run.bi(action,key,lens=lens)
    if action == "packet":
        c = slot["direction"]
        source={}
        for name in slot["source_mode"].split("+"):
            view=collect(run)[slot["platform"]][name]["formats"][c[name]]
            if name=="campaign":
                source[name]=dict(result=view["result"],limit=view["limit"])
            else:
                source[name]=dict(appeal=view["appeal"],risk=view["risk"],support=view["confidence"],
                                  observed={k:view["examples"][0][k] for k in ("opening","middle","ending")})
                study=run.load("binding.json").get("studied",{}).get(key,{}).get(name)
                if study:
                    source[name]["how_it_works"]=study
                    source[name]["use"]="Rebuild the engine with this product's own problem and rounds. Keep must_not_be_dropped. Copying the title, the plot or the look alone is a failure"
        result["material"]["source_evidence"]=source
        result["material"].update(style=c["style"], seconds=c["seconds"], timing_basis=c["timing_basis"],
            observed_seconds=slot["observed_seconds"], audience_question=c["audience_question"],
            source_contribution=c["contributions"], verified_fact_ids=c["facts"])
        if "pair" in slot:
            result["material"]["shared_alternatives"] = slot["premises"]
            result["material"]["adapt"]="Share the premise. Invent the opening, reveal and last image for this platform using the selected source's appeal. If no treatment fits, flag the gap rather than changing the trend."
    if action == "kill":
        options(run,key)
    return result


def options(run,key):
    slot = bound(run,key)
    kill = run.load(key+"/records/kill.json")["output"]
    out = {}
    for label, entry in kill["pool"].items():
        if label == kill["control"]:
            continue
        pid = identifier(entry["premise"])
        check(pid not in out, "Repeated premise in slot")
        if "pair" in slot:
            check(pid in slot["premises"], "Unassigned premise in paired selection")
        require(entry, " ".join(TAGS)+" outcome", label)
        check(entry["fact"] in slot["direction"]["facts"], "Unsourced idea")
        check(run.b["category"]!="game" or run.b["facts"][entry["fact"]].get("move"),"A feature name cannot carry an idea")
        check(type(entry["freshness"]) is int and 0<=entry["freshness"]<=5, "Use a grounded novelty score 0 to 5")
        out[pid] = dict(entry, label=label)
    if "pair" in slot:
        check(set(out)==set(slot["premises"]), "Match the same premise pool before independent juries")
    return out


@lru_cache(maxsize=None)
def candidates(run, key):
    pool = options(run,key)
    jury = run.bi("jury",key)
    reasons = run.load(key+"/records/jury.json")["output"]["reasons"]
    return {pid:dict(item,rank=jury["qualified"].index(item["label"])+1,reason=reasons[item["label"]],
                     selection_id=jury["selection_id"]) for pid,item in pool.items() if item["label"] in jury["qualified"]}


def units(run):
    from work import dropped
    done = set(dropped(run,early=True))
    for key, meta in run.slots.items():
        if key not in done:
            ids = run.groups[meta["pair"]] if "pair" in meta else [key]
            done.update(ids)
            yield ids


def shortlist(run,ids):
    lists = [candidates(run,k) for k in ids]
    common = set.intersection(*(set(c) for c in lists))
    def score(pid):
        return (max(c[pid]["rank"] for c in lists), -min(c[pid]["freshness"] for c in lists),
                sum(c[pid]["rank"] for c in lists),pid)
    return sorted(common,key=score)


def finalists(run):
    result = {}
    for ids in units(run):
        try:
            common = shortlist(run,ids)
            result[ids[0]] = dict(qualified=common, status="CHOOSE" if common else "SHORTFALL",
                options={k:{pid:[x["pitch"],x["rank"],x["reason"]] for pid,x in candidates(run,k).items()} for k in ids})
        except (ValueError,KeyError,OSError) as err:
            result[ids[0]] = dict(status="HOLD",reason=str(err))
    return result


def tokens(value):
    return set(re.findall(r"\w{3,}",norm(value))) - {"the","and","with","this","from","that","for"}


@lru_cache(maxsize=None)
def repeat_index(run):
    path = run.root / "used-ideas.md"
    if not path.exists():
        require(run.req,"history_gap","Request")
        return [],run.req["history_gap"]
    rows = [x.strip() for x in path.read_text(encoding="utf-8-sig").splitlines() if x.strip() and not x.startswith("#")]
    check(rows,"Empty history. Report the gap explicitly")
    return [(x,tokens(x)) for x in rows],file_id(path)


@lru_cache(maxsize=None)
def available(run,first):
    """Exclude exact past pitches on either platform before delegated selection."""
    ids=next(group for group in units(run) if group[0]==first)
    history=[norm(line) for line,_ in repeat_index(run)[0]]
    choices=[pid for pid in shortlist(run,ids)
             if not any(norm(candidates(run,key)[pid]["pitch"]) in line for key in ids for line in history)]
    check(choices,"Exact repeats exhaust the qualified shortlist for "+first)
    return choices


@lru_cache(maxsize=None)
def slate(run,alternate=None):
    choices = run.load("picks.json")
    previous,history_id = repeat_index(run)
    owners, rows, selected = {}, {}, {}
    flags = defaultdict(list)
    axes = {tag:defaultdict(list) for tag in TAGS}
    for ids in units(run):
        choice = choices[ids[0]]
        eligible = shortlist(run,ids)
        pid = choice["premise"]
        check(pid in eligible, f"{ids[0]} has no such eligible premise")
        check(pid not in owners, f"{pid} cannot fill multiple slots")
        owners[pid] = ids[0]
        require(choice, "authority", ids[0])
        check(choice["by"] in ("user","delegated"),"Needs selection authority")
        if choice["by"]=="delegated":
            order=available(run,ids[0])
            check(text(run.req.get("delegate_picks")) and pid==order[0], "Use the qualified ranking for delegated selection")
            if alternate is not None:
                check(alternate in order[1:] and len(ids)==len(run.slots),"Ineligible alternative")
                pid=alternate
        for key in ids:
            item = candidates(run,key)[pid]
            selected[key] = dict(item,by=choice["by"],authority=choice["authority"])
            textrow = " ".join([item["pitch"]]+[item[t] for t in TAGS])
            words = tokens(textrow)
            peers = []
            for other,(prior,bag) in rows.items():
                if prior["premise"]==pid:
                    continue
                same = {t for t in TAGS if norm(item[t])==norm(prior[t])}
                check(not {"decision","reversal","payoff"} <= same and norm(item["pitch"])!=norm(prior["pitch"]),
                      f"Same premise under different names in {key} and {other}")
                if len(same)>=2 or len(words & bag)/max(1,len(words | bag)) >= .35:
                    peers.append(other)
                    flags[other].append(key)
            flags[key].extend(peers)
            rows[key] = (item,words)
            for t in TAGS:
                axes[t][norm(item[t])].append(key)
    concentration = {k:{v:ids for v,ids in group.items() if len({selected[i]["premise"] for i in ids})>1}
                     for k,group in axes.items()}
    for key, (item,words) in rows.items():
        shortlist_rows = sorted(previous,key=lambda x:len(words & x[1])/max(1,len(words|x[1])),reverse=True)[:5]
        exact = any(norm(item["pitch"]) in norm(x[0]) for x in previous)
        check(not exact, f"Exact repeat in history for {key}")
        selected[key].update(nearby=flags[key],history=[x[0] for x in shortlist_rows])
    return dict(input_id=digest([history_id,selected]),selected=selected,concentration=concentration,
                history_gap=run.req.get("history_gap") if not previous else None)


@lru_cache(maxsize=None)
def repeat_options(run):
    """One bounded packet for a delegated single or shared first idea."""
    main=slate(run)
    ids=next(units(run))
    options={"primary":main}
    if (len(ids)==len(run.slots) and main["selected"][ids[0]]["by"]=="delegated"
            and not run.legacy and all(run.ranked(k) for k in ids)):
        for n,pid in enumerate(available(run,ids[0])[1:],1):
            options["backup"+str(n)]=slate(run,pid)
    return options


def repeat_binding(options):
    if len(options)==1:
        return options["primary"]["input_id"]
    return digest({k:o["input_id"] for k,o in options.items()})


def complete_history(run):
    """Every earlier idea for the repeat reader, or nothing when it would not fit one packet."""
    rows=[x[:240] for x,_ in repeat_index(run)[0]]
    return rows if 5<len(rows) and sum(map(len,rows))<=400000 else []


def qualified_option(batch,results,complete=False):
    """complete: the reader held every earlier idea. Only then does the user's own yes to a CLOSE film stand without the reader's expanded mark."""
    out = {}
    for key,row in batch["selected"].items():
        decision = results[key]
        require(decision,"reason",key)
        check(decision["verdict"] in ("NEW","CLOSE"),f"Repeat or uncertain verdict at {key}")
        if row["nearby"] or decision["verdict"]=="CLOSE" or decision.get("ambiguous") is not False:
            settled=complete and decision["verdict"]=="CLOSE" and text(decision.get("user_decision"))
            check(decision.get("expanded") is True or settled,"Expand semantic comparison to full available history")
        if decision["verdict"]=="CLOSE":
            check(row["by"]=="user" or text(decision.get("user_decision")),"A close match needs an explicit user decision")
            require(decision,"user_decision",key)
        out[key] = {k:v for k,v in row.items() if k not in ("history","nearby")}
    return out


def user_cleared(run,review):
    """A CLOSE verdict stays CLOSE. The user may accept it for one exact premise and one exact comparison."""
    path=run.root/"close-match.json"
    out={}
    for key,row in (read(path) if path.is_file() else {}).items():
        require(row,"premise input_id reason user_decision question","Close match decision")
        if row["input_id"]==review["input_id"] and review["results"].get(key,{}).get("verdict")=="CLOSE":
            out[key]=row
    return out


@lru_cache(maxsize=None)
def cleared(run):
    options=repeat_options(run)
    review=run.load("repeat.json")
    check(review["input_id"]==repeat_binding(options),"Stale repeat check")
    require(review,"diversity_reason","Variety review")
    approved=[]
    accepted=user_cleared(run,review)
    for name,batch in options.items():
        decisions=review["results"] if name=="primary" else review.get("alternatives",{}).get(name)
        if name=="primary" and isinstance(decisions,dict):
            decisions={k:dict(d,user_decision=accepted[k]["user_decision"])
                       if k in accepted and accepted[k]["premise"]==batch["selected"][k]["premise"] else d
                       for k,d in decisions.items()}
        if decisions is None and name!="primary":
            continue
        check(isinstance(decisions,dict) and set(decisions)==set(batch["selected"]),"Missing repeat decisions")
        for k,d in decisions.items():
            require(d,"reason verdict",k)
            check(d["verdict"] in ("NEW","CLOSE","REPEAT"),"Unknown repeat verdict")
        delegated=all(item["by"]=="delegated" for item in batch["selected"].values())
        if delegated and any(d["verdict"]=="REPEAT" or d["verdict"]=="CLOSE" and not text(d.get("user_decision"))
                             for d in decisions.values()):
            continue
        if name!="primary" and any(d.get("ambiguous") is not False and d.get("expanded") is not True for d in decisions.values()):
            continue
        approved.append(qualified_option(batch,decisions,bool(complete_history(run))))
    check(approved,"Repeat or uncertain verdict. No reviewed eligible backup.")
    return approved


@lru_cache(maxsize=None)
def selection(run):
    options=cleared(run)
    identity=run.root/".work/identity.json"
    if identity.is_file():
        from ledger import load_ledger
        decision=load_ledger().get("fallbacks",{}).get(read(identity)["id"])
        if decision:
            check(len(options)>1 and decision["pair"]==digest(options[:2]),"Changed backup decision")
            return options[1]
    return options[0]
