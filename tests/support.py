"""Shared fixtures for the offline suite. No external provider, player, video or real state."""
import sys
sys.dont_write_bytecode=True
from datetime import datetime, timedelta, timezone
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace as NS
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest
import safe  # no test may take away or change what is not its own

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import order, links, wishes
import core, shorts, ledger, production, scout, selection, studio, media_flow, work
from core import brand, read, file_id, digest, write_json, KIT
from policy import brief, questions, BASE
brand.source_id()
sys.path.insert(1,str(BASE/"scripts"))
import story
import layouts,concerns
# Local evidence from earlier runs. Not in the repository, so tests that need it skip without it.
OLD=ROOT/"work/fixtures/neu-01-split-1220/previous"
SAVED=ROOT/"work/saved-neuphoria-1220/scout.json"


def offline(event,args):
    if getattr(sys,"local_tools",False):  # only test_export, for ffmpeg on six local frames
        return
    if event.startswith(("socket.connect","socket.getaddrinfo","subprocess.Popen","os.system")):
        raise AssertionError("External action blocked: "+event)
    if event=="open" and isinstance(args[0],str) and args[0].lower().endswith((".mp4",".mov",".webm")):
        raise AssertionError("Media access blocked")
sys.addaudithook(offline)


def put(path,value):
    write_json(path,value,replace=True)


def fixture(category="travel"):
    b=brand.template("brief")
    b.update(brand="Rain Court",category=category,market="IN",edition="fixture",campaign_goal="awareness",
             product_kind="resort",product_action="Watch rain from a covered veranda",audience="travellers",
             language="en",problem_before="Rain starts",change_after="A dry seat",takeaway="A quiet retreat",
             recognition_asset="blue bench",natural_home="courtyard",use_situation="afternoon",
             next_action="remember the resort",name_spoken_as="Rain Court",kind_words=["resort"],
             heard_as=["Rain Court"],max_level=4,specialist_review="unneeded")
    for i in range(15):
        b["facts"][str(i)]=dict(statement="The blue courtyard bench" if not i else f"Fixture detail {i}",
              scope=[b["brand"],"IN","fixture"],source="offline fixture",checked_on="2020-01-01",
              verified=True,permitted=True,permission="fixture only",expires=None,valid_while="in fixture",
              distinctive=i<3)
    return b


def move(i=0):
    return dict(before=f"Team {i} stands whole",action=f"Split team {i}",result=f"Team {i} is in two groups",limit="No bonus shown")


def game_brief(b):
    b.update(category="game",product_kind="game")
    for i in range(8):
        b["facts"][str(i)]["move"]=move(i)
    return b


def finish_plan(p):
    p.update(level=1,level_reason="Visible setting",pattern="Discovery",message="A dry seat in the rain",
             title="The last dry seat",representation="illustration",hook_end_s=2,comment_bait="Where is that bench?")
    p["idea"].update(video_type="fact",engine="The rain reveals shelter",open_door="Where is the rain landing?",
        stands_on="The blue courtyard bench",retell="Rain Court has a dry blue bench",swap_rival="Bay Lodge",
        swap_breaks="Lose the carved motif",delete_loses="The shadow of the bench",feeling=dict(what="relief",at_s=8),
        minds={k:k+" idea 0" for k in brand.MINDS})
    p.update(anchor=dict(asset="bench",first_seen_s=1,addressed_in_hook=False),
        first_named=dict(at_s=3,how="etched name on the moving reflection"),turn=dict(at_s=5,what="rain hits the glass",carried_by="action"),
        payoff=dict(brand_role="present",at_s=8,what="the bench stays dry"),echo=dict(at_s=9,what="dry bench"),
        name_off_test=dict(good_story=True,why="the sound changes"),swap_test=dict(replaceable=True,fact="0",detail_lost="carving",why="a distinctive bench"),
        what_it_is=dict(how="visible use",text="resort entrance",at_s=3),
        opening=dict(kept_or_new="kept",current_stay=8,swipe_points=[]))
    p["discovery"].update(likely_inference="Sheltered spot",next_curiosity="What else is outside?")
    p["answers"]={str(k):f"Director note {k} at 3 seconds" for k in range(26,51)}
    if p["scout"]:
        p["scout"]["engine"]="Find the dry spot through the rain"
        for lock in p["scout"]["locked"]:
            lock.update(kept="Preserve the observed rhythm",beats=[1,2])
    p["beats"]=[dict(start_s=a,end_s=z,story=s,shot_note="fixed camera",brand="bench",brand_focus=False,
              story_moves=True,spoken="",caption="",facts=["0"],inference="visible seat",changes_s=[a],hold="")
              for a,z,s in [(0,2,"first drop"),(2,5,"cloud gathers"),(5,8,"rain falls"),(8,10,"dry seat")]]
    return p


def viewer():
    ans={q:"answer "+q for q in questions("viewer")}
    ans.update({"54":"No, just rain","60":"No, the camera kept moving","68":"No, it made sense","72":"Rain Court",
                "73":"Sit under shelter","73b":"A resort","74":"No, not right now","child":"Yes, nowhere to get lost","like":"Yes, it is calm"})
    return dict(recap="Rain fell next to a dry seat",answers=ans)


def market():
    ans={q:"answer "+q for q in questions("marketing")}
    ans.update({"96":"Yes, supported","97":"Yes, I would share","98":"No conflicts"})
    keys="recall natural interpretation payoff claims repost ui identity rights disclosure".split()
    return dict(answers=ans,findings={k:dict(verdict="PASS",evidence=k+" at 3s") for k in keys},
                conflicts=[],category="PASS",interest_reason="Quiet place")


def output(role):
    if role in brand.MINDS:
        titles=[f"{role} idea {i}" for i in range(12)]
        return dict(perspectives=["chef","driver","walker","singer"],banned=["hotel ad","logo","tour"],
            titles=titles,expanded=[dict(title=t,story="rain over "+scene,entry="one second",turn="glass",
                feeling="calm",retell="Dry bench",fact="0") for t,scene in zip(titles,("a coat","a puddle","an awning"))])
    if role=="concepts":
        return {k:output(k+"-critique") for k in brand.MINDS}
    if role=="kill":
        fields="subject decision emotion hook reversal payoff".split()
        pool={letter:dict(pitch=f"quiet scene {i}",premise=f"seed{i}",fact="0",freshness=4,
            outcome="dry bench",swap="carving",deletion="bench",retell="rain",originality="shadow",
            **{"from":["smart1","clever1","crazy1"]},**{k:k+str(i) for k in fields}) for i,letter in enumerate("ABCD")}
        pool["E"]=dict(pitch="plain title")
        return dict(pool=pool,control="E",decisions={f"{k}{i}":dict(keep=True,reason="usable")
                for k in brand.MINDS for i in range(1,4)})
    if role=="jury":
        return dict(ranking=list("ABCDE"),eligible=list("ABC"),last_tied=False,reasons={c:"choice "+c for c in "ABCDE"})
    if role=="repeat":
        return dict(diversity_reason="separate execution",results={"ig-01":dict(verdict="NEW",reason="different story",ambiguous=False)})
    if role=="opening":
        return dict(score=8,strong_claim_or_question=True,swipe_points=[])
    if role=="script":
        return dict(hook="PASS",progression="PASS",retell="PASS",curiosity="PASS",child="PASS",like="PASS",child_retell="It rained and he found a dry seat",
                    perceived_promise="dry seat",interest_reason="the change")
    if role=="rough":
        return dict(evidence="synthetic",**{k:"PASS" for k in "action consequence contacts safe_area identity truth copy timing sound".split()})
    if role=="viewer":
        return viewer()
    if role=="marketing":
        return market()
    if role in ledger.RANKED:
        return dict(ranking={"rank1":[2,1,3],"rank2":[1,3,2],"rank3":[1,2,3]}[role],
                    reasons={"1":"clear turn","2":"strong stakes","3":"gentle ending"},
                    margin="close",objection=False,risks={"1":[],"2":[],"3":[]},
                    curiosity={"1":"PASS","2":"PASS","3":"PASS"})
    if role.endswith(("-critique","-recheck")):
        return dict(verdict="PASS",reason="original interpretation",scope="items",
                    items=[dict(verdict="PASS",reason="distinct") for _ in range(3)])
    assert role in ("B1","B2","B3","C1","C2","C3"),role
    return dict(pick=1,reason="more tension",objection=False,margin="clear",risks={"1":[],"2":[]},curiosity={"1":"PASS","2":"PASS"})


class Base(unittest.TestCase):
    watch=True
    rounds=0
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        for module,key,val in [(core,"HOME",root),(shorts,"HOME",root),(ledger,"STATE",root/"state"),(order,"REQUIRED",False),(wishes,"lacking",lambda:[])]:
            p=patch.object(module,key,val)
            p.start()
            self.addCleanup(p.stop)
        self.d=root/"runs"/"sim"
        self.f=self.d/"ig-01"
        self.b=fixture()
        self.req=dict(brand=self.b["brand"],campaign="simulation",mode="private",stage="production",method="independent",
                    platforms=dict(instagram=["saved"]),history_gap="No historical record",delegate_picks="offline fixture")
        put(self.d/"request.json",self.req)
        put(self.d/"brief.json",self.b)
        self.cap=dict(pool="simulation",provider="local",model="fixture",authority="offline records",
            deadline=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),jobs=25,
            repair_jobs=2,max_input=10000,max_output=3000,seconds_per_job=1)
        put(self.d/"limits.json",self.cap)
        if SAVED.exists():
            row=read(SAVED)["formats"]["instagram"]["IREVEAL"]
        else:
            row=dict(observed="2020-02-01",opening="a close view",pacing="a widening view",voice="quiet",payoff="a reveal",
                structure_basis="synthetic",look="3d plain",transfer=dict(area="adjacent",driver="scale",risk="one example"),
                examples=[dict(url="https://www.instagram.com/reel/sim/",creator="fixture",opening="drop",middle="glass",
                ending="bench",audio="quiet",metric="100 views",seconds=10,viewed=True)])
        put(self.d/"saved.json",dict(brand=self.b["brand"],formats=dict(instagram={"test":row})))

    def watched(self):
        for rows in read(self.d/"saved.json")["formats"].values():
            for e in [e for r in rows.values() for e in r["examples"]]:
                ident=e["url"].rstrip("/").split("/")[-1].split("=")[-1]
                put(self.d.parents[1]/"state/watched"/(ident+".json"),dict(seconds=e["seconds"],rounds=self.rounds,speech="captions",scenes=[dict(start="0:00",picture="rain",spoken="so")],
                    **dict({k:k+" of "+ident for k in scout.STUDY.split()},look="simple 3D shapes over real footage of people, with a flat 2D title card: "+ident)))

    def call(self,action="advance",**kw):
        if self.watch and (self.d/"saved.json").exists():
            self.watched()
        a=NS(**dict(dict(action=action,run="sim",media=False,slot="ig-01",ticket=None,lens=None),**kw))
        return shorts.run_command(a,core.Run(a.run))

    def start(self,purpose=None):
        result=self.call("scout")
        proposed=dict(rank=1,status="recommend",subject="rain",reason="calm",transfer="widening view",payoff="shelter",risk="pace")
        put(self.d/"recommendations.json",dict(evidence_id=result["evidence_id"],platforms=dict(instagram=dict(saved=dict(test=proposed)))))
        c=dict(hook="A water drop",progression="Widen the frame",voice="quiet",payoff="Dry reveal",
            audience_question="Where is the rain?",reason="A slow surprise",style="quiet",timing_basis="room to see",
            seconds=10,by="user",authority="offline selection",saved="test",facts=["0"],
            contributions=dict(saved="scale"),duration_reason="shorter move",changed_beat="one pan",preserved_rhythm="pull back")
        if purpose is not None:
            c["purpose"]=purpose
        put(self.d/"choices.json",dict(evidence_id=result["evidence_id"],recommendation_id=self.call("recommend")["recommendation_id"],slots={"ig-01":c}))
        return self.go()

    def go(self):
        status=self.call()
        self.assertFalse([m for m in status["needs"] if m.startswith("HOLD")],status)
        return status

    def queue(self):
        return read(self.d/".work/queue.json")

    def answer(self,roles):
        tasks=self.queue()
        self.assertCountEqual([x["role"] for x in tasks.values()],roles)
        self.call("take",ticket=",".join(tasks))
        for token,row in tasks.items():
            result=output(row["role"])
            if row["role"]=="viewer":
                put(self.d/".work/inbox"/(token+".recap.json"),dict(session=token,recap=result["recap"]))
                self.call("recap",ticket=token)
            put(self.d/".work/inbox"/(token+".json"),dict(id=token,session=token,provider="local",model="fixture",isolated=True,
                finished=ledger.now(),state="returned",output=result,usage=dict(input=300,output=150)))
        return self.go()

    def seed(self):
        self.start()
        self.answer(brand.MINDS)
        if self.req["method"]=="local-with-critiques":
            self.answer([x+"-critique" for x in brand.MINDS] if self.req.get("critique_mode")=="separate" else ["concepts"])
        for role in ("kill","jury","repeat"):
            result=self.answer([role])
        return result

    def through_votes(self):
        self.req["script_review"]="sequential"
        put(self.d/"request.json",self.req)
        self.seed()
        p=finish_plan(read(self.f/"plan.json"))
        put(self.f/"plan.json",p)
        contract=self.call("direction")
        versions={}
        for letter in "ABC":
            cuts=deepcopy(p["beats"])
            cuts[0]["story"]+=" "+letter
            versions[letter]=dict(direction=contract,hook="drop",progression="pull back",payoff="bench",beats=cuts)
        put(self.f/"versions.json",{k:versions[k] for k in "AB"})
        self.go()
        self.answer(["B1","B2","B3"])
        put(self.f/"versions.json",versions)
        self.go()
        self.answer(["C1","C2","C3"])
        return p,versions

    def through_script(self):
        p,versions=self.through_votes()
        self.answer(["opening"])
        winner=read(self.f/".vote.json")["winner"]
        p["beats"]=versions[winner]["beats"]
        put(self.f/"plan.json",p)
        put(self.f/"director.json",dict(winner=winner,B="hold the drop",C="keep the sound"))
        self.go()
        self.answer(["script"])
        ref=read(self.f/".perception.json")["input_id"]
        put(self.f/"promise.json",dict(input_id=ref,verdict="PASS",evidence="bench detail"))
        return self.go()

    def ranked_setup(self):
        self.req.update(method="local-with-critiques")
        put(self.d/"request.json",self.req)
        self.seed()
        p=finish_plan(read(self.f/"plan.json"))
        put(self.f/"plan.json",p)
        contract=self.call("direction")
        versions={}
        for name,storyline in zip("ABC",("The bench darkens","A shadow moves","A drip lands")):
            cuts=deepcopy(p["beats"])
            cuts[0]["story"]=storyline
            versions[name]=dict(direction=contract,hook=storyline,progression="pull back",payoff="bench",beats=cuts)
        put(self.f/"versions.json",{k:versions[k] for k in "AB"})
        self.assertFalse(self.go()["ready"])
        put(self.f/"versions.json",versions)
        self.go()
        return p,versions

    def held_exercise(self):
        self.req.update(critique_mode="separate",method="local-with-critiques",stage="ideas")
        put(self.d/"request.json",self.req)
        self.start()
        self.answer(brand.MINDS)
        original=output
        def critique(role):
            row=original(role)
            if role=="clever-critique":
                row.update(verdict="HOLD",reason="missing route")
                row["items"][1].update(verdict="HOLD",reason="missing route")
            return row
        with patch(__name__+".output",side_effect=critique):
            self.answer([k+"-critique" for k in brand.MINDS])

    def game_prompts(self,mode,method):
        game_brief(self.b)
        self.b["facts"]["0"]["statement"]="A player checks the score" if mode=="story" else "A player can split one team into two"
        self.req.update(method="local-with-critiques",script_review=method)
        put(self.d/"brief.json",self.b)
        put(self.d/"request.json",self.req)
        self.start(mode)
        criterion=self.call("packet",lens="smart")["material"]["question"]
        stages=("Flag raised","Check score","Lower flag") if mode=="story" else ("One team","Split team","Two teams")
        original=output
        def exercise(role):
            d=original(role)
            for x in d["expanded"]:
                x.update(visible_before=stages[0],player_action=stages[1],visible_result=stages[2],
                         story=". ".join(stages)+". "+x["title"],player_question="What could I try?")
            return d
        with patch.dict(globals(),output=exercise):
            self.answer(brand.MINDS)
        self.answer(["concepts"])
        for role in ("kill","jury","repeat"):
            self.answer([role])
        plan=finish_plan(read(self.f/"plan.json"))
        beats=plan["beats"]
        plan["idea"]["stands_on"]=self.b["facts"]["0"]["statement"]
        for row,stage in zip(beats,stages):
            row["story"]=stage
        beats[0]["story"]+=". A sign reads Rain Court. A calm player waits"
        beats[1]["play"]=dict(fact="0",visible_before=stages[0],action=stages[1],visible_result=stages[2],
                              question=plan["discovery"]["next_curiosity"],fiction="Handmade paper props",instead="A calm player waits")
        put(self.f/"plan.json",plan)
        versions={}
        for label in ("ABC" if method=="ranked" else "AB"):
            cuts=deepcopy(beats)
            cuts[0]["story"]+=" "+label
            versions[label]=dict(direction=self.call("direction"),hook="flag",progression="look",payoff="change",beats=cuts)
        put(self.f/"versions.json",versions)
        self.go()
        self.assertEqual(len(self.queue()),3)
        self.call("take",ticket=",".join(self.queue()))
        roles=set()
        for file in (self.d/".work/packets").glob("*.json"):
            packet=read(file)
            role=packet["task"]["role"]
            if role in ("concepts","rank1","rank2","rank3","B1","B2","B3"):
                roles.add(role)
                self.assertIn(criterion,packet["material"]["task"])
                if role!="concepts":
                    self.assertEqual(set(packet["material"]),{"task","scripts"})
                    self.assertNotIn(self.b["facts"]["0"]["statement"],str(packet["material"]))
        self.assertEqual(len(roles),4)
        return criterion

    def fail_premise(self,scope):
        original=output
        def verdict(role):
            r=original(role)
            if role=="repeat":
                r["alternatives"]={"backup1":deepcopy(r["results"])}
            if role in ledger.RANKED:
                r.update(objection=True,blocker=dict(scope=scope,code="claim",evidence="All imply an included excursion"))
            return r
        with patch.dict(globals(),output=verdict):
            self.ranked_setup()
            return self.answer(ledger.RANKED)

    def call_route(self):
        return production.route(core.Run("sim"),"ig-01")["path"]

    def layout(self,rail=860,layout="lab"):
        raw=dict(platform="instagram",layout=layout,device="simulated",revision="test",
            captured=layouts.today().isoformat(),screen=[1080,1920],video=[0,0,1080,1920],
            sha256="a"*64,confirmed=True,text=[150,250,800,1300],
            controls=dict(top=[0,0,1080,150],rail=[rail,570,1080,1500],bottom=[0,1500,1080,1920]))
        layouts.register(raw,layouts.derive(raw))
        return dict(frames=300,contacts=[103],bounds=[["product",0,299,.2,.2,.6,.65]])

    def prepare_pair(self):
        self.req.update(platforms={k:[{"pair":"pair","source":"saved"}] for k in ("instagram","youtube")},stage="ideas")
        put(self.d/"request.json",self.req)
        if not SAVED.exists():
            self.skipTest("Needs the saved pair")
        raw=read(SAVED)["formats"]
        put(self.d/"saved.json",dict(brand=self.b["brand"],formats={pl:{"test":next(iter(rows.values()))} for pl,rows in raw.items()}))
        evidence=self.call("scout")["evidence_id"]
        adv=dict(test=dict(rank=1,reason="character",status="recommend",subject="seat",transfer="window",payoff="glass",risk="pace"))
        put(self.d/"recommendations.json",dict(evidence_id=evidence,platforms={pl:{"saved":adv} for pl in raw}))
        c=dict(saved="test",contributions=dict(saved="mood"),hook="window view",progression="reveal bench",voice="quiet",payoff="rain stops",
               reason="transfer",style="still",audience_question="Why?",timing_basis="slow",by="user",authority="test brief",
               duration_reason="slow",changed_beat="longer reveal",preserved_rhythm="one shot",facts=["0"])
        put(self.d/"choices.json",dict(evidence_id=evidence,recommendation_id=self.call("recommend")["recommendation_id"],
            pairs={"pair":{f"seed{i}":f"Version {i}" for i in range(4)}},slots={"yt-01":dict(c,seconds=31),"ig-01":dict(c,seconds=12)}))
        self.go()

    def repeated_pair(self):
        self.req["critique_mode"]="separate"
        self.req["method"]="local-with-critiques"
        self.prepare_pair()
        original=output
        def draft(role):
            row=original(role)
            for x,object_name in zip(row["expanded"],("book","coat","map")):
                x.update(visible_before="Rain",player_action="open umbrella",visible_result="dry bench",
                         story=f"Rain. Open umbrella above a {object_name}. Dry bench.",player_question="What will stay dry?")
            return row
        with patch.dict(globals(),output=draft):
            self.answer(list(brand.MINDS)*2)
        self.assertCountEqual([j["role"] for j in self.queue().values()],["smart-critique"]*2)


def breakout_row():
    """What a real breakout hunt writes down, invented for the tests."""
    kinds = ("choice", "choice", "fight", "fight", "animal", "animal")
    return dict(access="public", status="observed", queries=[f"breakout {i}" for i in range(6)], finding="f", limits="l", none_because="n", misses=20,
                seen=[dict(url=f"https://www.youtube.com/shorts/b{i}", kind=k, views=900000, followers=900, why="people pick a side", comments_read=i < 3) for i, k in enumerate(kinds)])
