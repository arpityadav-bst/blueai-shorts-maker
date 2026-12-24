"""Studio routing, layouts, final media records and brand reviews."""
import support
from support import *


class Production(Base):
    def test_opening_questions_are_about_the_opening(self):
        from core import brand
        asked=brand.questions("viewer")
        for k in ("51","52","53","54","55"):
            self.assertIn("first three seconds",asked[k])
        for k in ("56","60","68","child","like"):
            self.assertNotIn("first three seconds",asked[k])

    def test_studio_routing(self):
        self.b["brand"]=self.req["brand"]="Neuphoria"
        put(self.d/"request.json",self.req)
        put(self.d/"brief.json",self.b)
        spec=read(KIT/"templates/neuphoria/nested-ads/spec.json")
        spec["settings"]={}
        put(self.f/"scene.json",spec)
        put(self.f/"plan.json",dict(beats=[dict(caption="How did it grow?")]))
        self.assertEqual(self.call_route(),"standard")
        put(self.f/"plan.json",dict(beats=[dict(caption="No one: Mobile game ads: ONE TAP ONE MORE LAST ONE?")]))
        self.assertEqual(self.call_route(),"fast")
        put(self.f/"scene.json",dict(spec,frames=750))
        self.assertEqual(self.call_route(),"standard")
        put(self.f/"scene.json",dict(spec,mechanics=["brand-new-mechanic"]))
        self.assertEqual(self.call_route(),"experimental")

    def test_platform_ui(self):
        j=self.layout()
        p=finish_plan(brand.template("plan"))
        p.update(duration_s=10,platform="instagram")
        run=core.Run("sim")
        frames,_=production.geometry(run,"ig-01",j,p)
        self.assertIn(102,frames)
        j["bounds"][0][-2]=.9
        with self.assertRaisesRegex(ValueError,"intersects"):
            production.geometry(run,"ig-01",j,p)

    def test_preflight_only(self):
        self.through_script()
        scene=self.layout()
        scene.update(direction=self.call("direction"),pieces=["Rig"],mechanics=["Rig"])
        put(self.f/"scene.json",scene)
        put(self.f/"cues.json",dict(cues=[]))
        (self.f/"scene.tsx").write_text("export default function Placeholder(){return null}",encoding="utf8")
        with patch.object(media_flow,"produce",side_effect=AssertionError("media forbidden")):
            status=self.go()
            self.assertIn("sampling permission",str(status["needs"]))
            self.assertIn("no local media permission",str(self.call(media=True)["needs"]))
        self.assertFalse((self.f/".operations").exists())

    def test_budget_repair_limit(self):
        self.through_script()
        self.call("repair",kind="creative",reason="synthetic issue")
        with self.assertRaisesRegex(ValueError,"already used"):
            self.call("repair",kind="creative",reason="same issue")
        with self.assertRaisesRegex(ValueError,"No mechanical"):
            self.call("repair",kind="mechanical",reason="no scene")

    def test_staging_rounds_run_without_the_user_and_end(self):
        """Two staging fixes on their own, only for what the picture shows, then the film is dropped."""
        self.through_script()
        with self.assertRaisesRegex(ValueError,"returned rough review"):
            self.call("repair",kind="staging",reason="no review yet")
        run=core.Run("sim")
        ledger.workspace(run)
        run.stage("production")
        subject=ledger.owner(run,"ig-01",selection.selection(run)["ig-01"]["premise"])
        def reviewed(token,**holds):
            row=dict(output=dict(dict.fromkeys("action consequence contacts safe_area identity truth copy timing sound".split(),"PASS"),**holds))
            put(run.work/"receipts"/(token+".json"),row)
            with ledger.transaction() as state:
                state["jobs"][token]=dict(uid=run.uid,slot="ig-01",role="rough",state="returned",receipt=core.digest(row))
                state["submissions"][core.digest([subject,"rough"])]=dict(state="returned",job=token,revision=0,content=token)
        reviewed("r1",contacts="HOLD",truth="HOLD")
        with self.assertRaisesRegex(ValueError,"Story, truth and copy"):
            self.call("repair",kind="staging",reason="a false detail")
        reviewed("r2")
        with self.assertRaisesRegex(ValueError,"only what the picture shows"):
            self.call("repair",kind="staging",reason="nothing held")
        for n,token in enumerate(("r3","r4"),1):
            reviewed(token,contacts="HOLD",action="HOLD")
            self.call("repair",kind="staging",reason="hand misses the log")
            fresh=core.Run("sim")
            ledger.workspace(fresh)
            w=work.Work(fresh)
            w.meta=selection.selection(fresh)
            self.assertEqual([w.revision("ig-01",r) for r in ("script","rough")],[0,n])
            with self.assertRaisesRegex(ValueError,"already has its staging round" if n==1 else "Drop this film"):
                self.call("repair",kind="staging",reason="same review")
        reviewed("r5",contacts="HOLD")
        with self.assertRaisesRegex(ValueError,"Drop this film"):
            self.call("repair",kind="staging",reason="a third round")

    def test_reader_that_never_starts_can_be_filed(self):
        """One cut off reader once left a whole run stuck, its note could not be filed."""
        sys.path.insert(1,str(ROOT/"adapters"))
        import claude_reviews
        folder=self.f.parent
        (folder/".work/inbox").mkdir(parents=True,exist_ok=True)
        def cut(*a,**k): raise ValueError("cut off")
        with patch.object(claude_reviews,"ask",cut):
            line=claude_reviews.review("sim",folder,dict(id="t"*20,role="script",slot="ig-01",material={}),"opus")
        self.assertIn("not_started",line)
        core.require(read(folder/".work/inbox"/("t"*20+".json")),"session finished model provider evidence","Response")

    def test_crash_frees_only_silent_readers(self):
        sys.path.insert(1,str(ROOT/"adapters"))
        import claude_reviews as driver
        folder=self.f.parent
        for token in ("dead","busy","spoke"):
            put(folder/".work/readers"/(token+".json"),dict(pid=dict(dead=1,busy=2,spoke=3)[token],folder=token,model="opus"))
        (folder/".work/inbox").mkdir(parents=True,exist_ok=True)
        with patch.object(driver,"alive",lambda pid:pid==2), patch.object(driver,"said",lambda name:"PASS" if name=="spoke" else ""):
            self.assertEqual(driver.release(folder,["dead","busy","spoke","unknown"]),["spoke"])
        self.assertEqual([x.stem for x in (folder/".work/inbox").glob("*.json")],["dead"])
        core.require(read(folder/".work/inbox/dead.json"),"session finished model provider evidence","Response")

    def test_not_knowing_the_platform_is_still_knowing_the_kind(self):
        import story
        brief=dict(brand="Rain Court",campaign_goal="awareness",kind_words=["game","mobile game"])
        def judge(answer):
            doc=viewer(); doc["answers"]["73b"]=answer
            story.viewer(doc,brief,[],dict(beats=[dict(start_s=0,caption="Who builds here?")]))
        judge("A short joke about a video game. I cannot tell whether it is for phone, computer or something else.")
        for doubt in ("I cannot tell what this is. Maybe for a phone.","A game, maybe. I cannot tell if it is for phone or computer.",
                      "It says game. I cannot tell whether it is a game or a phone toy.","A cartoon. I cannot tell whether it is for phone or computer.",
                      "A game or a film, I do not know."):
            with self.assertRaisesRegex(ValueError,"category"):
                judge(doubt)

    def test_ad_joke_answers_only_the_ad_question(self):
        import story
        brief=dict(brand="Rain Court",campaign_goal="traffic")
        film=lambda words:dict(beats=[dict(start_s=0,caption=words)])
        def judge(words,**given):
            doc=viewer(); doc["answers"].update({k[1:]:v for k,v in given.items()}); notes=[]
            story.viewer(doc,brief,notes,film(words))
            return notes
        yes="Yes, a parody of game ads"
        self.assertTrue(any("jokes about ads" in n for n in judge("No one:\nMobile game ads:",q54=yes)))
        for words in ("Who builds here?","#ad","Paid ad","#ads"):
            with self.assertRaisesRegex(ValueError,"at 54"):
                judge(words,q54=yes)
        for q in ("60","68"):
            with self.assertRaisesRegex(ValueError,"at "+q):
                judge("Mobile game ads:",q54=yes,**{"q"+q:"Yes, it did"})

    def test_extra_correction_before_any_scene_needs_only_the_creative_one(self):
        sys.path.insert(1,str(ROOT/"adapters"))
        import user_decision
        self.through_script()
        words=dict(question="May I make one more correction?",user_decision="yes",reason="a child got lost twice")
        extra=lambda: user_decision.repair(core.Run("sim"),"ig-01",words)
        with self.assertRaisesRegex(ValueError,"normal repairs first"):
            extra()
        self.call("repair",kind="creative",reason="seen in review")
        put(self.f/"scene.json",{})
        with self.assertRaisesRegex(ValueError,"normal repairs first"):
            extra()
        (self.f/"scene.json").unlink()
        self.assertEqual(extra()["remaining"],["mechanical"])
        with self.assertRaisesRegex(ValueError,"spent"):
            extra()

    def test_extra_correction_needs_the_user_and_one_script(self):
        sys.path.insert(1,str(ROOT/"adapters"))
        import user_decision
        self.through_script()
        words=dict(question="May I make one more correction?",user_decision="yes",reason="one false detail")
        with self.assertRaisesRegex(ValueError,"normal repairs first"):
            user_decision.repair(core.Run("sim"),"ig-01",words)
        put(self.f/"scene.json",{})
        for kind in ("creative","mechanical"):
            self.call("repair",kind=kind,reason="seen in review")
        user_decision.repair(core.Run("sim"),"ig-01",words)
        with self.assertRaisesRegex(ValueError,"spent"):
            user_decision.repair(core.Run("sim"),"ig-01",words)
        run=core.Run("sim")
        ledger.workspace(run)
        w=work.Work(run)
        w.meta=selection.selection(run)
        self.assertEqual([w.revision("ig-01",r) for r in ("script","rough")],[2,3])
        p=read(self.f/"plan.json")
        p["beats"][0]["story"]+=" and one more change"
        put(self.f/"plan.json",p)
        run=core.Run("sim")
        ledger.workspace(run)
        w=work.Work(run)
        w.meta=selection.selection(run)
        with self.assertRaisesRegex(ValueError,"one exact corrected script"):
            w.revision("ig-01","script")

    def test_forged_acceptance(self):
        self.start()
        put(self.d/"acceptance.json",dict(accepted=True,bundle="guessed",user_words="yes"))
        self.assertTrue(self.call()["ready"])
        with patch.object(media_flow,"bundle",return_value=dict(bundle="guessed")):
            run=core.Run("sim")
            ledger.workspace(run)
            with self.assertRaisesRegex(ValueError,"acceptance"):
                media_flow.accept(work.Work(run),NS(action="resume"))
            with self.assertRaisesRegex(ValueError,"unambiguous"):
                media_flow.accept(work.Work(run),NS(action="accept",bundle="guessed",words="yes, but hold it"))

    def test_known_failures(self):
        for slot in ("yt","ig"):
            folder=OLD/("first-export-"+slot+"-01")
            if not folder.exists():
                self.skipTest("Saved first-cut feedback unavailable")
            with self.subTest(slot=slot):
                old=read(folder/"review_viewer.json")
                old["answers"].update(child="Yes, clear",like="Yes, funny")
                with self.assertRaisesRegex(ValueError,"Viewer objection"):
                    story.viewer(old,dict(self.b,brand="Neuphoria"),[],dict(beats=[]))
                with self.assertRaisesRegex(ValueError,"Marketing objection at 97"):
                    story.marketing(read(folder/"review_marketing.json"),self.b)

    def test_saved_formats(self):
        if not SAVED.exists():
            self.skipTest("Historical Neuphoria scout unavailable")
        data=read(SAVED)
        for platform,formats in data["formats"].items():
            for code,row in formats.items():
                with self.subTest(platform=platform,code=code):
                    result=scout.trend(None,platform,"saved",code,row,None)
                    self.assertEqual([e["seconds"] for e in result["examples"]],[e["seconds"] for e in row["examples"]])
                    self.assertNotIn("adapt",result)
                    self.assertNotIn("action_id",result)

    def test_a_child_follows_it_and_someone_likes_it(self):
        for k,answer in (("child","No, why does he hate door 3?"),("like","Not really, one watch is enough")):
            doc=support.viewer()
            doc["answers"][k]=answer
            with self.assertRaisesRegex(ValueError,"Viewer says .*"+answer[:3]):
                story.viewer(doc,self.b,[],dict(beats=[]))
            with self.assertRaisesRegex(ValueError,"script issue: "+k):
                brand.script_perception(dict(output("script"),**{k:"HOLD"}),"cut",dict(beats=[]),self.b)

    def test_travel_quiet_pass(self):
        notes=[]
        story.viewer(viewer(),self.b,notes,dict(beats=[]))
        story.marketing(market(),self.b)
        self.assertIn("not right now",notes[0])

    def test_stale_software_claim(self):
        b=fixture("software")
        b["facts"]["0"]["expires"]="2020-06-01"
        with self.assertRaisesRegex(ValueError,"expired"):
            brief(b)
        b["edition"]="premium"
        with self.assertRaisesRegex(ValueError,"version"):
            brief(b)

    def test_an_ordinary_product_has_its_own_category(self):
        b=fixture("general")
        b.update(product_kind="lunch box",product_action="Keeps the salad apart from the bread",kind_words=["lunch box"])
        brief(b)
        b.update(product_kind="vitamin box")
        brief(b)  # 24 Dec: a bank or a diet biscuit could not get through at all. The truth checker is told to be careful, nothing is refused
        from batch_judge import careful
        self.assertIn("vitamin",careful(b)); self.assertEqual(careful(dict(b,product_kind="lunch box")),"")

    def test_unsupported_amenity(self):
        p=finish_plan(brand.template("plan"))
        p.update(duration_s=10,brand=self.b["brand"],platform="instagram",timing_basis="quiet",
                 claims=["Private pool included"])
        p["discovery"].update(audience_question="What happens?",visible_outcome="Bench")
        with self.assertRaisesRegex(ValueError,"Unsupported claim"):
            story.story(self.b,p,self.d,brief(self.b),[],False)

    def test_unapproved_property_visual(self):
        with self.assertRaisesRegex(ValueError,"property"):
            story.assets(self.b,dict(representation="property",assets_used=[]),brief(self.b),self.d)

    def test_asset_bytes_and_rights(self):
        asset=self.d/"evidence.txt"
        asset.write_text("fixture",encoding="utf8")
        self.b["assets"]={"room":dict(self.b["facts"]["0"],type="property",file=asset.name,sha256=file_id(asset),
                                  platforms=["instagram"],cleared=True)}
        p=dict(representation="property",assets_used=["room"],platform="instagram",real_screens=[])
        story.assets(self.b,p,brief(self.b),self.d)
        asset.write_text("different",encoding="utf8")
        with self.assertRaisesRegex(ValueError,"clearance"):
            story.assets(self.b,p,brief(self.b),self.d)
        p["platform"]="youtube"
        with self.assertRaisesRegex(ValueError,"permission"):
            story.assets(self.b,p,brief(self.b),self.d)

    def test_uncertain_awareness(self):
        doc=viewer()
        doc["answers"]["73b"]="Maybe a resort, I'm not sure."
        with self.assertRaises(ValueError):
            story.viewer(doc,self.b,[],dict(beats=[]))

    def test_contradictory_approval(self):
        for q,answer in (("60","No, but it stopped to show me the name."),("72","I cannot remember if it was Rain Court.")):
            with self.subTest(q=q):
                doc=viewer()
                doc["answers"][q]=answer
                with self.assertRaises(ValueError):
                    story.viewer(doc,self.b,[],dict(beats=[]))
        for q,answer in (("97","Yes, but I would not repost it."),("98","The face is covered by the buttons.")):
            with self.subTest(q=q):
                doc=market()
                doc["answers"][q]=answer
                with self.assertRaises(ValueError):
                    story.marketing(doc,self.b)

    def test_offline_final_handoff(self):
        """Replace only media outputs with a short, non-playable text marker."""
        self.req.update(ui_layouts={"instagram":["lab"]})
        put(self.d/"request.json",self.req)
        self.through_script()
        scene=self.layout()
        scene.update(direction=self.call("direction"),pieces=["Rig"],mechanics=["Rig"])
        put(self.f/"scene.json",scene)
        put(self.f/"cues.json",dict(cues=[]))
        (self.f/"scene.tsx").write_text("export default function Placeholder(){return null}",encoding="utf8")
        info=self.call("preflight")
        run_id=read(self.d/".work/identity.json")["id"]
        build=info["build"]
        marker=self.f/"opaque.txt"
        sample=dict(info,revision=0,review_id="simulated-stills")
        put(self.f/"sample.json",sample)
        put(self.f/".operations"/f"sample-{build}.json",dict(uid=run_id,proof=sample["review_id"]))
        def route(folder,name):
            return marker if name=="video.mp4" else core.local(folder,name)
        with patch.object(media_flow,"export_path",return_value=marker),patch.object(production,"local",side_effect=route),\
             patch.object(media_flow,"stills_id",return_value=sample["review_id"]),\
             patch.object(media_flow,"produce",side_effect=AssertionError("render forbidden")):
            self.go()
            self.answer(["rough"])
            rows=ledger.load_ledger()["jobs"]
            token=next(k for k,v in rows.items() if v["role"]=="rough")
            raw=read(self.d/".work/receipts"/(token+".json"))
            rough=dict(raw["output"],session=raw["session"],isolated=True,review_id=sample["review_id"])
            put(self.f/"rough.json",rough)
            marker.write_text("synthetic hash input, no video",encoding="utf8")
            receipt=dict(build=build,media=file_id(marker),rough=digest(rough))
            put(self.f/"render.json",receipt)
            put(self.f/".operations"/f"render-{build}.json",dict(uid=run_id,proof=receipt["media"]))
            self.go()
            self.answer(["viewer"])
            self.answer(["marketing"])
            required=read(self.f/".inspection-needed.json")
            fields="script_match identity rights disclosures safe_area continuity motion audio sync pronunciation legibility ending claims viewer_context marketing_context"
            put(self.f/"inspection.json",dict(required,playback_evidence="simulation only",warnings_resolved="synthetic",
                **{k:"PASS" for k in fields.split()}))
            status=self.go()
            self.assertIn("explicit acceptance",str(status["needs"]))
            bundle=read(self.d/".work/examples.json")["bundle"]
            with self.assertRaises(ValueError):
                self.call("accept",bundle="wrong",words="approved")
            self.assertEqual(self.call("accept",bundle=bundle,words="approved")["state"],"DONE")
            self.assertEqual(self.call("resume")["state"],"DONE")
            original_jobs=set(ledger.load_ledger()["jobs"])
            self.layout(rail=900)
            changed=self.go()
            self.assertIn("Check actual playback",str(changed["needs"]))
            new=read(self.f/".inspection-needed.json")
            self.assertEqual(new["build"],build)
            self.assertNotEqual(new["ui"],required["ui"])
            self.assertEqual(set(ledger.load_ledger()["jobs"]),original_jobs)
            with self.assertRaisesRegex(ValueError,"current UI"):
                production.completed(core.Run("sim"),"ig-01")
            self.assertFalse(self.queue())
            self.layout()
            marker.write_text("changed hash",encoding="utf8")
            self.assertIn("Stale rough review or changed media",str(self.call()["needs"]))
            marker.write_text("synthetic hash input, no video",encoding="utf8")
            self.call("repair",kind="creative",reason="Revise posting copy")
            p=read(self.f/"plan.json")
            put(self.f/"plan.json",dict(p,title="New story title"))
            self.assertEqual(set(self.go()["ready"]),{"marketing"})

    def test_unseen_ui_and_recall_false_positives(self):
        doc=market()
        doc["answers"]["98"]="No faces are covered and no control overlaps the logo."
        story.marketing(doc,self.b)
        doc=viewer()
        doc["answers"]["60"]="No, it never stopped to show the name."
        story.viewer(doc,self.b,[],dict(beats=[]))

    def test_new_source_coverage(self):
        raw=read(self.d/"saved.json")
        put(self.d/"fresh.json",raw)
        put(self.d/"request.json",dict(self.req,platforms=dict(instagram=["fresh"]),research_started="2020-01-01T00:00:00+00:00"))
        with self.assertRaises((KeyError,ValueError)):
            self.call("scout")
        src=raw["formats"]["instagram"]["test"]
        row=src["examples"][0]
        from datetime import datetime, timedelta, timezone
        seen=datetime.now(timezone.utc)-timedelta(hours=2)
        src.update(observed=seen.date().isoformat(),examples=[dict(row,posted="2024-12-01",seconds=10,
            observed_at=seen.isoformat(timespec="seconds"),access="public player",metric_type="views",samples=[1,5,9])])
        src["transfer"].update(area="adjacent",query="travel")
        raw["coverage"]=dict(instagram={a:dict(access="public player",finding="recorded",limits="synthetic",
            queries=["travel","family trip","ghumne chalo"] if a=="adjacent" else [a,a+" two",a+" three"],status="observed" if a=="adjacent" else "no matches") for a in scout.AREAS})
        put(self.d/"fresh.json",raw)
        with self.assertRaisesRegex(ValueError,"fresh reader"):  # a scout from before the breakout hunt goes on without it
            self.call("scout")
        put(self.d/"request.json",dict(self.req,platforms=dict(instagram=["fresh"]),research_started="2026-12-24T00:30:00+05:30"))
        with self.assertRaisesRegex(ValueError,"no \"breakout\" area"):  # what explodes right now, brand or no brand, was never looked at
            self.call("scout")
        bare=dict(support.breakout_row(),misses=0); raw["coverage"]["instagram"]["breakout"]=bare; put(self.d/"fresh.json",raw)
        with self.assertRaisesRegex(ValueError,"misses"):  # hits alone are luck
            self.call("scout")
        raw["coverage"]["instagram"]["breakout"]=support.breakout_row()
        put(self.d/"fresh.json",raw)
        with self.assertRaisesRegex(ValueError,"fresh reader"):  # the search words were never checked by anyone
            self.call("scout")
        raw["search_plan"]=dict(checked_by="a fresh reader",added=["ghumne chalo","picnic season"])
        put(self.d/"fresh.json",raw)
        with self.assertRaisesRegex(ValueError,"never run"):  # what the fresh reader named cannot be dropped
            self.call("scout")
        raw["search_plan"]["added"]=["ghumne chalo"]
        raw["search_plan"]["added"].append("ai anime fight"); raw["coverage"]["instagram"]["adjacent"]["queries"].append("ai anime fight")  # no art style is a banned word: the scout goes on to the next check
        src["look"]="what we draw best"
        put(self.d/"fresh.json",raw)
        with self.assertRaisesRegex(ValueError,"look like"):  # the look comes from the watched clips, in the fixed words
            self.call("scout")
        src["look"]="anime"
        put(self.d/"fresh.json",raw)
        with self.assertRaisesRegex(ValueError,"none of its watched clips was described that way"):  # a label the watcher of the clips never wrote
            self.call("scout")
        src["look"]="real footage"
        put(self.d/"fresh.json",raw)
        self.assertIn("fresh",self.call("scout")["formats"]["instagram"])
        src["examples"][0]["observed_at"]=(seen-timedelta(days=45)).isoformat(timespec="seconds")  # a clip watched long ago is watched again
        src["observed"]=(seen-timedelta(days=45)).date().isoformat()
        put(self.d/"fresh.json",raw)
        with self.assertRaisesRegex(ValueError,"days ago"):
            self.call("scout")
        src["examples"][0]["observed_at"]=(seen-timedelta(days=5)).isoformat(timespec="seconds")   # one of the last 30 days counts, whoever watched it
        src["observed"]=seen.date().isoformat(); src["look"]=["real footage","2d flat"]            # and a format may show two looks
        put(self.d/"fresh.json",raw)
        self.assertIn("fresh",self.call("scout")["formats"]["instagram"])
        raw["coverage"]["instagram"]["adjacent"]["queries"]=["travel"]
        put(self.d/"fresh.json",raw)
        with self.assertRaisesRegex(ValueError,"at least three different searches"):  # one search is not a scout of an area
            self.call("scout")
        raw["coverage"]["instagram"]["adjacent"]["queries"]=["travel","family trip","ghumne chalo"]
        raw["coverage"]["instagram"]["direct"]["queries"]=["travel"]
        put(self.d/"fresh.json",raw)
        with self.assertRaisesRegex(ValueError,"distinct"):
            self.call("scout")

    def test_blended_sources(self):
        row=dict(source="saved cohort report",cohort="same age",result="strong completion",
                 limit="few releases",hook="tease",progression="new clues",payoff="reveal",voice="voiceover",
                 settled=True,seconds=[27])
        put(self.d/"campaign.json",dict(brand="Rain Court",campaign="simulation",platforms=dict(instagram={"C":row})))
        self.start()
        put(self.d/"request.json",dict(self.req,platforms=dict(instagram=["campaign+saved"])))
        run=core.Run("sim")
        c=run.load("choices.json")["slots"]["ig-01"]
        c.update(campaign="C")
        c["contributions"]["campaign"]="ending"
        data=scout.collect(run)
        with self.assertRaisesRegex(ValueError,"tradeoff"):
            scout.direction(run,"ig-01",data)
        c.update(tradeoff="adapt the ending",priority="saved")
        result=scout.direction(run,"ig-01",data)
        self.assertEqual(result["campaign_source"],row["source"])
        self.assertIn(27,result["observed_seconds"])
        self.assertNotIn(row["source"],result["evidence"])
