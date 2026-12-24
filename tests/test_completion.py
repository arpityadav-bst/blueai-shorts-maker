"""Review routing, forecasts, extensions and openings."""
import support
from support import *


class Completion(Base):
    def test_native_review_routing(self):
        for host in ("claude-code","codex","another-host"):
            review=dict(provider=host,model="native")
            b=dict(self.cap,host_reviews=review)
            for role in ledger.REVIEW_ROLES:
                self.assertEqual(ledger.worker_for(b,role),(host,"native"))
            for role in ("smart","clever","crazy","kill","opening-smart","render"):
                self.assertEqual(ledger.worker_for(b,role),("local",self.cap["model"]))
            with self.assertRaisesRegex(ValueError,"one review route"):
                ledger.worker_for(dict(b,codex_reviews=review),"viewer")

    def test_host_budget_and_isolation(self):
        self.req.update(method="local-with-critiques",stage="ideas")
        put(self.d/"request.json",self.req)
        self.start()
        uid=read(self.d/".work/identity.json")["id"]
        review=dict(provider="claude-code",model="fixture-native",authority="offline fixture",uid=uid,approved=True)
        for bad in (dict(uid="other"),dict(approved=False)):
            put(self.d/"limits.json",dict(self.cap,host_reviews=dict(review,**bad)))
            with self.assertRaisesRegex(ValueError,"execution"):
                self.call("forecast")
        put(self.d/"limits.json",dict(self.cap,host_reviews=dict(review,jobs=2)))
        with self.assertRaisesRegex(ValueError,"ceiling"):
            self.call("take",ticket=next(iter(self.queue())))
        put(self.d/"limits.json",dict(self.cap,host_reviews=review))
        self.assertEqual(self.call("forecast")["review_provider"],"claude-code")
        original=next(iter(self.queue()))
        self.answer(brand.MINDS)
        token,task=next(iter(self.queue().items()))
        self.assertEqual((task["role"],task["provider"]),("concepts","claude-code"))
        self.call("take",ticket=token)
        path=self.d/".work/inbox"/(token+".json")
        reply=dict(id=token,session="new",provider="claude-code",model="fixture-native",isolated=True,
                   finished=ledger.now(),state="returned",output=output("concepts"))
        for bad in (dict(provider="codex"),dict(model="other"),dict(isolated=False),dict(session=original)):
            put(path,dict(reply,**bad))
            with self.assertRaises(ValueError):
                self.call("submit",ticket=token)
        put(path,reply)
        self.go()
        self.assertEqual({j["provider"] for j in self.queue().values()},{"local"})
        put(self.d/"limits.json",dict(self.cap,host_reviews=dict(review,provider="codex")))
        result=self.call("resume")
        self.assertIn("already judged",str(result["needs"]))
        self.assertFalse(result["ready"])

    def test_codex_review_only_budget(self):
        self.req.update(method="local-with-critiques",ui_layouts={"instagram":["missing"]})
        put(self.d/"request.json",self.req)
        self.start()
        uid=read(self.d/".work/identity.json")["id"]
        r=dict(approved=True,uid=uid,model="isolated-fixture",authority="offline fixture only",jobs=10)
        put(self.d/"limits.json",dict(self.cap,codex_reviews=r))
        self.assertEqual(self.call("forecast")["codex_review_jobs"],11)
        with self.assertRaisesRegex(ValueError,"ceiling"):
            self.call("take",ticket=next(iter(self.queue())))
        self.assertFalse(ledger.load_ledger()["jobs"])
        put(self.d/"limits.json",dict(self.cap,codex_reviews=dict(r,jobs=11)))
        self.answer(brand.MINDS)
        self.assertEqual({t["provider"] for t in self.queue().values()},{"codex"})
        with self.assertRaisesRegex(ValueError,"portrait layout"):
            self.call("take",ticket=next(iter(self.queue())))
        self.assertFalse(any(j["provider"]=="codex" for j in ledger.load_ledger()["jobs"].values()))
        self.assertEqual({t["provider"] for t in ledger.load_ledger()["jobs"].values()},{"local"})
        for role in ("kill","opening-clever","smart","unsupported"):
            self.assertEqual(ledger.worker_for(read(self.d/"limits.json"),role)[0],"local")
        put(self.d/"limits.json",dict(self.cap,codex_reviews=dict(r,uid="other")))
        with self.assertRaisesRegex(ValueError,"execution"):
            self.call("forecast")

    def test_new_user_forecast_before_limits(self):
        (self.d/"limits.json").unlink()
        self.req.update(method="local-with-critiques")
        self.req["platforms"]["youtube"]=["saved"]
        put(self.d/"request.json",self.req)
        result=self.call("forecast")
        self.assertEqual((result["base_jobs"],result["independent_reviews"],result["extra_viewer_turns"]),(29,21,2))
        self.assertFalse(result["dispatch"])
        self.assertFalse((self.d/".work").exists())
        self.assertFalse([g for g in result["production_gaps"] if "portrait" in g])
        self.assertFalse((core.HOME/"platform-ui").exists())

    def test_brief_only_concept(self):
        b=dict(brand="Sample Inn",category="travel",location="Example district")
        result=brand.concept(b)
        self.assertEqual(result["review_jobs"],0)
        self.assertFalse(result["clearance"])
        self.assertEqual(result["status"],"DRAFT_ONLY")
        with self.assertRaises(ValueError):
            brief(b)
        with self.assertRaises(ValueError):
            brand.concept(dict(brand="Sample Inn",category="travel"))

    def test_first_group_automatic_allowance(self):
        self.req.update(method="local-with-critiques")
        put(self.d/"request.json",self.req)
        self.start()
        uid=read(self.d/".work/identity.json")["id"]
        config={k:v for k,v in self.cap.items() if k not in ("jobs","repair_jobs")}
        config["codex_reviews"]=dict(approved=True,uid=uid,model="fixture",authority="offline fixture")
        put(self.d/"limits.json",config)
        run=core.Run("sim")
        ledger.workspace(run)
        cap=ledger.limits(run)
        self.assertEqual((cap["jobs"],cap["codex_reviews"]["jobs"],cap["repair_jobs"]),(15,11,0))
        self.call("take",ticket=next(iter(self.queue())))
        self.assertEqual(self.call("forecast")["base_jobs"],14)
        self.assertEqual(ledger.limits(run),cap)

    def test_extend_without_rebuying(self):
        self.req.update(stage="ideas")
        put(self.d/"request.json",self.req)
        self.assertEqual(self.seed()["state"],"DONE")
        jobs=ledger.load_ledger()["jobs"]
        self.assertEqual(len(jobs),6)
        self.call("extend",to="production",words="Proceed privately to scripts",allow_local_media=False)
        self.assertEqual(self.call("forecast")["base_jobs"],8)
        self.assertFalse(core.Run("sim").allow_media)
        self.assertEqual(self.call("resume")["requested"],"production")
        self.assertTrue((self.f/"plan.json").exists())
        self.assertEqual(ledger.load_ledger()["jobs"],jobs)
        self.assertEqual(self.req,read(self.d/"request.json"))
        self.assertEqual(self.queue(),{})
        with self.assertRaises(ValueError):
            self.call("extend",to="production",words="again",allow_local_media=True)

    def test_no_early_extension(self):
        self.req.update(stage="ideas")
        put(self.d/"request.json",self.req)
        self.start()
        with self.assertRaisesRegex(ValueError,"Complete"):
            self.call("extend",to="production",words="proceed",allow_local_media=True)

    def test_late_media_permission(self):
        before=self.start()
        for phrase in ("don't render","maybe later","can we render?"):
            with self.assertRaisesRegex(ValueError,"decision"):
                self.call("extend",to="production",words=phrase,allow_local_media=True)
        self.assertFalse(core.Run("sim").allow_media)
        for phrase in ("wait, not yet","abhi nahi","no"): self.assertFalse(core.willing(phrase),phrase)
        for phrase in ("Sure","haan bana do","yes, don't change anything","no problem, go","Go, no need to wait","👍"): self.assertTrue(core.willing(phrase),phrase)
        self.call("extend",to="production",words="Go ahead with local rendering",allow_local_media=True)
        self.assertTrue(self.call("status")["local_media_authorized"])
        after=self.call("resume")
        self.assertFalse(after["media_flag_persisted"])
        self.assertEqual(before["ready"],after["ready"])
        self.assertFalse(ledger.load_ledger()["jobs"])

    def test_scout_extension_preserves_evidence(self):
        self.req.update(stage="scout")
        put(self.d/"request.json",self.req)
        self.assertEqual(self.start()["state"],"DONE")
        observed=file_id(self.d/"observations.json")
        self.call("extend",to="ideas",words="Create ideas",allow_local_media=False)
        self.assertEqual(set(self.call("resume")["ready"]),set(brand.MINDS))
        self.assertEqual(observed,file_id(self.d/"observations.json"))
        self.assertFalse(core.Run("sim").allow_media)
        with self.assertRaisesRegex(ValueError,"Stop at ideas"):
            self.call("seed")

    def test_weak_opening_cannot_pass_on_note(self):
        p,versions=self.through_votes()
        with patch.dict(vars(support),output=lambda role:dict(score=6,strong_claim_or_question=True,swipe_points=["too slow"])):
            self.answer(["opening"])
        winner=read(self.f/".vote.json")["winner"]
        p["beats"]=versions[winner]["beats"]
        p["opening"].update(current_stay=6,alternatives_evidence="done",swipe_points=[dict(what="too slow",answer="needed to see rain")])
        put(self.f/"plan.json",p)
        put(self.f/"director.json",dict(winner=winner,B="hold the drop",C="keep the sound"))
        self.go()
        with patch.dict(vars(support),output=lambda role:dict(leave=True,reason="The reveal needs the pause")):
            self.answer(["opening-"+k for k in brand.MINDS])
        self.assertEqual([x["role"] for x in self.queue().values()],["script"])
        record=self.f/"records/opening-clever.json"
        put(record,dict(read(record),isolated=False))
        with self.assertRaisesRegex(ValueError,"isolated"):
            self.call("plan")

    def test_opening_choice(self):
        from opening import decide
        source=dict(beats=[dict(start_s=0,end_s=4,story="original"),dict(start_s=4,end_s=10,story="ending")])
        seen=[]
        def ask(role,packet,after,blind):
            seen.append(role)
            if role=="opening":
                return dict(score=8,strong_claim_or_question=False,swipe_points=[])
            if role=="opening-smart":
                rows=[deepcopy(packet["opening"]) for _ in range(2)]
                for i,x in enumerate(rows):
                    x[0]["story"]="option "+str(i)
                return dict(options=rows)
            if role in ("opening-clever","opening-crazy"):
                return dict(leave=True,reason="preserve the quiet")
            if role.endswith("critique"):
                return dict(verdict="PASS",reason="respects ending")
            if role=="opening-text":
                self.assertNotIn("ending",packet)
                return dict(scores=[6 if x[0]["story"]=="original" else 8 for x in packet["options"]],swipe_points=[])
            if role=="opening-memory":
                return dict(pick=1,reason="surprise")
            if role=="opening-stills-1":
                self.assertEqual(packet["options"][0][0]["story"],"original")
                return dict(scores=[5,8],swipe_points=[])
            self.assertEqual(packet["options"][1][0]["story"],"original")
            return dict(scores=[8,second],swipe_points=[])
        for second,want in ((8,"kept"),(5,"new")):
            seen.clear()
            decision=decide(source,"local-with-critiques",ask,lambda x:x)
            self.assertEqual(decision["kept_or_new"],want)
            self.assertEqual(len(seen),11)

    def test_failed_slot_drops_unstarted_jobs(self):
        from advance import isolate
        w=work.Work(core.Run("sim"))
        w.tasks={"other":(dict(slot="yt-01"),{})}
        def reject(w,key):
            w.tasks["unused"]=(dict(slot=key),{})
            raise ValueError("ballot abstained")
        self.assertFalse(isolate(w,"ig-01",reject))
        self.assertEqual(list(w.tasks),["other"])

    def test_browser_pin(self):
        for name in ("render.mjs","stills.mjs"):
            source=(KIT/"studio-kit"/name).read_text(encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"browser"):
                studio.local_launcher(source,self.d)
            with patch.object(Path,"is_file",return_value=True):
                self.assertIn("browserExecutable:",studio.local_launcher(source,self.d))

    def test_reviews_carry_over_a_rule_change(self):
        sys.path.insert(1,str(ROOT/"adapters"))
        from carry_over import carry
        self.seed()
        before=self.call("status")
        jobs=set(ledger.load_ledger()["jobs"])
        original=file_id
        def newer(path):
            return "changed-rule" if path.name=="records.md" else original(path)
        with patch.object(core,"file_id",side_effect=newer):
            stuck=str(self.call()["needs"])
            self.assertIn("already judged",stuck)
            self.assertEqual(carry("sim","a test rule changed")["carried"],len(jobs))
            after=self.go()
            self.assertEqual(after["needs"],before["needs"])
            self.assertEqual(set(ledger.load_ledger()["jobs"]),jobs)
            self.assertEqual(carry("sim","again")["carried"],len(jobs))
        with self.assertRaises(ValueError):
            carry("sim","")

    def test_partial_beat_is_restored_in_alternatives(self):
        from opening import decide
        source=dict(beats=[dict(start_s=0,end_s=6,story="start"),dict(start_s=6,end_s=11,story="long",opening_excerpt="cut part"),
                           dict(start_s=11,end_s=13,story="ending")])
        seen=[]
        def ask(role,packet,after,blind):
            if role=="opening":
                return dict(score=5,strong_claim_or_question=True,swipe_points=[])
            if role.endswith("critique"):
                self.assertTrue(all(o[1]["story"]=="cut part" for o in packet["exercise"]["options"]))
                return dict(verdict="PASS",reason="looked at it")
            if role=="opening-text":
                seen.extend(packet["options"])
                return dict(scores=[5]*len(packet["options"]),swipe_points=[])
            rows=[deepcopy(packet["opening"]) for _ in range(2)]
            for i,x in enumerate(rows):
                x[0]["story"]=role[8:]+str(i)
                x[1].update(story="rewritten",caption="extra")
            return dict(options=rows)
        self.assertEqual(decide(source,"local-with-critiques",ask,None)["kept_or_new"],"kept")
        self.assertEqual(len(seen),7)
        self.assertEqual({x[1]["story"] for x in seen},{"cut part"})

    def test_held_opening_exercise_drops_out(self):
        from opening import decide
        source=dict(beats=[dict(start_s=0,end_s=4,story="original"),dict(start_s=4,end_s=10,story="ending")])
        def play(held,seen):
            def ask(role,packet,after,blind):
                if role=="opening":
                    return dict(score=7,strong_claim_or_question=False,swipe_points=[])
                if role.endswith("critique"):
                    return dict(verdict="HOLD" if role[8:-9] in held else "PASS",reason="looked at it")
                if role=="opening-text":
                    seen.extend(x[0]["story"] for x in packet["options"])
                    return dict(scores=[5]*len(packet["options"]),swipe_points=[])
                rows=[deepcopy(packet["opening"]) for _ in range(2)]
                for i,x in enumerate(rows):
                    x[0]["story"]=role[8:]+str(i)
                return dict(options=rows)
            return ask
        seen=[]
        self.assertEqual(decide(source,"local-with-critiques",play({"clever","crazy"},seen),None)["kept_or_new"],"kept")
        self.assertCountEqual(seen,["original","smart0","smart1"])
        seen=[]
        self.assertEqual(decide(source,"local-with-critiques",play(set(brand.MINDS),seen),None)["current_stay"],7)
        self.assertEqual(seen,[])
