"""Resume exact local cuts without implicit rendering or release."""
from core import *
from work import publish, move_old
from ledger import now, limits, load_ledger, rounds, transaction, verify_acceptance
from production import package, completed, bundle, ui_profile
from studio import produce, stills_id, RUNTIME, probe, Busy


def authorize(w,key,operation,info):
    check(w.run.allow_media,"Run has no local media permission")
    budget=limits(w.run)
    check(not load_ledger()["pools"].get(budget["pool"],{}).get("overrun"),"Hold after budget overrun")
    path=w.run.folder(key)/".operations"/(operation+"-"+info["build"]+".json")
    check(not path.exists(), f"Uncertain {operation} outcome. Inspect the prior attempt before any repeat.")
    stable(path,dict(started=now(),build=info["build"],operation=operation,uid=w.run.uid))
    return path


def attempt(run,key,operation,op):
    """A refused lock starts nothing, so its marker must not block the next try."""
    try:
        return produce(run,key,operation)
    except Busy:
        op.unlink()
        raise


def export_path(folder):
    return folder/"video.mp4"


def media(w,key,allowed):
    run=w.run
    folder=run.folder(key)
    if not (folder/"scene.json").exists():
        w.need("Prepare the scene contract and local assets",key)
        return False
    info,payload=package(run,key)
    tag=info["build"]
    from layouts import overlay
    target=folder/".ui-overlay.svg"
    svg=overlay(ui_profile(run,run.slots[key]["platform"]))
    if not target.exists() or target.read_text(encoding="utf-8")!=svg:
        target.write_text(svg,encoding="utf-8")
    publish(run,folder/".preflight.json",info)
    sample_path=folder/"sample.json"
    sample=read(sample_path) if sample_path.exists() else {}
    if sample.get("build")!=tag:
        if sample:
            check(w.revision(key,"rough")>sample["revision"],"Changed assembly needs a recorded repair")
        if not allowed:
            w.need("Await explicit local sampling permission",key)
            return False
        op=authorize(w,key,"sample",info)
        generated=attempt(run,key,"sample",op)
        sample=dict(generated,revision=w.revision(key,"rough"))
        publish(run,sample_path,sample)
        publish(run,op,dict(read(op),finished=now(),proof=sample["review_id"]))
    rough_id=sample["review_id"]
    sample_op=read(folder/".operations"/("sample-"+tag+".json"))
    check(sample_op.get("proof")==rough_id and sample_op.get("uid")==run.uid,"Unconfirmed sample. Reconcile the local operation")
    if not (folder/"render.json").exists() or read(folder/"render.json")["build"]!=tag:
        check(stills_id(RUNTIME/"v3-local"/tag,info)==rough_id,"Current sample evidence is missing or changed")
    current_ui=ui_profile(run,run.slots[key]["platform"])
    reviewed_ui=w.reviewed_layout(key,"rough",rough_id,current_ui)
    rough=w.job(key,"rough",rough_id,dict(task="Inspect contacts, legibility, actual consequence, safe area, copy, timing, identity, sound, claims and pronunciation. Cite exact frame evidence.",
                     frames=info["samples"],evidence=rough_id,ui=reviewed_ui),
                     native=True)
    if not rough:
        return False
    proof=dict(rough["output"],session=rough["session"],isolated=rough["isolated"],review_id=rough_id)
    for field in ("action","consequence","contacts","safe_area","identity","truth","copy","timing","sound"):
        check(proof[field]=="PASS",f"Rough hold on {field}")
    if payload[-1]:
        check(proof.get("pronunciation")=="PASS","Pronunciation unresolved")
    dest=folder/"render.json"
    video=export_path(folder)
    prior=read(dest) if dest.exists() else {}
    if prior.get("build")!=tag:
        if digest(reviewed_ui)!=info["ui"]:
            target=dict(ui=info["ui"],sample=rough_id)
            publish(run,folder/".ui-needed.json",target)
            path=folder/"ui-check.json"
            row=read(path) if path.is_file() else {}
            if not (all(row.get(k)==v for k,v in target.items()) and row.get("verdict")=="PASS" and text(row.get("evidence"))):
                w.need("Reinspect the existing samples under the changed UI and supply ui-check.json",key)
                return False
        if not allowed:
            w.need("Await explicit local render permission",key)
            return False
        op=authorize(w,key,"render",info)
        if prior:
            check(file_id(video)==prior["media"],"Reconcile the previous export")
            move_old(run,video)
            move_old(run,dest)
            move_old(run,folder/"inspection.json")
        check(not video.exists(),"Unbound export. Inspect before continuing")
        publish(run,folder/"rough.json",proof)
        result=attempt(run,key,"render",op)
        publish(run,op,dict(read(op),finished=now(),proof=result["media"]))
    current=read(dest)
    render_op=read(folder/".operations"/("render-"+tag+".json"))
    check(render_op.get("proof")==current["media"] and render_op.get("uid")==run.uid,"Unconfirmed export. Reconcile the local operation")
    check(current["media"]==file_id(video) and current["rough"]==digest(proof)==digest(read(folder/"rough.json")),
          "Stale rough review or changed media")
    meta=run.bi("media",key,video=video)
    response=w.job(key,"viewer",meta["input_id"],dict(task="First give an unaided recap, then answer the viewer questions in a second turn. Describe only what you see or hear.",
                   media=current["media"],follow_up=brand.questions("viewer")),dest=key+"/records/viewer.json",native=True)
    if not response:
        return False
    verdict=run.bi("viewer",key,video=video)
    plan=run.load(key+"/plan.json")
    refs={k for x in plan["beats"] for k in x["facts"]}
    check_marketing=w.job(key,"marketing",verdict["input_id"],dict(media=current["media"],task=verdict["category_check"],
                 questions=brand.questions("marketing"),viewer=response["output"],
                 plan={k:v for k,v in plan.items() if k not in ("comparisons","answers","opening","scout","changes_to_story","idea")},
                 concept={k:plan["idea"].get(k) for k in ("engine","pitch","stands_on","swap_breaks","delete_loses")},
                 evidence={k:run.b["facts"][k] for k in refs},ui=w.reviewed_layout(key,"marketing",verdict["input_id"],current_ui),
                 brief={k:run.b.get(k) for k in ("brand","audience","campaign_goal","market","no_go","identity","not_us")},
                 rights=dict({k:run.b["assets"][k] for k in plan["assets_used"]},
                             made_here="Every picture is drawn by this project's own code. The music is our own tune, and the sound effects and instruments are public domain (CC0) recordings, listed in studio-kit/sounds.zip. No third-party music, footage or images beyond the assets listed here"),
                 posting="Private test, nothing is posted. Platform labels, paid promotion included, are the account owner's setting at upload. No decision on them is recorded here"),
                 dest=key+"/records/marketing.json",native=True)
    if not check_marketing:
        return False
    run.bi("marketing",key,video=video)
    review_id=digest([current,check_marketing,info["ui"]])
    if not (folder/"inspection.json").exists() or read(folder/"inspection.json").get("review_id")!=review_id:
        publish(run,folder/".inspection-needed.json",dict(review_id=review_id,build=tag,media=current["media"],ui=info["ui"]))
        w.need("Check actual playback and all answers. Use .inspection-needed.json for inspection.json",key)
        return False
    return completed(run,key)


def accept(w,args):
    run=w.run
    info=bundle(run)
    publish(run,run.work/"examples.json",dict(info,files=[str(run.folder(k)/"video.mp4") for k in run.pilots]))
    path=run.root/"acceptance.json"
    if args.action=="accept":
        check(args.bundle==info["bundle"] and text(args.words) and
              re.fullmatch(r"(?:yes|approved?|accepted?|go ahead|make the rest|i approve(?: these| both| the examples)?)[!. ]*",
                           args.words.strip(),re.I),"Require unambiguous acceptance of the current bundle")
        entry=dict(bundle=info["bundle"],accepted=True,user_words=args.words,at=now(),uid=run.uid)
        with transaction() as state:
            state.setdefault("acceptance",{})[run.uid]=digest(entry)
        publish(run,path,entry)
    if not path.exists() or read(path).get("bundle")!=info["bundle"]:
        w.need("Show .work/examples.json and obtain explicit acceptance")
        return False
    verify_acceptance(run,info["bundle"])
    return True


def reconcile(run,key,operation,evidence):
    """Do not run a renderer. Only reattach an already checked local result."""
    check(operation in ("sample","render") and text(evidence),"Record actual inspection evidence first")
    info,_=package(run,key)
    folder=run.folder(key)
    path=folder/".operations"/(operation+"-"+info["build"]+".json")
    op=read(path)
    check(op["uid"]==run.uid and op["build"]==info["build"] and "finished" not in op,
          "No interrupted matching local operation")
    studio=RUNTIME/"v3-local"/info["build"]
    made=[folder/"video.mp4"] if operation=="render" else [studio/"out"/"inspect"/f"f{x:04d}.jpg" for x in info["samples"]]+[studio/"out"/(key+".wav")]
    if not all(x.exists() for x in made):
        # the lock proves that no renderer is still at work
        from studio import heavy
        with heavy(f"blueai-shorts/{run.root.name}, {key} recovery"):
            path.unlink()
        return dict(reconciled=operation,verification="The interrupted attempt left no usable result. It may run again")
    if operation=="sample":
        proof=stills_id(studio,info)
        check(not (folder/"video.mp4").exists(),"Review existing media before reattaching samples")
        from ledger import owner
        from selection import selection
        subject=owner(run,key,selection(run)[key]["premise"])
        count=rounds(load_ledger()["repairs"].get(subject,{}))
        publish(run,folder/"sample.json",dict(info,review_id=proof,revision=count,
                stills=str(studio/"out/inspect"),audio=str(studio/"out"/(key+".wav"))))
    else:
        video=local(folder,"video.mp4")
        probe(video,info["frames"])
        rough=read(folder/"rough.json")
        check(rough["review_id"]==read(folder/"sample.json")["review_id"],"Wrong sample set")
        proof=file_id(video)
        stable(folder/"render.json",dict(build=info["build"],media=proof,rough=digest(rough)))
    publish(run,path,dict(op,proof=proof,finished=now(),reconciliation=evidence))
    return dict(reconciled=operation,verification="Resume all remaining gates")

