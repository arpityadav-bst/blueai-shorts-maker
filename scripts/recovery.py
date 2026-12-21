"""One delegated, pre-media change of premise. Keep original evidence and caps."""
from core import check, digest, file_id, stable
from ledger import ensure_capacity, limits, profile, transaction, RANKED, REVIEW_ROLES
from selection import cleared
from work import move_old, publish


def archive(run,decision):
    # Finish an interrupted handoff without moving any replacement drafts.
    marker=run.work/"promotion.json"
    if marker.exists():
        stable(marker,decision)
        return
    for relative,expected in decision["files"].items():
        path=run.root/relative
        if path.exists():
            check(file_id(path)==expected,"Changed draft during promotion. Reconcile before resuming.")
            move_old(run,path)
    stable(marker,decision)


def promote(w):
    run=w.run
    options=cleared(run)
    if len(options)<2 or run.uid in w.state.get("fallbacks",{}):
        return
    # Only an entire first unit before any downstream reservations can change.
    if set(w.keys)!=set(run.slots) or any(v["by"]!="delegated" for v in w.meta.values()):
        return
    b=limits(run)
    files={}
    for key in w.keys:
        for name in ("versions.json","plan.json",".vote.json",".concerns.json","resolutions.json",
                     *(f"records/{role}.json" for role in RANKED)):
            path=run.folder(key)/name
            if path.is_file():
                files[key+"/"+name]=file_id(path)
    with transaction() as state:
        jobs={t:j for t,j in state["jobs"].items() if j["uid"]==run.uid and j["state"]!="not_started"}
        prior_reviews={"concepts","repeat","jury","smart-critique","clever-critique","crazy-critique",*RANKED}
        if any(j["state"]!="returned" or j["role"] in REVIEW_ROLES-prior_reviews for j in jobs.values()):
            return
        ballots={t:j for t,j in jobs.items() if j["role"] in RANKED}
        labels={k+"/"+r for k in w.keys for r in RANKED}
        if {j["slot"]+"/"+j["role"] for j in ballots.values()}!=labels:
            return
        pool=state["pools"][b["pool"]]
        check(not pool.get("overrun") and pool["limits"]==profile(b),"Resolve review budget first")
        fund=pool["funds"][run.uid]
        check(labels<=set(fund["done"]),"Reconcile previous comparison charges")
        fund["done"]=sorted(set(fund["done"])-labels)
        fund["remaining"]=sorted(set(fund["remaining"])|labels)
        ensure_capacity(state,b,steps=len(fund["remaining"]))
        decision=dict(pair=digest(options[:2]),files=files,jobs=sorted(ballots),objections=w.failed)
        state.setdefault("fallbacks",{})[run.uid]=decision
    archive(run,decision)
    w.meta=options[1]
    publish(run,run.work/"selected.json",w.meta)
    w.tasks.clear()
    w.needs.clear()
    w.need("Switched to the next cleared premise. Resume for fresh scripts. See .work/promotion.json")
