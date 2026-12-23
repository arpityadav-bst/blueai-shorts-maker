"""Pairs, approvals and the delivery comparison."""
import support
from support import *


class SimulatedDelivery(unittest.TestCase):
    def setUp(self):
        self.item=dict(platform="instagram",premise="P",claim="c1",request="r1",file_hash="f1",copy_hash="s1",disclosure="declared")
        self.target=dict(campaign="trial",account="test-account")
        self.manifest=dict(self.target,owner="owner",mode="live",items=[self.item])
        self.ok=dict(fingerprint=digest(self.manifest),approved=True)
        self.claim=dict(id="c1",campaign="trial",platform="instagram",premise="P",owner="owner",state="claimed")
        self.asset=dict(self.item,**self.target,asset="stock-1")

    def inspect(self,**kwargs):
        import delivery_guard
        values=dict(manifest=self.manifest,confirmation=self.ok,destination=self.target,
                    registry=[self.claim],attempts={},remote=[])
        values.update(kwargs)
        return delivery_guard.inspect(**values)

    def test_wrong_destination(self):
        with self.assertRaisesRegex(ValueError,"Wrong account"):
            self.inspect(destination=dict(self.target,account="other"))

    def test_concurrent_claim(self):
        with self.assertRaisesRegex(ValueError,"duplicate claim"):
            self.inspect(registry=[self.claim,dict(self.claim,id="c2",owner="another")])
        with self.assertRaisesRegex(ValueError,"owner"):
            self.inspect(registry=[dict(self.claim,owner="another")])

    def test_private_mode_and_changed_copy(self):
        with self.assertRaisesRegex(ValueError,"Private"):
            self.inspect(manifest=dict(self.manifest,mode="private"))
        self.item["copy_hash"]="edited"
        with self.assertRaisesRegex(ValueError,"manifest"):
            self.inspect()

    def test_ambiguous_upload_no_retry(self):
        lost=self.inspect(attempts={"r1":{"status":"timeout"}})
        self.assertEqual(lost["status"],"HOLD")
        self.assertFalse(lost["retry"])
        recovered=self.inspect(attempts={"r1":{}},remote=[self.asset])
        self.assertEqual(recovered["verified"],{"r1":"stock-1"})
        self.assertFalse(recovered["authorized"])
        self.assertFalse(recovered["retry"])
        with self.assertRaisesRegex(ValueError,"Ambiguous"):
            self.inspect(attempts={"r1":{}},remote=[self.asset,self.asset])
        with self.assertRaisesRegex(ValueError,"destination"):
            self.inspect(attempts={"r1":{}},remote=[dict(self.asset,account="wrong")])


class Boundaries(Base):
    def test_direct_group_requires_recorded_approval(self):
        self.req["platforms"]["instagram"].append("saved")
        put(self.d/"request.json",self.req)
        put(self.d/"groups.json",{"groups":[["ig-02"]]})
        run=core.Run("sim")
        ledger.workspace(run)
        put(self.d/"acceptance.json",dict(uid=run.uid,accepted=True,bundle="current",user_words="approved"))
        with patch.object(production,"bundle",return_value={"bundle":"current"}):
            with self.assertRaisesRegex(ValueError,"acceptance"):
                production.group(run,"ig-02")

    def test_a_dropped_video_frees_the_rest(self):
        self.req["platforms"]["instagram"]+=["saved","saved"]
        put(self.d/"request.json",self.req)
        run=core.Run("sim")
        ledger.workspace(run)
        put(self.d/"repeat.json",{})
        with self.assertRaisesRegex(ValueError,"in production"):
            work.drop(run,"ig-02","too weak")
        put(self.d/"groups.json",{"groups":[["ig-02","ig-03"]]})
        with self.assertRaisesRegex(ValueError,"sets the standard"):
            work.drop(run,"ig-01","too weak")
        with self.assertRaisesRegex(ValueError,"Say why"):
            work.drop(run,"ig-02","")
        self.assertNotIn("ig-02",work.drop(run,"ig-02","two staging rounds, still unclear")["left"])
        with self.assertRaisesRegex(ValueError,"Already"):
            work.drop(run,"ig-02","again")
        with patch.object(production,"bundle",return_value={"bundle":"x"}),patch.object(ledger,"verify_acceptance"):
            self.assertEqual(production.group(run,"ig-03"),["ig-03"])
            with self.assertRaisesRegex(ValueError,"was dropped"):
                production.group(run,"ig-02")
        self.assertEqual(list(work.Work(run).describe()["dropped"]),["ig-02"])

    def test_negative_repost_contraction(self):
        m=market()
        m["answers"]["97"]="Yes, but I wouldn't repost this before changing the logo."
        with self.assertRaises(ValueError):
            story.marketing(m,self.b)

    def test_safe_claim_and_pace(self):
        p=finish_plan(brand.template("plan"))
        p.update(duration_s=10,brand=self.b["brand"],platform="instagram",timing_basis="quiet",origin="script")
        p["already_working"]={"none_because":"No prior evidence in this fixture"}
        p["discovery"].update(audience_question="What happens?",visible_outcome="Bench")
        p["turn"]["at_s"]=7
        p["beats"][0]["changes_s"]=[]
        p["beats"][0]["hold"]="Keep the room quiet"
        notes=[]
        story.story(self.b,p,self.d,brief(self.b),notes,False)
        self.assertTrue(any("pacing" in x for x in notes))
        p["level"]=3
        with self.assertRaisesRegex(ValueError,"rival"):
            story.story(self.b,p,self.d,brief(self.b),[],False)

    def test_first_reviews_release_every_check(self):
        self.repeated_pair()
        status=self.answer(["smart-critique"]*2)
        self.assertEqual(status["budget"]["reviews"]["completed"],2)
        self.assertEqual(status["budget"]["reviews"]["input"],600)
        self.assertIsNone(status["budget"]["reviews"]["cached"])
        self.answer(["clever-critique","crazy-critique"]*2)
        self.assertEqual(self.go()["budget"]["reviews"]["completed"],6)
        self.assertEqual([j["role"] for j in self.queue().values()],["kill"]*2)

    def test_one_shared_hold_pauses_only_its_pair(self):
        self.repeated_pair()
        tasks=self.queue()
        packets=self.call("take",ticket=",".join(tasks))
        for packet in packets:
            self.assertNotIn("player_action",packet["material"]["exercise"]["expanded"][0])
            self.assertIn("Open umbrella",packet["material"]["exercise"]["expanded"][0]["story"])
        def respond(slot,blocked):
            token=next(t for t,j in tasks.items() if j["slot"]==slot)
            result=output("smart-critique")
            if blocked:
                result.update(verdict="HOLD",scope="shared",reason="unverified outcome")
            put(self.d/".work/inbox"/(token+".json"),dict(id=token,session=token,isolated=True,provider="local",
                model="fixture",state="returned",finished=ledger.now(),output=result))
            return self.call()
        self.assertEqual(len(respond("yt-01",False)["pending"]),1)
        self.assertFalse(self.queue())
        self.assertIn("unverified outcome",str(respond("ig-01",True)["needs"]))
        self.assertFalse(self.queue())
        self.assertEqual(self.call("resume")["budget"]["reviews"]["completed"],2)
        self.assertFalse(self.queue())

    def test_duplicate_third_script_stops_before_second_contest(self):
        self.req["script_review"]="sequential"
        put(self.d/"request.json",self.req)
        self.seed()
        p=finish_plan(read(self.f/"plan.json"))
        put(self.f/"plan.json",p)
        a=dict(direction=self.call("direction"),hook="drop",progression="cloud",payoff="bench",beats=p["beats"])
        b=deepcopy(a)
        b["beats"][0]["story"]="rain starts"
        put(self.f/"versions.json",dict(A=a,B=b))
        self.go()
        self.answer(["B1","B2","B3"])
        put(self.f/"versions.json",dict(A=a,B=b,C=dict(b,hook="renamed")))
        self.assertIn("Distinct scripts",str(self.call()["needs"]))
        self.assertFalse(self.queue())

    def test_status_only_after_policy_change(self):
        self.start()
        uid=read(self.d/".work/identity.json")["id"]
        with ledger.transaction() as s:
            s["migrations"]={uid:dict(target="older policy")}
        with self.assertRaisesRegex(ValueError,"Checkpoint migration"):
            self.call("resume")
        snapshot=core.Run("sim",snapshot=True)
        status=shorts.run_command(NS(action="status"),snapshot)
        self.assertTrue(status["archived"])
        self.assertEqual(status["ready"],{})
        with self.assertRaisesRegex(ValueError,"Read-only checkpoint"):
            shorts.run_command(NS(action="resume"),snapshot)

    def test_paired_backup_one_review(self):
        self.req["method"]="local-with-critiques"
        self.prepare_pair()
        self.answer(list(brand.MINDS)*2)
        self.answer(["concepts"]*2)
        self.answer(["kill"]*2)
        self.answer(["jury"]*2)
        r=output("repeat")
        r["results"]["yt-01"]=deepcopy(r["results"]["ig-01"])
        r["alternatives"]={"backup1":deepcopy(r["results"])}
        r["results"]["yt-01"]["verdict"]="REPEAT"
        with patch.dict(vars(support),output=lambda role:r):
            self.assertEqual(self.answer(["repeat"])["state"],"DONE")
        self.assertEqual([row["premise"] for row in self.call("selected").values()],["seed1","seed1"])
        self.assertEqual(self.call("status")["budget"]["reviews"]["completed"],5)
        self.assertEqual(self.go()["state"],"DONE")

    def test_paired_slate(self):
        self.prepare_pair()
        for stage in ("lenses","kill","jury","repeat"):
            tasks=self.queue()
            self.assertEqual(len(tasks),{"lenses":6,"kill":2,"jury":2,"repeat":1}[stage])
            self.call("take",ticket=",".join(tasks))
            for token,job in tasks.items():
                result=output(job["role"])
                if job["slot"]=="yt-01" and stage=="kill":
                    pool=result["pool"]
                    pool["A"],pool["B"]=pool["B"],pool["A"]
                if job["slot"]=="yt-01" and stage=="jury":
                    result["ranking"]=list("BACDE")
                if stage=="repeat":
                    result["results"]["yt-01"]=result["results"]["ig-01"]
                put(self.d/".work/inbox"/(token+".json"),dict(id=token,session=token,provider="local",model="fixture",isolated=True,
                    finished=ledger.now(),state="returned",output=result))
            status=self.go()
        self.assertEqual(status["state"],"DONE")
        selected=self.call("selected")
        self.assertEqual([selected[k]["label"] for k in ["yt-01","ig-01"]],["B","A"])
        self.assertEqual([read(self.d/k/"slot.json")["direction"]["seconds"] for k in ["yt-01","ig-01"]],[31,12])

    def test_stale_authorization_model(self):
        self.start()
        token=next(iter(self.queue()))
        self.call("take",ticket=token)
        reply=dict(id=token,session="other",provider="local",model="other",state="returned",isolated=True,finished=ledger.now(),output={"bad":True})
        put(self.d/".work/inbox"/(token+".json"),reply)
        with self.assertRaisesRegex(ValueError,"Wrong worker"):
            self.call("submit",ticket=token)
        self.assertEqual(ledger.load_ledger()["jobs"][token]["state"],"pending")

    def test_unavailable_offline_evidence(self):
        self.req["platforms"]["instagram"]=["fresh"]
        put(self.d/"request.json",self.req)
        result=self.call()
        self.assertIn("Supply fresh.json",result["needs"])
        self.assertFalse(result["ready"])
        self.assertEqual(self.call("resume"),result)
