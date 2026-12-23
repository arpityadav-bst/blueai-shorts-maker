"""Minimal local work packets and authenticated-by-caller review provenance."""
from core import *
from ledger import load_ledger, now, owner, reserve, rounds, transaction, worker_for
from collections import defaultdict


def publish(run,path,value):
    """Keep superseded evidence before exposing changed derived files."""
    if path.exists():
        old=read(path)
        if old==value:
            return
        stable(run.work/"previous"/digest(old)/path.name,old)
    write_json(path,value,replace=True)
    run.load.cache_clear()


def move_old(run,path):
    if path.exists():
        dst=run.work/"previous"/file_id(path)/path.name
        dst.parent.mkdir(exist_ok=True,parents=True)
        if dst.exists():
            check(file_id(dst)==file_id(path),"Archive mismatch")
            dst=dst.with_name(digest(now())[:12]+"-"+path.name)
        os.replace(path,dst)
        run.load.cache_clear()


def dropped(run,early=False):
    path=run.root/".work/dropped.json"
    rows=read(path) if path.is_file() else {}
    return {k:v for k,v in rows.items() if v.get("stage")=="ideas"} if early else rows


def redo_cut(run,key,why):
    """The writer's own elimination broke a rule after it was filed. Set it aside, once, and ask again. Never a review."""
    from selection import creative
    check(text(why),"Say what was wrong with the cut")
    try:
        creative(run,"kill",key)
    except (KeyError,TypeError,ValueError):
        pass
    else:
        raise ValueError("This cut follows the rules. It stands")
    with transaction() as state:
        mine={j["role"]:j for j in state["jobs"].values() if j["uid"]==run.uid and j["slot"]==key and j["state"]!="not_started"}
        job=mine.get("kill")
        check(job and job["state"]=="returned" and "jury" not in mine,"No filed cut to redo before the jury")
        fund=state["pools"][job["pool"]]["funds"][run.uid]
        check(fund["buffer"]>0,"No repair job left")
        fund["buffer"]-=1
        job.update(state="withdrawn",withdrawn=dict(reason=why,at=now()))
        del state["submissions"][job["resource"]]
    return dict(redo=key,requires="A new kill draft")


def drop(run,key,why):
    """Leave one video out for good so the rest can finish. Its evidence stays."""
    run.folder(key)
    check(text(why),"Say why this video is dropped")
    check(key not in run.pilots,"The first video of a platform sets the standard for the rest. Repair it or start a new run")
    early=not any((run.root/x).is_file() for x in ("repeat.json","groups.json"))
    check(early or (run.root/"groups.json").is_file(),"Drop a video before the shared comparison or once its group is in production")
    check(not any(j["uid"]==run.uid and j["slot"]==key and j["state"]=="pending" for j in load_ledger()["jobs"].values()),
          "Reconcile pending jobs first")
    rows=dropped(run)
    check(key not in rows,"Already dropped")
    write_json(run.work/"dropped.json",dict(rows,**{key:dict(reason=why,at=now(),**({"stage":"ideas"} if early else {}))}),replace=True)
    return dict(dropped=key,left=[k for k in run.slots if k not in rows and k!=key])


def repair_idea(run,key,lens,why):
    from selection import bound
    from creative import corrected
    slot=bound(run,key)
    check(lens in brand.MINDS and slot["method"]=="local-with-critiques" and text(why),"Name the held exercise and reason")
    folder=run.folder(key)
    change=read(folder/"correction.json")
    check(set(change)=={"index","premise","replacement"} and text(change["premise"]), "Specify index, premise and replacement")
    if "pair" in slot:
        check(change["premise"] in slot["premises"],"Unknown paired premise")
    subject=owner(run,key,change["premise"])
    with transaction() as state:
        jobs={j["role"]:(t,j) for t,j in state["jobs"].items() if j["uid"]==run.uid and j["slot"]==key and j["state"]!="not_started"}
        check("kill" not in jobs and all(j["state"]=="returned" for t,j in jobs.values()),"Resolve before elimination and after outstanding critiques")
        def original(role):
            token,j=jobs[role]
            row=read(run.work/"receipts"/(token+".json"))
            check(digest(row)==j["receipt"],"Changed review evidence")
            return row["output"]
        review=original("concepts")[lens] if run.combined() else original(lens+"-critique")
        corrected(original(lens),review,change,lens,run.b["facts"])
        used=state["repairs"].setdefault(subject,{})
        repairs=state.setdefault("idea_repairs",{}).setdefault(run.uid,{})
        check("creative" not in used and key not in repairs,"Creative correction already spent")
        used["creative"]=dict(reason=why,at=now(),uid=run.uid)
        repairs[key]=dict(lens=lens,change=change)
    return dict(corrected=key,lens=lens,requires="Independent recheck")


STAGING={"action","consequence","contacts","safe_area","identity","timing","sound"}
STAGING_ROUNDS=2


def record_repair(run,key,kind,why):
    from selection import selection
    run.stage("production")
    run.folder(key)
    check(kind in ("creative","mechanical","staging") and text(why),"Name the kind and evidence for the repair")
    item=selection(run)[key]
    subject=owner(run,key,item["premise"])
    with transaction() as state:
        had_review=any(j["uid"]==run.uid and j["slot"]==key and j["state"]=="returned"
                       and j["role"] in ("opening","script","rough","viewer","marketing") for j in state["jobs"].values())
        check(had_review,"A submitted review is required before using a repair")
        check(not any(j["slot"]==key and j["uid"]==run.uid and j["state"]=="pending"
                      for j in state["jobs"].values()),"Reconcile pending jobs first")
        used=state["repairs"].setdefault(subject,{})
        if kind=="staging":
            spent=used.setdefault("staging",[])
            check(len(spent)<STAGING_ROUNDS,"Both staging rounds are spent. Drop this film and give the slot to the next premise")
            token=state["submissions"].get(digest([subject,"rough"]),{}).get("job")
            job=state["jobs"].get(token,{})
            check(job.get("state")=="returned" and job["uid"]==run.uid,"A staging round needs a returned rough review")
            row=read(run.work/"receipts"/(token+".json"))
            check(digest(row)==job["receipt"],"Changed review evidence")
            held={k for k,v in row["output"].items() if v=="HOLD"}
            check(held and held<=STAGING,"A staging round fixes only what the picture shows. Story, truth and copy need their own repair")
            check(token not in [x["job"] for x in spent],"This rough review already has its staging round")
            spent.append(dict(reason=why,held=sorted(held),job=token,at=now(),uid=run.uid))
            return {"recorded":kind,"slot":key,"remaining_staging":STAGING_ROUNDS-len(spent)}
        check(kind!="mechanical" or len(used.get("staging",[]))<STAGING_ROUNDS,"Both staging rounds are spent. Drop this film and give the slot to the next premise")
        check(kind not in used,"Repair allowance already used for this premise and platform")
        if kind=="mechanical":
            check((run.folder(key)/"scene.json").exists(),"No mechanical scene to correct")
        used[kind]=dict(reason=why,at=now(),uid=run.uid)
    return {"recorded":kind,"slot":key,"remaining":sorted({"creative","mechanical"}-used.keys())}


class Work:
    def __init__(self,run):
        self.run=run
        self.state=load_ledger()
        self.needs=defaultdict(list)
        self.tasks={}
        self.first_reviews=set()
        self.failed={}
        self.waiting=[]
        self.done=[]
        self.keys=run.pilots
        self.ideas=True
        self.meta={}
        self.used={}
        for token in self.state.get("fallbacks",{}).get(getattr(run,"uid",None),{}).get("jobs",[]):
            old=read(run.work/"receipts"/(token+".json"))
            check(digest(old)==self.state["jobs"][token]["receipt"],"Archived vote changed")
            self.used[old["session"]]=token
        self.job_ids=defaultdict(list)
        settings=run.root/"limits.json"
        self.worker=read(settings) if settings.is_file() else {}
        self.methods=run.methods
        self.intent=run.endpoint

    def need(self,action,key="run"):
        row=self.needs[action]
        if key not in row:
            row.append(key)

    def required(self,*names):
        missing=False
        for name in names:
            if not (self.run.root/name).is_file():
                self.need("Supply "+name)
                missing=True
        return not missing

    def subject(self,key):
        if key in self.meta:
            return owner(self.run,key,self.meta[key]["premise"])
        # A new selected direction can use the same slot next week.
        if key=="batch":
            return digest([self.run.scope,key,self.run.load("picks.json")])
        slot=self.run.load(key+"/slot.json")
        return digest([self.run.scope,key,slot["source_id"],slot["recipe"],slot.get("premises"),
                       slot["direction"]["facts"]])

    def revision(self,key,role):
        used=self.state["repairs"].get(self.subject(key),{})
        if role in ("script","opening","alternatives","promise") or role.startswith("opening-"):
            disclosure=used.get("disclosure")
            if disclosure and role in ("script","opening"):
                check("creative" in used and disclosure["uid"]==self.run.uid and text(disclosure["authority"])
                      and digest(self.run.load(key+"/plan.json")["beats"])==disclosure["corrected"],
                      "Disclosure permission is for one exact corrected script")
                return 2
            return int("creative" in used)
        if role in ("rough","viewer","marketing","inspection"):
            return rounds(used)
        return 0

    def reviewed_layout(self,key,role,binding,current):
        """Replay only the original layout for an existing review of the same media."""
        check(role in ("rough","marketing"),"UI review role required")
        previous=self.state["submissions"].get(digest([self.subject(key),role]))
        if previous:
            token=previous["job"]
            job=self.state["jobs"][token]
            if job["uid"]==self.run.uid and job["state"] in ("returned","pending"):
                packet=read(self.run.work/"packets"/(token+".json"))
                material=packet["material"]
                if digest([role,binding,digest(material)])==job["content"]:
                    return material["ui"]
        return current

    def job(self,key,role,binding,material,*,dest=None,native=False,blind=True):
        """Produce a task or restore a verified receipt. Never run a provider."""
        run=self.run
        prompt=digest(material)
        content=digest([role,binding,prompt])
        provider,model=worker_for(self.worker,role)
        identity=[run.uid,run.scope,key,role,self.methods,content,provider,model]
        token=digest(identity)
        jobs=self.state["jobs"]
        if run.replay and token not in jobs:
            for pin in [run.replay,*run.replay.get("continued",[])]:
                base=identity[:4]+[pin["methods"]]+identity[5:]
                old,tries=digest(base),0
                while old in jobs and jobs[old]["state"] in ("not_started","withdrawn"):
                    tries+=1
                    old=digest(base+[tries])
                if old in pin["receipts"]:
                    check(jobs[old]["receipt"]==pin["receipts"][old],"Migrated receipt changed")
                    token=old
                    break
        attempt=0
        while token in jobs and jobs[token]["state"] in ("not_started","withdrawn"):
            attempt+=1
            token=digest(identity+[attempt])
        self.job_ids[key].append(token)
        resource=digest([self.subject(key),role])
        previous=self.state["submissions"].get(resource)
        if token not in jobs:
            if previous:
                check(previous["state"]!="pending",f"{key} {role} pending. Reconcile {previous['job']}")
                check(previous["content"]!=content,f"{key} {role} already judged. Restore the original execution.")
                check(previous["revision"]!=self.revision(key,role),f"{key} {role} changed. Resolve the repair limit first.")
            task=dict(id=token,slot=key,role=role,input_id=binding,resource=resource,content=content,
                      revision=self.revision(key,role),prompt=prompt,policy=self.methods,
                      estimate=max(1,len(json.dumps(material,ensure_ascii=False).encode())//3),
                      provider=provider,model=model)
            self.tasks[token]=(task,material)
            return None
        job=jobs[token]
        if job["state"]=="pending":
            self.waiting.append(token)
            return None
        check(job["uid"]==run.uid and job["state"]=="returned" and job["content"]==content,"Invalid receipt scope")
        check(previous and previous["job"]==token,"Superseded judgment cannot be reinstated")
        original=read(run.work/"receipts"/(token+".json"))
        check(digest(original)==job["receipt"] and original["id"]==token,"Original receipt changed")
        session=original["session"]
        if blind:
            check(original["isolated"] is True and self.used.get(session,token)==token,"Reused independent reader")
        self.used[session]=token
        result=original["output"]
        if native:
            payload=dict(role=role,session=session,job=token,isolated=original.get("isolated",False),started=job["started"],
                         finished=original["finished"],input_id=binding,output=result)
        else:
            payload=result
        if dest:
            publish(run,run.root/dest,payload)
        return payload

    def take(self,token,shared=None):
        check(token in self.tasks, "No current task with this ID. Resume before reserving.")
        task,material=self.tasks[token]
        stable(self.run.work/"packets"/(token+".json"),dict(task=task,material=material))
        job=reserve(self.run,task,self.keys,self.ideas,shared)
        return dict(id=token,role=task["role"],started=job["started"],max_input=job["max_input"],
                    max_output=job["max_output"],material={k:v for k,v in material.items() if k!="follow_up"})

    def take_many(self,tokens):
        unique(tokens,1,"Job IDs")
        with transaction() as shared:
            return [self.take(token,shared) for token in tokens]

    def describe(self):
        slots=defaultdict(list)
        for token,(task,_) in self.tasks.items():
            slots[task["role"]].append((task["slot"],token))
        return dict(state="WAIT" if self.waiting or self.tasks or self.needs else "DONE",
                    requested=self.intent,completed=self.done,needs=dict(self.needs),**({"dropped":out} if (out:=dropped(self.run)) else {}),
                    ready={k:dict(count=len(v),first=v[0]) for k,v in slots.items()},
                    pending=self.waiting,queue=".work/queue.json")
