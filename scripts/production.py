"""Selection to local Three.js source, then exact-artifact review. No delivery code."""
from math import ceil
from core import *
from layouts import box, resolve
from selection import bound, selection


def seed(run,key):
    """Populate mechanical handoff fields only. Never guess a story or a judgment."""
    item=selection(run)[key]
    slot=bound(run,key)
    folder=run.folder(key)
    path=folder/"plan.json"
    check(not path.exists(),"Existing plan preserved")
    c=slot["direction"]
    p=brand.template("plan")
    p.update(platform=slot["platform"],brand=run.b["brand"],duration_s=c["seconds"],timing_basis=c["timing_basis"])
    p["discovery"].update(audience_question=c["audience_question"],visible_outcome=item["outcome"])
    p["idea"]["pitch"]=item["pitch"]
    p["idea"]["jury"].update(chosen=item["label"],ranking=run.load(key+"/records/jury.json")["output"]["ranking"],
            selection_id=item["selection_id"],by=item["by"],evidence=item["authority"])
    if "campaign" in slot["source_mode"]:
        p["already_working"]["source"]=slot["campaign_source"]
    else:
        p["already_working"]["none_because"]="The selected source excludes campaign rankings."
    if slot["source_mode"]=="campaign":
        p.update(origin="script",story_source=slot["campaign_source"])
    else:
        how=watched(run,key)
        p.update(origin="scouted",scout=dict(models=slot["evidence"],recipe=slot["recipe"],engine=how[0]["engine"] if how else "",
                 locked=[dict(what=how[0][k],kept="",beats=[]) for k in KEEP] if how else
                        [dict(what=c[k],kept="") for k in ("hook","progression","payoff")],rounds=[],rhythm_s=None))
    stable(path,p)
    return dict(plan=str(path),direction=contract_for(slot,item),required_fact=item["fact"])


KEEP=("goal","engine","must_not_be_dropped")


def watched(run,key):
    """How the chosen format works, from the clips that were really watched before binding."""
    return [x for rows in run.load("binding.json").get("studied",{}).get(key,{}).values() for x in rows]


def keeps_format(run,key,p):
    """The title alone is not the format. The plan names the beats that keep each part of it, and enough of its rounds."""
    how=watched(run,key)
    if not how or p["origin"]!="scouted":
        return
    beats=range(1,len(p["beats"])+1)
    points=lambda row: isinstance(row.get("beats"),list) and row["beats"] and all(type(n) is int and n in beats for n in row["beats"])
    rows={r.get("what"):r for r in p["scout"]["locked"]}
    for k in KEEP:
        row=rows.get(how[0][k],{})
        check(text(row.get("kept")) and len(row["kept"].split())>3 and points(row),
              f"{key}: plan.scout.locked must keep the watched format's {k}. Say how in kept and name its beats: {how[0][k][:160]}")
    need=ceil(.6*min(x["rounds"] for x in how))
    rounds=[r for r in p["scout"].get("rounds",[]) if text(r.get("what")) and points(r)]
    check(len({r["beats"][0] for r in rounds})>=need,f"{key}: the watched format repeats its core step, this script shows {len(rounds)} rounds and needs {need}. List them in plan.scout.rounds")


def contract_for(slot,item):
    c=slot["direction"]
    return dict(slot=digest(slot),premise=item["premise"],selection_id=item["selection_id"],
                seconds=c["seconds"],voice=c["voice"],style=c["style"],
                audience_question=c["audience_question"],outcome=item["outcome"])


def adaptation(run,key,contest=False):
    run.stage("production")
    item = selection(run)[key]
    slot = bound(run,key)
    c = slot["direction"]
    p = run.load(key+"/plan.json")
    jury = p["idea"]["jury"]
    check((jury["chosen"],jury["selection_id"],jury["by"],jury["evidence"]) ==
          (item["label"],item["selection_id"],item["by"],item["authority"]), "The approved pitch changed")
    check(p["duration_s"]==c["seconds"] and p["timing_basis"]==c["timing_basis"], "Explain timing before binding")
    check(p["discovery"]["audience_question"]==c["audience_question"] and
          p["discovery"]["visible_outcome"]==item["outcome"], "Wrong audience question or result")
    keeps_format(run,key,p)
    check(item["fact"] in {f for beat in p["beats"] for f in beat["facts"]}, "Losing the selected brand fact")
    contract = contract_for(slot,item)
    if not contest:
        return contract
    versions = run.load(key+"/versions.json")
    check(set(versions)=={"A","B","C"}, "Keep both challengers and the original")
    for v in versions.values():
        check(v["direction"]==contract, "Direction drift in comparison")
        require(v, "hook progression payoff", "Version")
        check(v["beats"] and v["beats"][0]["start_s"]==0 and v["beats"][-1]["end_s"]==c["seconds"],
              "Candidate duration mismatch")
    if run.ranked(key):
        check(len(p["comparisons"])==1 and p["comparisons"][0].get("method")=="ranked"
              and p["comparisons"][0]["winner"]==p["version"],"Wrong ranked winner")
    else:
        a,b=p["comparisons"]
        check((a["champion"],a["challenger"],b["challenger"])==("A","B","C"),"Incorrect contest order")
    original=versions[p["version"]]["beats"]
    target=p["beats"]
    if p["opening"]["kept_or_new"]=="new":
        target=run.load(key+"/records/opening-source.json")["beats"]
    if original!=target:
        from ledger import load_ledger, owner
        person=owner(run,key,item["premise"])
        used=load_ledger()["repairs"].get(person,{})
        check("creative" in used,"Winning script differs from plan. Record a creative repair first.")
        from ranking import check_revision
        check_revision(original,target,run.load(key+"/revision.json"))
    check(len({digest(x["beats"]) for x in versions.values()})==3, "Duplicate script comparison")
    return contract


def group(run,key):
    run.stage("production")
    run.folder(key)
    if key in run.pilots:
        return run.pilots
    from ledger import verify_acceptance
    verify_acceptance(run,bundle(run)["bundle"])
    batches = run.load("groups.json")["groups"]
    flat = [item for ids in batches for item in ids]
    check(len(flat)==len(set(flat)) and set(flat)==set(run.slots)-set(run.pilots), "Incorrect production groups")
    from work import dropped
    out=dropped(run)
    check(key not in out,f"{key} was dropped")
    return [k for k in next(ids for ids in batches if key in ids) if k not in out]


def ready(run,key):
    group(run,key)  # a later film still needs the accepted first ones
    adaptation(run,key,True)  # only this film's script: one stuck film must not stop the others
    brand.verify_promise(run.bi("script",key),run.load(key+"/promise.json"))


def library(brand):
    """The brand's own things kept from its settings (scripts/batch_library.py). Private: state/ is never in the repository."""
    return KIT/"state/library"/re.sub("[^a-z0-9]+","-",brand.lower()).strip("-")/"src"


@lru_cache(maxsize=None)
def catalog(brand):
    slug = re.sub("[^a-z0-9]+","-",brand.lower()).strip("-")
    check(slug, "Use an identifiable brand library")
    src = [KIT/"studio-kit/src",KIT/"brands"/slug/"src",library(brand)]
    files, pieces, templates = {},{},{}
    for folder in src:
        for path in folder.glob("*.tsx"):
            if path.name=="index.tsx":
                continue
            if folder==src[-1] and path.name in files:
                continue  # a kept thing never stops a film: the brand's own file of that name goes first
            check(path.name not in files, "Duplicate library module")
            files[path.name]=path
            for symbol in re.findall(r"export\s+(?:function|const|class)\s+(\w+)",path.read_text(encoding="utf-8-sig")):
                pieces.setdefault(symbol,[]).append(path.name)
    for path in (KIT/"templates"/slug).glob("*/spec.json"):
        templates[path.parent.name]=(path.parent,read(path))
    return files,pieces,templates


def setting(value,rule):
    if isinstance(rule,list):
        return type(value) is int and rule[0]<=value<=rule[1]
    if type(rule) is int:
        return isinstance(value,str) and len(value)<=rule and len(value.splitlines())<=2
    if rule=="panels":
        return isinstance(value,list) and len(value)==3 and all(text(i) and len(i)<=12 for i in value)
    return isinstance(value,str) and re.fullmatch(rule,value)


def template_copy(name,settings,spec,plan):
    """Never let an old template silently insert a different opening."""
    if name=="nested-ads":
        required=["No one:", "Mobile game ads:", *settings["panels"], settings["last"]]
    elif name=="rewind":
        required=[settings["hook"],settings["button"]]
    elif spec.get("words")=="voice":  # it shows only what the narrator says, and narration() ties those words to this script
        return all(norm(b.get("caption",""))==norm(b.get("spoken","")) for b in plan["beats"])
    else:
        if "fixed_copy" not in spec or "copy_fields" not in spec:
            return False
        required=list(spec["fixed_copy"])
        for field in spec["copy_fields"]:
            value=settings[field]
            required.extend(value if isinstance(value,list) else [value])
    script=norm(" ".join(beat.get("caption","") for beat in plan["beats"]))
    return script==norm(" ".join(line for line in required if line))


def route(run,key):
    run.folder(key)
    j=run.load(key+"/scene.json")
    files,pieces,templates=catalog(run.b["brand"])
    unique(j["pieces"],1,"Named pieces")
    unique(j["mechanics"],1,"Mechanics")
    missing=set(j["pieces"])-pieces.keys()
    check(not missing,f"Unknown pieces {sorted(missing)}. Identify new behavior under mechanics")
    available=set(j["pieces"])|{m for _,spec in templates.values() for m in spec["mechanics"]}
    novel=sorted(set(j["mechanics"])-available)
    mode="experimental" if novel else "standard"
    matches=[]
    for name,(path,spec) in templates.items():
        if (set(j["pieces"])!=set(spec["pieces"]) or set(j["mechanics"])!=set(spec["mechanics"]) or
                spec["frames"]!=j["frames"] or set(j.get("settings",{}))-spec["settings"].keys()):
            continue
        values={**read(path/"defaults.json"),**j.get("settings",{})}
        if (all(setting(values.get(k),v) for k,v in spec["settings"].items()) and
                all((path/f).is_file() for f in ("scene.tsx","cues.json")) and
                template_copy(name,values,spec,run.load(key+"/plan.json"))):
            matches.append((name,values))
    choice,settings=None,{}
    if matches:
        mode="fast"
        choice,settings=next((x for x in matches if x[0]==j.get("template")),sorted(matches)[0])
    override=run.slots[key].get("route_override")
    if override:
        modes=["fast","standard","experimental"]
        check(text(run.slots[key].get("instruction")) and modes.index(override)>=modes.index(mode),
              "Route override cannot bypass missing capabilities")
        mode=override
    return dict(path=mode,template=choice if mode=="fast" else None,settings=settings if mode=="fast" else {},new=novel)


@lru_cache(maxsize=None)
def ui_profile(run,platform):
    return resolve(run,platform)


def geometry(run,key,j,p):
    """Check swept boxes across movement, using the selected platform's own UI mask."""
    profile=ui_profile(run,p["platform"])
    blocked=[box(x) for x in profile["blocked"]]
    check(type(j["frames"]) is int and abs(j["frames"]-30*p["duration_s"])<=.5, "Timing must match at 30 fps")
    totals={k:set() for k in ("text","action","face","product")}
    for kind,first,last,*rect in j["bounds"]:
        check(type(first) is int and type(last) is int and 0<=first<=last<j["frames"],"Invalid bound interval")
        x,y,r,b=box(rect)
        check(all(r<=l or x>=right or b<=t or y>=floor for l,t,right,floor in blocked),
              f"{kind} intersects {p['platform']} UI at frames {first} to {last}")
        if kind=="text":
            left,top,right,bottom=box(profile["text_safe"])
            check(x>=left and y>=top and r<=right and b<=bottom,"Unsafe text")
        totals[kind].update(range(first,last+1))
    subjects=totals["action"]|totals["face"]|totals["product"]
    frames=set()
    for i,beat in enumerate(p["beats"]):
        a,z=round(beat["start_s"]*30),round(beat["end_s"]*30)-1
        check(0<=a<=z<j["frames"],"Beat shorter than a frame")
        frames.update([a,(a+z)//2,z])
        check(all(f in subjects for f in range(a,z+1)), f"Missing subject bounds for beat {i+1}")
        if beat.get("caption"):
            check(all(f in totals["text"] for f in range(a,z+1)),f"Missing text bounds for beat {i+1}")
    for token in ("turn","payoff","echo","first_named"):
        f=min(j["frames"]-1,int(p[token]["at_s"]*30))
        frames.add(f)
        if token=="first_named" and p["format"]!="audio mention":
            check(f in totals["product"], "Missing product bounds at recognition")
    for f in j["contacts"]:
        check(type(f) is int and 0<=f<j["frames"],"Contact outside scene")
        frames.update([max(f-1,0),f,min(f+1,j["frames"]-1)])
    return sorted(frames),digest(profile)


def narration(run,key,p):
    """The voice file and its word times, only while they still say this script at these seconds."""
    lines=[[b["start_s"],b["end_s"],b["spoken"]] for b in p["beats"] if text(b.get("spoken"))]
    if not lines:
        return None,None
    voice=local(run.folder(key),"voice.wav")
    words=run.load(key+"/voice.json")
    check(words["wav"]==file_id(voice) and words["lines"]==lines,"The voice is not this script. Run adapters/voice.py make again")
    return voice,words["caps"]


def package(run,key):
    ready(run,key)
    mode=route(run,key)
    folder=run.folder(key)
    j=run.load(key+"/scene.json")
    p=run.load(key+"/plan.json")
    check(j["direction"]==adaptation(run,key,True), "Scene lost its winning direction")
    check(run.req.get("renderer","three")=="three", "This adapter only assembles local Three.js scenes")
    samples,ui=geometry(run,key,j,p)
    files,_,templates=catalog(run.b["brand"])
    if mode["path"]=="fast":
        template,spec=templates[mode["template"]]
        config=json.dumps(mode["settings"],ensure_ascii=False)
        check(not re.search(r"https?://|download now|buy now|install now|"+re.escape(p["brand"]),config,re.I),
              "Promotional template copy")
        src=(template/"scene.tsx").read_text(encoding="utf-8-sig").replace("__CONFIG__",config)
        src+="\nexport default "+spec["symbol"]+"\n"
        cues=read(template/"cues.json")
    else:
        src=local(folder,"scene.tsx").read_text(encoding="utf-8-sig")
        cues=run.load(key+"/cues.json")
    check("export default" in src and not re.search(r"<(?:Small|ProductEnding)\b|https?://",src),"Need local scene with natural ending")
    for cue in cues["cues"]:
        check(0<=cue[1]<p["duration_s"],"Audio cue outside script")
    kept=library(run.b["brand"])  # a thing kept later must not make a finished film stale: only what this scene names counts
    resources = {n:file_id(path) for n,path in files.items() if path.parent!=kept or re.search(rf"\b{re.escape(path.stem)}\b",src)}
    studio=KIT/"studio-kit"
    for name in ("src/index.tsx","render.mjs","stills.mjs","sound.py","sounds.zip","public/baloo-latin-800.woff2"):
        resources[name]=file_id(studio/name)
    assets={k:run.b["assets"][k] for k in p["assets_used"]}
    voice,caps=narration(run,key,p)
    identity=digest([key,j,src,cues,resources,assets,[file_id(voice),caps] if voice else None,
                     {k:v for k,v in p.items() if k not in ("title","description","voice_check")}])
    return dict(build=identity,ui=ui,route=mode,samples=samples,frames=j["frames"],id=key), (files,src,cues,assets,voice)


def bundle(run):
    items={}
    for key in run.pilots:
        items[key]=completed(run,key)
    return dict(examples=items,bundle=digest(items))


def completed(run,key):
    info,_=package(run,key)
    folder=run.folder(key)
    video=local(folder,"video.mp4")
    render=run.load(key+"/render.json")
    check(render==dict(build=info["build"],media=file_id(video),rough=digest(run.load(key+"/rough.json"))),
          "Changed build, export or rough evidence")
    verdict=run.bi("marketing",key,video=video)
    inspection=run.load(key+"/inspection.json")
    check(inspection.get("ui")==info["ui"] and inspection.get("review_id")==digest(
          [render,run.load(key+"/records/marketing.json"),info["ui"]]),"Inspect this cut with the current UI")
    check(inspection["build"]==info["build"] and inspection["media"]==render["media"],"Inspection is for another cut")
    for field in ("script_match","identity","rights","disclosures","safe_area","continuity","motion","audio","sync",
                  "pronunciation","legibility","ending","claims","viewer_context","marketing_context"):
        check(inspection[field]=="PASS", f"Pending {field}")
    require(inspection,"playback_evidence warnings_resolved","Exact media inspection")
    if run.load(key+"/plan.json")["origin"]=="existing video":
        require(inspection,"original_review same_maker comparison","Original and remake")
    return digest([key,info,inspection,verdict,run.load(key+"/plan.json"),
                   run.load(key+"/records/marketing.json"),run.load(key+"/records/viewer.json")])
