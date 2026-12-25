"""File-backed local commitments. No client, network, server or background worker."""
from contextlib import contextmanager, nullcontext
from datetime import datetime, timezone
from time import monotonic, sleep
from uuid import uuid4
from core import HOME, check, digest, file_id, identifier, norm, read, require, stable, text, willing, write_json
import os
import re

STATE=HOME/"state"


def now():
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def exclusive(path):
    """The OS releases the lock if a writer dies. Never infer job cancellation from that."""
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("a+b") as fd:
        if not fd.tell():
            fd.write(b"1")
            fd.flush()
        fd.seek(0)
        end=monotonic()+5
        while True:
            try:
                if os.name=="nt":
                    import msvcrt
                    msvcrt.locking(fd.fileno(),msvcrt.LK_NBLCK,1)
                else:
                    import fcntl
                    fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                break
            except OSError:
                check(monotonic()<end,"Another local writer is busy. No new work started.")
                sleep(.05)
        yield


def grab(path):
    """The lock on this file as an open file, or nothing when somebody else holds it. Closing it, or the end of the program, gives it back."""
    with path.open("ab") as fd:
        if not fd.tell():
            fd.write(b"1")
    fd=path.open("r+b",buffering=0)
    try:
        if os.name=="nt":
            import msvcrt
            msvcrt.locking(fd.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        return fd
    except OSError:
        fd.close()
        return None


def busy(path):
    """Whether somebody holds this lock now. The file itself stays on the disk, so only trying the lock tells."""
    try:
        got=grab(path)
    except OSError:
        return True
    if got:
        got.close()
    return not got


def running():
    """The runs whose batch is at work right now."""
    return [path.parents[1].name for path in sorted((HOME/"runs").glob("*/batch/batch.lock")) if busy(path)]


def number(x,label):
    check(type(x) is int and x>=0,f"{label} needs a nonnegative integer")
    return x


def workspace(run):
    root=run.root/".work"
    root.mkdir(exist_ok=True)
    check(root.resolve().parent==run.root,"Invalid work root")
    identity=root/"identity.json"
    if not identity.exists():
        stable(identity,dict(id=uuid4().hex,started=now()))
    run.uid=read(identity)["id"]
    run.work=root
    run.scope=digest([norm(run.req["brand"]),norm(run.req["campaign"]),norm(run.b["market"])])
    return root


def owner(run,key,premise):
    return digest([run.scope,run.slots[key]["platform"],norm(premise)])


def rounds(used):
    """Every correction counts once. Staging rounds are kept as a list."""
    return sum(len(x) if isinstance(x,list) else 1 for x in used.values())


def load_ledger():
    path=STATE/"commitments.json"
    return read(path) if path.exists() else dict(pools={},jobs={},repairs={},submissions={})


@contextmanager
def transaction():
    with exclusive(STATE/"writer.lock"):
        data=load_ledger()
        yield data
        write_json(STATE/"commitments.json",data,replace=True)


REVIEW_ROLES=frozenset("smart-critique clever-critique crazy-critique jury repeat B1 B2 B3 C1 C2 C3 opening opening-smart-critique opening-clever-critique opening-crazy-critique opening-text opening-memory opening-stills-1 opening-stills-2 script rough viewer marketing".split())


RECHECKS=frozenset(("smart-recheck","clever-recheck","crazy-recheck"))
RANKED=("rank1","rank2","rank3")
SEQUENTIAL=("B1","B2","B3","C1","C2","C3")
REVIEW_ROLES=REVIEW_ROLES | RECHECKS | set(RANKED) | {"concepts"}


def review_route(settings):
    """The active host identifies itself. Never infer a provider from installed CLIs."""
    if "host_reviews" in settings:
        check("codex_reviews" not in settings, "Choose one review route")
        review=settings["host_reviews"]
        require(review, "provider model", "Host reviewer")
        provider=identifier(review["provider"])
        check(provider!="local","Use the local worker profile for offline reviews")
        return provider,review
    if "codex_reviews" in settings:
        return "codex",settings["codex_reviews"]
    return None,None


def worker_for(settings,role):
    provider,review=review_route(settings)
    if role in REVIEW_ROLES and provider:
        return provider,review["model"]
    return settings.get("provider"),settings.get("model")


def limits(run):
    b=read(run.root/"limits.json")
    require(b,"pool model authority deadline","Local budget")
    identifier(b["pool"])
    check(b.get("provider")=="local","Only locally authorized workers can take these tickets")
    # With no manual allowance, fund the requested first group once. Never resize
    # an existing pool on resume, extension, or another machine's assumptions.
    provider,review=review_route(b)
    if "jobs" not in b or (provider and "jobs" not in review):
        prior=load_ledger()["pools"].get(b["pool"],{}).get("limits",{})
        floor=floor_for(run,run.pilots,True) if run.endpoint!="scout" else set()
        b.setdefault("repair_jobs",prior.get("repair_jobs",0))
        b.setdefault("jobs",prior.get("jobs",len(floor)+b["repair_jobs"]))
        if provider:
            count=sum(x.split("/")[-1] in REVIEW_ROLES for x in floor)
            cap="host_review_jobs" if "host_reviews" in b else "codex_review_jobs"
            review.setdefault("jobs",prior.get(cap,count+b["repair_jobs"]))
    if provider:
        require(review,"model authority","Independent review scope")
        check(review.get("approved") is True and text(review.get("uid")) and review["uid"]==getattr(run,"uid",None) and
              run.req.get("method")=="local-with-critiques" and
              type(review.get("jobs")) is int and review["jobs"]>0,
              "Require an explicit review-only cap bound to this private execution")
    for key in ("jobs","repair_jobs","max_input","max_output","seconds_per_job"):
        number(b[key],key)
    check(min(b["jobs"],b["max_input"],b["max_output"],b["seconds_per_job"])>0,"No job allowance")
    if "tokens" in b:
        number(b["tokens"],"tokens")
    deadline=datetime.fromisoformat(b["deadline"].replace("Z","+00:00"))
    check(deadline.tzinfo and deadline>datetime.now(timezone.utc),"Budget expired. Reconcile outstanding work first.")
    return b


def profile(b):
    out={k:b.get(k) for k in ("pool","jobs","repair_jobs","tokens","deadline","max_input","max_output","seconds_per_job")}
    if "codex_reviews" in b:
        out["codex_review_jobs"]=b["codex_reviews"]["jobs"]
    if "host_reviews" in b:
        host=b["host_reviews"]
        out.update(host_provider=host["provider"],host_model=host["model"],host_review_jobs=host["jobs"])
    return out


def floor_for(run,keys,ideas):
    # Protect all current group reviews before allowing a new independent job.
    roles=set()
    if ideas:
        lenses=["smart","clever","crazy"]
        roles.update(k+"/"+r for k in run.slots for r in lenses+["kill","jury"])
        if run.combined():
            roles.update(k+"/concepts" for k in run.slots)
        elif run.req["method"]=="local-with-critiques":
            roles.update(k+"/"+r+"-critique" for k in run.slots for r in lenses)
        roles.add("batch/repeat")
    if run.endpoint=="production":
        for k in keys:
            ballots=RANKED if run.ranked(k) else SEQUENTIAL
            roles.update(k+"/"+r for r in (*ballots,"opening","script","rough","viewer","marketing"))
    return roles


def estimate(run,keys,ideas=True):
    if (run.root/".work/identity.json").exists():
        run.uid=read(run.root/".work/identity.json")["id"]
    pending=set() if run.endpoint=="scout" else floor_for(run,keys,ideas)
    committed=0
    if getattr(run,"uid",None):
        state=load_ledger()
        retired=state.get("fallbacks",{}).get(run.uid,{}).get("jobs",[])
        for token,j in state["jobs"].items():
            if token in retired:
                continue
            if j["uid"]==run.uid and j["state"] in ("returned","pending"):
                pending.discard(j["slot"]+"/"+j["role"])
                committed+=j["state"]=="pending"
    n=len(pending)
    roles=[x.split("/")[-1] for x in pending]
    reviews=sum(role in REVIEW_ROLES for role in roles)
    from studio import missing_inputs
    gaps=missing_inputs(run) if run.endpoint=="production" else []
    if run.endpoint!="scout":
        try:
            run.bi("brief")
        except (ValueError,KeyError,TypeError,OSError) as exc:
            gaps.append("Brand evidence: "+str(exc))
    result=dict(base_jobs=n,independent_reviews=reviews,already_pending=committed,
                extra_viewer_turns=roles.count("viewer"),production_gaps=gaps,
                excludes="Conditional checks, repairs, host work, media and human time")
    if not (run.root/"limits.json").exists():
        return dict(result,dispatch=False,credits=None,external_fees=None,
                    next_step="Resolve gaps locally" if gaps else "Use the authorized scope and worker profile")
    b=limits(run)
    provider,_=review_route(b)
    return dict(result,repair_jobs=b["repair_jobs"],max_tokens=(n+b["repair_jobs"])*(b["max_input"]+b["max_output"]),
                serial_worker_seconds=n*b["seconds_per_job"],deadline=b["deadline"],
                review_provider=provider or "local",codex_review_jobs=reviews if provider=="codex" else 0,
                external_fees=None if provider else 0)


def ensure_capacity(state,b,provider=None,steps=1):
    """Protect other jobs, buffers and review ceilings during dispatch and recovery."""
    pool=state["pools"][b["pool"]]
    groups=pool["funds"].values()
    protected=sum(len(g["remaining"])+g["buffer"] for g in groups)
    needed=protected+int(provider is not None)
    reviewer,review=review_route(b)
    if reviewer:
        taken=sum(j["pool"]==b["pool"] and j["provider"]==reviewer and j["state"]!="not_started"
                  for j in state["jobs"].values())
        held=sum(x.split("/")[-1] in REVIEW_ROLES for g in groups for x in g["remaining"])
        check(taken+held+(provider==reviewer)<=review["jobs"],
              "Review ceiling would displace a required check")
    deadline=datetime.fromisoformat(b["deadline"].replace("Z","+00:00"))
    check((deadline-datetime.now(timezone.utc)).total_seconds()>=steps*b["seconds_per_job"],
          "Not enough time left for this job")
    check(pool["jobs"]+needed<=b["jobs"],"Insufficient remaining jobs including required reviews and repair buffer")
    if "tokens" in b:
        check(pool["tokens"]+needed*(b["max_input"]+b["max_output"])<=b["tokens"],
              "Insufficient token budget for required work")


def reserve(run,task,keys,ideas,shared=None):
    b=limits(run)
    provider,model=worker_for(b,task["role"])
    check((task["provider"],task["model"])==(provider,model),"Worker changed before reservation")
    if provider!="local" and run.endpoint=="production":
        from studio import missing_inputs
        gaps=missing_inputs(run)
        check(not gaps,"Before hosted production reviews resolve "+", ".join(gaps))
    token=task["id"]
    label=task["slot"]+"/"+task["role"]
    ceiling=b["max_input"]+b["max_output"]
    check(task["estimate"]<=b["max_input"],"Estimated input over limit. Reduce the packet without removing evidence.")
    with transaction() if shared is None else nullcontext(shared) as state:
        check(token not in state["jobs"],"Already reserved. Reconcile the existing job.")
        pool=state["pools"].setdefault(b["pool"],dict(limits=profile(b),funds={},jobs=0,tokens=0))
        check(not pool.get("overrun"),"Worker exceeded its token bound. Reconcile the budget before dispatch")
        check(pool["limits"]==profile(b),"Conflicting limits for a shared pool")
        groups=pool["funds"]
        fund=groups.setdefault(run.uid,dict(remaining=[],done=[],buffer=b["repair_jobs"]))
        if fund.pop("closed",False):
            fund["buffer"]=b["repair_jobs"]
        remaining=(set(fund["remaining"]) | floor_for(run,keys,ideas))-set(fund["done"])
        if label in remaining:
            remaining.remove(label)
        elif fund["buffer"] and (task["role"] in RECHECKS or label in fund["done"] and task["revision"]>0):
            fund["buffer"]-=1
        fund["done"]=sorted(set(fund["done"])|{label})
        fund["remaining"]=sorted(remaining)
        ensure_capacity(state,b,provider)
        resource=task["resource"]
        prior=state["submissions"].get(resource)
        if prior:
            check(prior["state"]!="pending","Another attempt still needs reconciliation")
            check(prior["content"]!=task["content"],"Existing verdict for unchanged material. No reroll.")
            check(task["role"] not in RANKED+SEQUENTIAL,"No repeat script contest")
            check(prior["revision"]!=task["revision"],"Revision requires an authorized repair record")
        pool["jobs"]+=1
        pool["tokens"]+=ceiling
        item=dict(uid=run.uid,pool=b["pool"],slot=task["slot"],role=task["role"],reserved=ceiling,
                  previous=prior,
                  started=now(),state="pending",resource=resource,revision=task["revision"],content=task["content"],
                  model=model,provider=provider,max_input=b["max_input"],max_output=b["max_output"])
        state["jobs"][token]=item
        state["submissions"][resource]=dict(state="pending",revision=task["revision"],content=task["content"],job=token)
    return item


def settle(run,token,path):
    """Settle a known outcome even after permission expires. Never retry an ambiguous one."""
    identifier(token)
    reply=read(path)
    check(reply.get("id")==token,"Reply belongs to a different job")
    archived=run.work/"receipts"/(token+".json")
    with transaction() as state:
        job=state["jobs"][token]
        check(job["uid"]==run.uid,"Another execution owns this job")
        if job["state"]!="pending":
            check(digest(reply)==job["receipt"],"Cannot replace a previous response")
            return
        require(reply,"session finished model provider","Response")
        check(reply["model"]==job["model"] and reply["provider"]==job["provider"],"Wrong worker")
        end=datetime.fromisoformat(reply["finished"].replace("Z","+00:00"))
        check(end.tzinfo and datetime.fromisoformat(job["started"])<=end<=datetime.now(timezone.utc),
              "Invalid completion time")
        pool=state["pools"][job["pool"]]
        if reply.get("state")=="not_started":
            require(reply,"evidence","Confirmed non-execution")
            check(not reply.get("output"),"A completed response cannot be cancelled")
            used=0
            pool["jobs"]-=1
            fund=pool["funds"][run.uid]
            label=job["slot"]+"/"+job["role"]
            if job["previous"] is None and label in fund["done"]:
                fund["done"].remove(label)
                fund["remaining"].append(label)
            if job["previous"]:
                state["submissions"][job["resource"]]=job["previous"]
            else:
                del state["submissions"][job["resource"]]
            job["state"]="not_started"
        else:
            check(reply.get("state")=="returned" and isinstance(reply.get("output"),dict) and reply["output"],
                  "Unknown outcome. Keep the reservation open")
            check(reply.get("isolated") is True or job["role"]=="kill" or
                  (run.req.get("method")=="local-with-critiques" and job["role"] in
                   ("smart","clever","crazy","opening-smart","opening-clever","opening-crazy")),
                  "Missing isolation")
            if pool["limits"].get("host_provider"):
                # Reject a reused reviewer even across parallel slots and local draft sessions.
                if job["role"] in REVIEW_ROLES:
                    check(all(j.get("session")!=reply["session"] for j in state["jobs"].values()
                              if j["uid"]==run.uid),"Reused independent reader")
                job["session"]=reply["session"]
            usage=reply.get("usage",{})
            check(isinstance(usage,dict),"Usage must be an object")
            job["usage"]=usage
            used=job["reserved"]
            if "input" in usage and "output" in usage:
                x=number(usage["input"],"input tokens")
                y=number(usage["output"],"output tokens")
                used=x+y
                if x>job["max_input"] or y>job["max_output"]:
                    pool["overrun"]=token
            job["state"]="returned"
            state["submissions"][job["resource"]]["state"]="returned"
        stable(archived,reply)
        pool["tokens"]+=used-job["reserved"]
        job.update(finished=reply["finished"],receipt=digest(reply))


def summary(run):
    s=load_ledger()
    rows=[(k,v) for k,v in s["jobs"].items() if v["uid"]==run.uid]
    pools={v["pool"] for _,v in rows}
    out={}
    for name in pools:
        pool=s["pools"][name]
        held=sum(len(g["remaining"])+g["buffer"] for g in pool["funds"].values())
        out[name]=dict(used_or_pending=pool["jobs"],protected=held,free=pool["limits"]["jobs"]-pool["jobs"]-held,
                       tokens_charged_or_reserved=pool["tokens"],overrun=pool.get("overrun"))
    reviews=[v.get("usage",{}) for _,v in rows if v["state"]=="returned" and v["role"] in REVIEW_ROLES]
    def measured(field):
        if reviews and all(type(r.get(field)) is int for r in reviews):
            return sum(r[field] for r in reviews)
    return dict(pools=out,pending=[k for k,v in rows if v["state"]=="pending"],
                reviews=dict(completed=len(reviews),input=measured("input"),cached=measured("cached"),output=measured("output")))


def close_fund(run):
    with transaction() as state:
        check(not any(v["uid"]==run.uid and v["state"]=="pending" for v in state["jobs"].values()),
              "Outstanding reservations remain")
        for pool in state["pools"].values():
            if run.uid in pool["funds"]:
                pool["funds"][run.uid].update(remaining=[],buffer=0,closed=True)


def extend(run,target,words,allow_media):
    """Append the requested endpoint without changing the immutable creative brief."""
    from core import STAGES
    media_only=run.endpoint==target=="production" and allow_media and not run.allow_media
    check(media_only or target in STAGES and STAGES.index(target)>STAGES.index(run.endpoint),
          "Choose a later private stage or authorize local media for the current production")
    check(text(words) and (not allow_media or target=="production") and
          willing(words),"Need an explicit user decision for this scope: these words are no plain yes")
    batched=run.endpoint=="ideas" and (run.root/"batch/state.json").is_file()  # the ideas were picked by `batch RUN`: that is this endpoint, done
    checkpoint=read(run.work/"checkpoint.json") if (run.work/"checkpoint.json").is_file() else {}
    check(batched or checkpoint.get("requested")==run.endpoint and (media_only or checkpoint["state"]=="DONE"),
          "Complete the current endpoint first")
    entry=dict(request=digest(run.req),to=target,prior=run.endpoint,at=now(),words=words,allow_media=bool(allow_media))
    with transaction() as state:
        check(not any(j["uid"]==run.uid and j["state"]=="pending" for j in state["jobs"].values()),
              "Reconcile outstanding jobs first")
        extensions=state.setdefault("extensions",{})
        prior=extensions.get(run.uid,{})
        check(prior.get("to",run.req["stage"])==run.endpoint and
              prior.get("allow_media",run.req.get("allow_local_media") is True)==run.allow_media,"Concurrent stage change")
        extensions[run.uid]=entry
        state.setdefault("scope_history",[]).append(dict(entry,uid=run.uid))
    return dict(endpoint=target,media_allowed=entry["allow_media"],next_action="batch" if batched else "resume",delivery=False,
                **({"next":"Settle the look and the voice in batch.json (SKILL.md, steps 2b and 2c), then start `batch` again: it goes on with the ideas that were picked"} if batched else {}))


def verify_acceptance(run,fingerprint):
    row=read(run.root/"acceptance.json")
    check(load_ledger().get("acceptance",{}).get(run.uid)==digest(row) and
          row.get("uid")==run.uid and row.get("accepted") is True and
          row.get("bundle")==fingerprint and text(row.get("user_words")),
          "Missing acceptance for the current examples and execution")
