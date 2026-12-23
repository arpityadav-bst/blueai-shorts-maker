"""Idea selection, repeats, budgets and evidence binding."""
import support
from support import *


class Selection(Base):
    def test_critique_path(self):
        self.req.update(method="local-with-critiques",stage="ideas")
        put(self.d/"request.json",self.req)
        self.assertEqual(self.seed()["state"],"DONE")
        self.assertFalse((self.f/"plan.json").exists())
        self.assertEqual(self.call("resume")["state"],"DONE")

    def test_combined_per_idea(self):
        from creative import bundled
        for invalid in ("missing","short","shared"):
            r=output("concepts")
            if invalid=="missing":
                del r["smart"]
            elif invalid=="short":
                r["clever"]["items"].pop()
            else:
                r["crazy"]["scope"]="shared"
            with self.assertRaises(ValueError):
                bundled(r)
        self.req.update(method="local-with-critiques")
        put(self.d/"request.json",self.req)
        self.start()
        self.answer(brand.MINDS)
        self.assertEqual(ledger.worker_for({"codex_reviews":{"model":"test"}},"concepts")[0],"codex")
        row=output("concepts")
        row["smart"]["verdict"]="HOLD"
        row["smart"]["items"][0].update(verdict="HOLD",reason="False claim")
        with patch.dict(vars(support),output=lambda role:row):
            self.answer(["concepts"])
        self.assertEqual(self.call("minds")["excluded"],{"smart1":"False claim"})
        with self.assertRaisesRegex(ValueError,"Edit the pending.*Cannot retain held"):
            self.answer(["kill"])

    def test_combined_correction(self):
        self.req.update(method="local-with-critiques",stage="ideas")
        put(self.d/"request.json",self.req)
        self.start()
        self.answer(brand.MINDS)
        reply=output("concepts")
        reply["clever"]["verdict"]="HOLD"
        reply["clever"]["items"][1].update(verdict="HOLD",reason="Missing route")
        with patch.dict(vars(support),output=lambda role:reply):
            self.answer(["concepts"])
        row=dict(output("clever")["expanded"][1],turn="Show route")
        put(self.f/"correction.json",dict(index=2,premise="seed0",replacement=row))
        self.call("repair",kind="creative",lens="clever",reason="Missing route")
        self.go()
        self.answer(["clever-recheck"])
        self.assertEqual(self.call("minds")["candidates"]["clever"][1],row)
        self.assertEqual(read(self.f/"records/concepts.json")["output"],reply)

    def correct(self,clever):
        """The first reader holds two clever ideas, one is corrected, the second reader answers `clever`."""
        self.req.update(method="local-with-critiques",stage="ideas")
        put(self.d/"request.json",self.req)
        self.start()
        self.answer(brand.MINDS)
        reply=output("concepts")
        reply["clever"]["verdict"]="HOLD"
        for i in (0,1):
            reply["clever"]["items"][i].update(verdict="HOLD",reason="Missing route")
        with patch.dict(vars(support),output=lambda role:reply):
            self.answer(["concepts"])
        put(self.f/"correction.json",dict(index=2,premise="seed0",replacement=dict(output("clever")["expanded"][1],turn="Show route")))
        self.call("repair",kind="creative",lens="clever",reason="Missing route")
        self.go()
        again=output("clever-recheck")
        again["verdict"]="HOLD"
        for i in clever:
            again["items"][i].update(verdict="HOLD",reason="Second look")
        with patch.dict(vars(support),output=lambda role:again):
            return self.answer(["clever-recheck"])

    def test_only_the_corrected_idea_must_pass(self):
        self.correct([0,2])
        result=self.call("minds")
        self.assertEqual(result["excluded"],{"clever1":"Missing route","clever3":"Second look"})
        self.assertEqual([x is None for x in result["candidates"]["clever"]],[True,False,True])
        self.assertEqual([x["role"] for x in self.queue().values()],["kill"])

    def test_a_corrected_idea_held_again_stops_its_film(self):
        with self.assertRaisesRegex(AssertionError,"Correction unresolved"):
            self.correct([1])
        self.assertFalse(self.queue())

    def test_stuck_films_do_not_stop_the_others(self):
        import advance
        self.start()
        run=core.Run("sim")
        run.work=self.d/".work"
        run.slots={k:dict(run.slots["ig-01"]) for k in ("ig-01","ig-02","ig-03")}
        for stuck in (("ig-02",),("ig-01","ig-02")):
            def progress(w,args):
                for key in run.slots:
                    w.tasks["t-"+key]=(dict(slot=key,role="smart"),None)
                def film(w,key):
                    advance.check(key not in stuck,"Same fault")
                    return True
                self.assertEqual([k for k in run.slots if advance.isolate(w,k,film)],[k for k in run.slots if k not in stuck])
            with patch.object(advance,"progress",progress),patch.object(advance,"metrics",lambda w:{}):
                state=advance.advance(run,support.NS(media=False,action="advance"))
            self.assertEqual(state["needs"]["HOLD ValueError Same fault"],list(stuck))
            self.assertEqual({x["slot"] for x in read(run.work/"queue.json").values()},set(run.slots)-set(stuck))

    def test_a_film_left_behind_early_frees_the_comparison(self):
        import advance
        self.start()
        run=core.Run("sim")
        run.work=self.d/".work"
        run.slots={k:dict(run.slots["ig-01"]) for k in ("ig-01","ig-02","ig-03")}
        with self.assertRaisesRegex(ValueError,"sets the standard"):
            work.drop(run,"ig-01","stuck")
        work.drop(run,"ig-02","No idea holds")
        self.assertEqual(list(selection.units(run)),[["ig-01"],["ig-03"]])
        seen=[]
        with patch.multiple(advance,ideas=lambda w,key:not seen.append(key),finalists=lambda run:{"ig-01":dict(status="STOP")}):
            advance.choose(advance.Work(run))
        self.assertEqual(seen,["ig-01","ig-03"])
        put(self.d/"repeat.json",{})
        with self.assertRaisesRegex(ValueError,"before the shared comparison"):
            work.drop(run,"ig-03","Too late")

    def test_a_cut_that_breaks_a_rule_can_be_redone_once(self):
        self.correct([0,2])
        token=next(iter(self.queue()))
        self.call("take",ticket=token)
        def file(token,out):
            put(self.d/".work/inbox"/(token+".json"),dict(id=token,session="s"+token,provider="local",model="fixture",isolated=True,
                finished=ledger.now(),state="returned",output=out))
        bad=output("kill")
        file(token,bad)
        with self.assertRaisesRegex(ValueError,"Edit the pending ig-01 kill draft"):
            self.call()
        with patch.dict(sys.modules["creative"].__dict__,cut=lambda *a:a[0]):
            self.call()
        self.assertIn("Cannot retain held",str(self.call()["needs"]))
        self.call("repair",kind="mechanical",reason="It kept a held idea")
        self.go()
        again,=self.queue()
        self.assertNotEqual(again,token)
        self.call("take",ticket=again)
        good=output("kill")
        for k in ("clever1","clever3"):
            good["decisions"][k]["keep"]=False
        for row in good["pool"].values():
            if "from" in row:
                row["from"]=["smart1"]
        file(again,good)
        self.go()
        self.assertEqual([x["role"] for x in self.queue().values()],["jury"])
        with self.assertRaisesRegex(ValueError,"It stands"):
            self.call("repair",kind="mechanical",reason="I like another one better")

    def test_the_repeat_reader_gets_every_earlier_idea(self):
        self.req.pop("history_gap",None)
        put(self.d/"request.json",self.req)
        old=[f"earlier idea number {i} about a lamp" for i in range(9)]
        (self.d/"used-ideas.md").write_text("# used\n"+"\n".join(old),encoding="utf-8")
        self.start()
        self.answer(brand.MINDS)
        for role in ("kill","jury"):
            self.answer([role])
        token,=self.queue()
        self.call("take",ticket=token)
        material=read(self.d/".work/packets"/(token+".json"))["material"]
        self.assertEqual(material["complete_history"],old)
        self.assertEqual(len(material["proposals"]["ig-01"]["history"]),5)

    def test_a_close_film_needs_the_wide_look_or_the_user(self):
        batch=dict(selected={"ig-01":dict(by="user",nearby=[],history=[])})
        row=dict(verdict="CLOSE",reason="near",ambiguous=False,expanded=False)
        said=dict(row,user_decision="Keep it")
        for decision,complete in ((row,True),(said,False),(dict(said,verdict="NEW",ambiguous=True),True)):
            with self.assertRaisesRegex(ValueError,"Expand semantic"):
                selection.qualified_option(batch,{"ig-01":decision},complete)
        self.assertEqual(selection.qualified_option(batch,{"ig-01":said},True),{"ig-01":dict(by="user")})

    def test_a_finished_script_goes_on_while_another_waits(self):
        import advance
        self.start()
        run=core.Run("sim")
        run.work=self.d/".work"
        run.pilots=["yt-01","ig-01"]
        run.slots={k:dict(run.slots["ig-01"]) for k in run.pilots}
        built=[]
        w=advance.Work(run)
        w.intent="production"
        with patch.multiple(advance,observations=lambda w:True,choose=lambda w:True,script=lambda w,key:key=="yt-01"), \
             patch.multiple("media_flow",media=lambda w,key,go:built.append(key) or True,accept=lambda *a:self.fail("The group is not complete")):
            advance.progress(w,support.NS(media=False))
        self.assertEqual((built,w.done[-1]),(["yt-01"],"yt-01"))

    def test_building_a_film_does_not_wait_for_another_script(self):
        import production
        seen=[]
        def script(run,key,contest=False):
            seen.append(key)
            if key=="yt-01":
                raise ValueError("Wrong ranked winner")
        run=support.NS(pilots=["yt-01","ig-01"],stage=lambda x:None,folder=lambda k:None,bi=lambda *a:{},load=lambda p:{})
        with patch.object(production,"adaptation",script), patch.object(production.brand,"verify_promise",lambda *a:None):
            production.ready(run,"ig-01")
            self.assertEqual(seen,["ig-01"])
            with self.assertRaisesRegex(ValueError,"Wrong ranked winner"):
                production.ready(run,"yt-01")
        def closed(run,key):
            raise ValueError("Not accepted")
        with patch.object(production,"group",closed), self.assertRaisesRegex(ValueError,"Not accepted"):
            production.ready(run,"ig-02")

    def test_empty_extra_ballot_field_is_ignored(self):
        import ranking
        reply=dict(ranking=[1,2,3],margin="clear",objection=False,reasons={"1":"a","2":"b","3":"c","_note":""},
                   risks={"1":[],"2":["claim"],"3":[],"_note":[]},curiosity={"1":"PASS","2":"PASS","3":"PASS"})
        got=ranking.ballot("ABC",dict(session="x",output=reply))
        self.assertEqual((set(got["reasons"]),got["risks"]["B"]),(set("ABC"),["claim"]))
        reply["reasons"]["_note"]="Script 2 misleads"
        with self.assertRaisesRegex(ValueError,"valid concerns"):
            ranking.ballot("ABC",dict(session="x",output=reply))
        reply["reasons"]=dict({"1":"a","2":"b","_note":""})
        with self.assertRaises(ValueError):
            ranking.ballot("ABC",dict(session="x",output=reply))

    def test_objection_and_suggestion(self):
        import ranking
        reply=output("rank1")
        reply["reasons"]["2"]="I prefer a slower reveal"
        self.assertFalse(ranking.ballot("ABC",dict(session="x",output=reply))["objection"])
        reply["blocker"]=dict(scope="shared",code="safety",evidence="Lacks permission")
        with self.assertRaisesRegex(ValueError,"conflicting"):
            ranking.ballot("ABC",dict(session="x",output=reply))
        reply.update(objection=True)
        with self.assertRaisesRegex(ValueError,"Objection"):
            ranking.ballot("ABC",dict(session="x",output=reply))
        reply["risks"]["2"]=[{"type":"clarity"}]
        with self.assertRaisesRegex(ValueError,"valid concerns"):
            ranking.ballot("ABC",dict(session="x",output=reply),inspect=True)

    def test_product_evidence(self):
        self.start()
        advice=read(self.d/".work/advice.json")
        self.assertIn("0",advice["before_ideas"]["evidence"])
        m=self.call("packet",lens="smart")["material"]
        self.assertEqual(m["context"]["action"],self.b["product_action"])
        self.assertEqual(m["context"]["purpose"],"story")
        slot=read(self.f/"slot.json")
        slot["direction"]["purpose"]="demonstration"
        self.assertEqual(brand.product_context(self.b,slot)["purpose"],"demonstration")
        self.b["facts"]["0"]["verified"]=False
        with self.assertRaisesRegex(ValueError,"verified"):
            brand.product_context(self.b,slot)

    def test_repeat_backup(self):
        original=output
        def repeat(role):
            r=original(role)
            if role=="repeat":
                r["alternatives"]={"backup1":deepcopy(r["results"])}
                r["results"]["ig-01"]["verdict"]="REPEAT"
            return r
        with patch.dict(vars(support),output=repeat):
            self.seed()
        self.assertEqual(self.call("direction")["premise"],"seed1")
        self.assertEqual(read(self.d/"picks.json")["ig-01"]["premise"],"seed0")
        self.assertEqual(self.call("forecast")["base_jobs"],8)

    def test_only_the_user_clears_a_close_match(self):
        sys.path.insert(1,str(ROOT/"adapters"))
        import user_decision
        original=output
        def repeat(verdict):
            def reply(role):
                r=original(role)
                if role=="repeat":
                    r["alternatives"]={}
                    r["results"]["ig-01"].update(verdict=verdict,ambiguous=False,expanded=True)
                return r
            return reply
        words=dict(question="Is this idea fine?",user_decision="yes",reason="shared format only")
        with patch.dict(vars(support),output=repeat("CLOSE")),self.assertRaisesRegex(AssertionError,"Repeat"):
            self.seed()
        user_decision.close(core.Run("sim"),"ig-01",words)
        with self.assertRaises(ValueError):
            user_decision.close(core.Run("sim"),"ig-01",words)
        self.go()
        self.assertEqual(self.call("direction")["premise"],"seed0")
        self.assertEqual(read(self.d/"repeat.json")["results"]["ig-01"]["verdict"],"CLOSE")
        row=read(self.d/"close-match.json")
        for change in (dict(premise="seed1"),dict(input_id="0"*64),dict(user_decision="")):
            put(self.d/"close-match.json",{"ig-01":dict(row["ig-01"],**change)})
            self.assertTrue([m for m in self.call()["needs"] if m.startswith("HOLD")],change)

    def test_a_repeat_cannot_be_cleared(self):
        sys.path.insert(1,str(ROOT/"adapters"))
        import user_decision
        original=output
        def reply(role):
            r=original(role)
            if role=="repeat":
                r["alternatives"]={}
                r["results"]["ig-01"]["verdict"]="REPEAT"
            return r
        with patch.dict(vars(support),output=reply),self.assertRaisesRegex(AssertionError,"Repeat"):
            self.seed()
        words=dict(question="q",user_decision="yes",reason="r")
        with self.assertRaisesRegex(ValueError,"Only a CLOSE"):
            user_decision.close(core.Run("sim"),"ig-01",words)
        put(self.d/"close-match.json",{"ig-01":dict(words,premise="seed0",input_id=read(self.d/"repeat.json")["input_id"])})
        self.assertTrue([m for m in self.call()["needs"] if m.startswith("HOLD")])

    def test_user_pick_never_replaced(self):
        self.start()
        self.answer(brand.MINDS)
        self.answer(["kill"])
        put(self.d/"picks.json",{"ig-01":dict(premise="seed1",by="user",authority="second")})
        self.answer(["jury"])
        r=output("repeat")
        r["results"]["ig-01"]["verdict"]="REPEAT"
        with patch.dict(vars(support),output=lambda role:r),self.assertRaisesRegex(AssertionError,"Repeat"):
            self.answer(["repeat"])
        self.assertFalse((self.f/"plan.json").exists())

    def test_premise_promotion(self):
        self.assertIn("Switched",str(self.fail_premise("premise")))
        self.go()
        self.assertEqual(self.call("direction")["premise"],"seed1")
        self.assertEqual(self.call("forecast")["base_jobs"],8)
        self.assertFalse((self.f/"versions.json").exists())
        self.assertEqual(len(read(self.d/".work/promotion.json")["jobs"]),3)
        self.assertEqual(self.call("status")["budget"]["reviews"]["completed"],6)
        self.go()
        self.assertEqual(self.call("direction")["premise"],"seed1")
        plan=finish_plan(read(self.f/"plan.json"))
        put(self.f/"plan.json",plan)
        versions={}
        for name in "ABC":
            cuts=deepcopy(plan["beats"])
            cuts[0]["story"]="New approach "+name
            versions[name]=dict(direction=self.call("direction"),hook=name,progression="New",payoff="bench",beats=cuts)
        put(self.f/"versions.json",versions)
        self.go()
        self.answer(ledger.RANKED)
        self.assertEqual(self.call("forecast")["base_jobs"],5)
        self.assertEqual(self.call("status")["budget"]["reviews"]["completed"],9)

    def test_shared_problem_no_promotion(self):
        with self.assertRaisesRegex(AssertionError,"Script objection"):
            self.fail_premise("shared")
        self.assertFalse((self.d/".work/promotion.json").exists())
        self.assertFalse(self.queue())

    def test_no_backup_over_cap(self):
        put(self.d/"limits.json",dict(self.cap,jobs=17))
        with self.assertRaisesRegex(AssertionError,"Insufficient remaining jobs"):
            self.fail_premise("premise")
        self.assertTrue((self.f/"versions.json").exists())
        self.assertFalse(ledger.load_ledger().get("fallbacks"))

    def test_archive_tampering(self):
        self.start()
        self.answer(brand.MINDS)
        target=next((self.d/".work/receipts").glob("*.json"))
        put(target,dict(read(target),output={"changed":True}))
        self.assertIn("Original receipt changed",str(self.call()["needs"]))

    def test_no_invented_creative_order(self):
        self.start()
        self.answer(brand.MINDS)
        self.answer(["kill"])
        dest=self.f/"records/kill.json"
        put(dest,dict(read(dest),started="2019-12-01T00:00:00Z"))
        with self.assertRaisesRegex(ValueError,"ordering"):
            self.call("kill")

    def test_budget_floor(self):
        self.start()
        floor=self.call("forecast")["base_jobs"]+self.cap["repair_jobs"]
        put(self.d/"limits.json",dict(self.cap,jobs=floor-1))
        with self.assertRaisesRegex(ValueError,"Insufficient remaining"):
            self.call("take",ticket=next(iter(self.queue())))
        self.assertFalse(ledger.load_ledger()["jobs"])

    def test_atomic_and_pending(self):
        self.start()
        tokens=list(self.queue())
        with self.assertRaises(ValueError):
            self.call("take",ticket=tokens[0]+",bogus")
        self.assertFalse(ledger.load_ledger()["jobs"])
        self.call("take",ticket=tokens[0])
        status=self.call("resume")
        self.assertIn(tokens[0],status["pending"])
        with self.assertRaises(ValueError):
            self.call("take",ticket=tokens[0])
        self.assertEqual(ledger.load_ledger()["pools"]["simulation"]["jobs"],1)
        put(self.d/".work/inbox"/(tokens[0]+".json"),dict(id=tokens[0],provider="local",model="fixture",
            session="offline",finished=ledger.now(),state="not_started",evidence="simulation of explicit refusal to start"))
        self.call("resume")
        self.assertEqual(ledger.load_ledger()["pools"]["simulation"]["jobs"],0)
        self.assertNotIn(tokens[0],self.queue())

    def test_shared_pool(self):
        self.start()
        self.call("take",ticket=next(iter(self.queue())))
        import shutil
        dst=self.d.parent/"second"
        shutil.copytree(self.d,dst,ignore=shutil.ignore_patterns(".work","binding.json","ig-01"))
        put(dst/"request.json",dict(self.req,campaign="different"))
        self.call(run="second")
        token=next(iter(read(dst/".work/queue.json")))
        with self.assertRaisesRegex(ValueError,"Insufficient"):
            self.call("take",ticket=token,run="second")

    def test_unchanged_verdict_not_for_sale(self):
        self.start()
        token=next(iter(self.queue()))
        self.answer(brand.MINDS)
        put(self.d/"limits.json",dict(self.cap,model="second"))
        status=self.call()
        self.assertIn("already judged",str(status["needs"]))
        self.assertNotIn(token,self.queue())

    def test_stage_limits(self):
        put(self.d/"request.json",dict(self.req,stage="scout"))
        self.assertEqual(self.start()["state"],"DONE")
        self.assertFalse(self.f.exists())
        with self.assertRaises(ValueError):
            self.call("bind")
        put(self.d/"request.json",dict(self.req,mode="live"))
        with self.assertRaisesRegex(ValueError,"private"):
            self.call("advance")

    def test_source_integrity(self):
        self.start()
        raw=read(self.d/"saved.json")
        raw["formats"]["instagram"]["test"]["examples"][0]["seconds"]=15
        put(self.d/"saved.json",raw)
        self.assertIn("Observations changed",str(self.call()["needs"]))

    def test_timing_departure(self):
        self.start()
        r=core.Run("sim")
        choices=r.load("choices.json")["slots"]["ig-01"]
        choices["seconds"]=60
        del choices["duration_reason"]
        with self.assertRaisesRegex(ValueError,"duration_reason"):
            scout.direction(r,"ig-01",scout.collect(r))

    def test_semantic_duplicate(self):
        self.start()
        self.answer(brand.MINDS)
        self.answer(["kill"])
        (self.d/"used-ideas.md").write_text("- Quiet Scene 0",encoding="utf-8")
        self.answer(["jury"])
        self.assertEqual(read(self.d/"picks.json")["ig-01"]["premise"],"seed1")

    def test_pair_intersection(self):
        def pool(_,key):
            ids=["A","B","C"] if key=="yt" else ["B","A","D"]
            return {k:dict(rank=i+1,freshness=5 if k=="B" else 2) for i,k in enumerate(ids)}
        with patch.object(selection,"candidates",side_effect=pool):
            self.assertEqual(selection.shortlist(None,["yt","ig"]),["B","A"])
        with patch.object(selection,"candidates",side_effect=[{"A":{}},{"B":{}}]):
            self.assertEqual(selection.shortlist(None,["yt","ig"]),[])
