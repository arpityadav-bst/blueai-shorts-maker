"""Creative drafts, critiques and script contests."""
import support
from support import *


class Drafts(Base):
    def test_script_flow(self):
        result=self.through_script()
        self.assertIn("Prepare the scene contract",str(result["needs"]))
        self.assertEqual(self.call("resume"),result)
        self.assertEqual(len(ledger.load_ledger()["jobs"]),14)
        review=self.call("script")
        self.assertEqual(review["facts"],{"0":self.b["facts"]["0"]["statement"]})
        self.assertEqual(review["promise_id"],read(self.f/".perception.json")["input_id"])
        put(self.f/"promise.json",dict(input_id=review["promise_id"],verdict="HOLD",evidence="No proof of shelter"))
        with self.assertRaisesRegex(ValueError,"perceived promise"):
            core.Run("sim").bi("media","ig-01")

    def test_staging_and_implied_claims(self):
        p=dict(beats=[dict(facts=["0"])])
        script=dict(output("script"),perceived_promise="The talking bench is a joke. Is shelter guaranteed?")
        review=brand.script_perception(script,"cut",p,self.b)
        self.assertEqual(review["perception"],script["perceived_promise"])
        for defect in (dict(truth="HOLD"),dict(curiosity="HOLD"),dict(perceived_promise="")):
            with self.assertRaises(ValueError):
                brand.script_perception(dict(script,**defect),"cut",p,self.b)
        confirmation=dict(input_id=review["promise_id"],verdict="PASS",evidence="Bench detail")
        for defect in (dict(verdict="HOLD"),dict(evidence=""),dict(input_id="old")):
            with self.assertRaises(ValueError):
                brand.verify_promise(review,dict(confirmation,**defect))
        with self.assertRaises(ValueError):
            brand.verify_promise(brand.script_perception(script,"new cut",p,self.b),confirmation)

    def test_creative_draft_before_commit(self):
        self.req.update(stage="ideas",method="local-with-critiques")
        put(self.d/"request.json",self.req)
        self.start()
        packets=[self.call("packet",lens=k)["material"] for k in brand.MINDS]
        self.assertEqual(len({v["task"] for v in packets}),3)
        self.assertEqual(set(packets[0]["observations"]),{"0"})
        self.assertTrue(packets[0]["source_evidence"]["saved"]["appeal"])
        self.assertEqual(set(packets[0]["source_evidence"]["saved"]["observed"]),{"opening","middle","ending"})
        token=next(t for t,row in self.queue().items() if row["role"]=="smart")
        self.call("take",ticket=token)
        path=self.d/".work/inbox"/(token+".json")
        draft=output("smart")
        for i,x in enumerate(draft["expanded"]):
            x.update(entry=f"Start {i}",turn=f"End {i}",story=f"Start {i} identical demonstration End {i}")
        envelope=dict(id=token,session=token,provider="local",model="fixture",isolated=False,
                      finished=ledger.now(),state="returned",usage=dict(input=200,output=100))
        put(path,dict(envelope,output=draft))
        with self.assertRaisesRegex(ValueError,"repeats one scene"):
            self.call("resume")
        self.assertEqual(ledger.load_ledger()["jobs"][token]["state"],"pending")
        self.assertFalse((self.f/"records/smart.json").exists())
        put(path,dict(envelope,output=output("smart")))
        self.call("resume")
        self.assertTrue((self.f/"records/smart.json").exists())
        self.assertEqual(len(ledger.load_ledger()["jobs"]),1)

    def test_ranked_full_handoff(self):
        p,versions=self.ranked_setup()
        self.answer(ledger.RANKED)
        vote=read(self.f/".vote.json")
        self.assertEqual(vote["winner"],"B")
        self.assertEqual([j["order"] for j in vote["rounds"][0]["judges"]],["ABC","BCA","CAB"])
        self.answer(["opening"])
        p["beats"]=versions["B"]["beats"]
        put(self.f/"plan.json",p)
        put(self.f/"director.json",dict(winner="B",notes={"A":"Keep the bench","C":"Lose the drip"}))
        self.go()
        self.answer(["script"])
        ref=read(self.f/".perception.json")
        put(self.f/"promise.json",dict(input_id=ref["input_id"],verdict="PASS",evidence="bench"))
        self.assertIn("Prepare the scene contract",str(self.go()["needs"]))
        self.assertEqual(self.call("forecast")["independent_reviews"],3)
        self.assertEqual(self.call("status")["budget"]["reviews"]["completed"],8)
        plan=read(self.f/"plan.json")
        plan["comparisons"][0]["judges"][0]["ranking"]=["A","B","C"]
        put(self.f/"plan.json",plan)
        with self.assertRaisesRegex(ValueError,"Ranked comparison changed"):
            self.call("plan")

    def test_ranked_concern_from_dissent(self):
        self.ranked_setup()
        orig=output
        def dissent(role):
            row=orig(role)
            if role=="rank3":
                row["risks"]["3"]=["claim"]
            return row
        with patch.dict(vars(support),output=dissent):
            self.answer(ledger.RANKED)
        self.assertFalse(self.queue())
        self.assertEqual(read(self.f/".concerns.json")["direct"],["claim"])

    def test_ranked_invalid_votes(self):
        import ranking
        def parse(value):
            return ranking.ballot("ABC",dict(session="s",output=value))
        for change in (dict(objection=True),dict(ranking=[]),dict(ranking=[1,2,2]),
                       dict(ranking=[True,2,3]),dict(risks={"1":[]}),dict(reasons={})):
            with self.assertRaises(ValueError):
                parse(dict(output("rank1"),**change))
        votes=[ranking.ballot(order,dict(session=order,output=output("rank3"))) for order in ranking.ORDERS]
        with self.assertRaisesRegex(ValueError,"majority"):
            ranking.decide(votes)
        votes[2]["session"]=votes[1]["session"]
        with self.assertRaisesRegex(ValueError,"Independent"):
            ranking.decide(votes)

    def test_script_only_objection(self):
        import ranking
        judges=[ranking.ballot(order,dict(session=role,output=output(role))) for order,role in zip(ranking.ORDERS,ranking.ROLES)]
        j=judges[1]
        j.update(objection=True,blocker=dict(scope="script",code="claim",script=3,evidence="Script 3 says four seconds."))
        j["risks"]["A"]=["claim"]
        self.assertEqual(ranking.decide(judges)["winner"],"B")
        self.assertTrue(j["objection"])
        for change in (dict(scope="shared"),dict(scope="premise"),dict(code="safety"),dict(script=1,evidence="Script 1 says four seconds."),dict(evidence="Script 3 and 1"),dict(script=None,evidence="Ambiguous")):
            other=deepcopy(judges)
            other[1]["blocker"].update(change)
            with self.assertRaisesRegex(ValueError,"objection"):
                ranking.decide(other)

    def scouted(self,slots,formats,ranked=None,seconds=35,chosen=None,over=None,**req):
        """One real pass from request to binding. formats: code to (name, creators, seconds of each clip)."""
        today=datetime.now().date().isoformat()
        def row(code,name,makers,times):
            return dict(name=name,observed=today,opening="open "+code,pacing="p",voice="v",payoff="end",structure_basis="b",look="3d plain",
                transfer=dict(area="direct",driver="d",risk="r"),examples=[dict(url=f"https://www.instagram.com/reel/{code}{i}/",creator=m,
                opening="o",middle="m",ending="e",audio="a",metric="9 views",seconds=t,viewed=True) for i,(m,t) in enumerate(zip(makers,times))])
        put(self.d/"saved.json",dict(brand=self.b["brand"],formats=dict(instagram={c:row(c,*f) for c,f in formats.items()})))
        put(self.d/"campaign.json",dict(brand=self.b["brand"],campaign="simulation",platforms=dict(instagram={"C":dict(source="own",cohort="c",
            result="r",limit="l",hook="h",progression="p",payoff="e",voice="v",settled=True,seconds=[13])})))
        put(self.d/"request.json",dict(self.req,platforms=dict(instagram=slots),**req))
        got=self.call("scout")
        advise=lambda codes:{c:dict(rank=i,status="recommend",subject="s",reason="r",transfer="t",payoff="p",risk="k") for i,c in enumerate(codes,1)}
        used={x for sl in slots for x in sl.split("+")}
        put(self.d/"recommendations.json",dict(evidence_id=got["evidence_id"],platforms=dict(instagram={src:advise(["C"] if src=="campaign" else ranked or formats) for src in used})))
        c=dict(hook="h",progression="p",voice="v",payoff="e",audience_question="q?",reason="r",style="s",timing_basis="t",seconds=seconds,by="user",
            authority="offline",facts=["0"],contributions=dict(saved="x",campaign="y"),campaign="C",saved=chosen or next(iter(ranked or formats)),
            tradeoff="t",priority="saved")
        put(self.d/"choices.json",dict(evidence_id=got["evidence_id"],recommendation_id=self.call("recommend")["recommendation_id"],
            slots={f"ig-{i:02}":c for i,_ in enumerate(slots,1)},passed_over=dict(instagram=over or {})))
        return self.call("bind")

    def test_scouts_choose_the_format(self):
        strong={"X":("How a X becomes a Y","abcd",(31,40,35,38))}
        weak={"T":("Tiny house","z",(35,))}
        # one scouted slot does not open campaign for the others
        for slots in (["campaign"],["saved","campaign"]):
            with self.assertRaisesRegex(ValueError,"campaign results alone"):
                self.scouted(slots,strong)
        # after the stop the same run goes on with other sources, evidence and recommendations
        # a strong format that lost its slot needs a reason, in this scout and in later runs that never copied it
        for formats in ({**weak,**strong},weak):
            with self.assertRaisesRegex(ValueError,"Strong formats no slot uses on instagram: How a X becomes a Y"):
                self.scouted(["saved"],formats,ranked=list(formats))
        self.scouted(["saved"],weak,over={"How a X becomes a Y":"made three times last week"})
        self.assertEqual(read(self.d/"binding.json")["passed_over"],{"instagram":{"How a X becomes a Y":"made three times last week"}})
        shelf=next((self.d.parents[1]/"state/formats").glob("*.json"))
        self.assertEqual(read(shelf)["formats"]["instagram"]["how a x becomes a y"]["seconds"],[31,40,35,38])

    def test_a_format_is_watched_before_it_is_used(self):
        clips={"X":("How a X becomes a Y","abc",(31,40,35))}
        self.watch=False
        with self.assertRaisesRegex(ValueError,"watch this format before using it.*X0/ https.*X1/"):
            self.scouted(["saved"],clips)
        self.watched()
        half=self.d.parents[1]/"state/watched/X1.json"
        put(half,dict(read(half),engine=""))
        (half.parent/"X2.json").unlink()
        with self.assertRaisesRegex(ValueError,"X1/$"):
            self.scouted(["saved"],clips)
        self.watched()
        self.scouted(["saved"],clips)
        self.assertEqual(read(self.d/"binding.json")["studied"]["ig-01"]["saved"][0]["engine"],"engine of X0")

    def test_the_script_keeps_the_watched_format(self):
        self.rounds=5
        self.seed()
        p=finish_plan(read(self.f/"plan.json"))
        run=core.Run("sim")
        self.assertEqual([r["what"].split()[0] for r in p["scout"]["locked"]],list(production.KEEP))
        with self.assertRaisesRegex(ValueError,"shows 0 rounds and needs 3"):
            production.keeps_format(run,"ig-01",p)
        p["scout"]["rounds"]=[dict(what="fix "+str(n),beats=[n]) for n in (1,2,3)]
        production.keeps_format(run,"ig-01",p)
        for spoil in (lambda s:s["locked"][1].update(kept="yes"),lambda s:s["locked"][1].update(what="something else entirely"),
                      lambda s:s["locked"][2].update(beats=[99]),lambda s:s["rounds"][2].update(beats=[1])):
            bad=deepcopy(p); spoil(bad["scout"])
            with self.assertRaises(ValueError):
                production.keeps_format(run,"ig-01",bad)

    def test_scout_length_is_not_cut_in_silence(self):
        clips={"X":("How a X becomes a Y","abcde",(31,40,35,38,12))}
        for source in ("saved","campaign+saved"):
            with self.assertRaisesRegex(ValueError,"duration_reason"):
                self.scouted([source],clips,seconds=13)
        self.scouted(["campaign+saved"],clips,seconds=35)

    def test_campaign_alone_on_the_users_words(self):
        self.scouted(["campaign"],{"T":("Tiny house","z",(35,))},seconds=13,campaign_only="Yes, only from our results")

    def test_broken_format_memory_is_named(self):
        weak={"T":("Tiny house","z",(35,))}
        with self.assertRaisesRegex(ValueError,"Strong formats"):
            self.scouted(["saved"],{**weak,"X":("Strong","abc",(30,30,30))},ranked=["T","X"])
        shelf=next((self.d.parents[1]/"state/formats").glob("*.json"))
        old=read(shelf)
        for v in old["formats"]["instagram"].values(): v["seen"]="2020-01-01"
        shelf.write_text("{",encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"remembered formats cannot be read"):
            self.scouted(["saved"],weak)
        put(shelf,old)
        self.scouted(["saved"],weak)  # an old trend asks for nothing

    def test_script_review_budgets(self):
        self.req.update(method="local-with-critiques",platforms={"youtube":["fresh"],"instagram":["saved"]})
        put(self.d/"request.json",self.req)
        default=self.call("forecast")
        self.assertEqual((default["base_jobs"],default["independent_reviews"],default["extra_viewer_turns"]),(29,21,2))
        for method,n in (("ranked",21),("sequential",27)):
            put(self.d/"request.json",dict(self.req,script_review=method))
            self.assertEqual(self.call("forecast")["independent_reviews"],n)
        self.req["platforms"]["youtube"]=["campaign"]
        put(self.d/"request.json",self.req)
        self.assertEqual(self.call("forecast")["independent_reviews"],24)
        self.req["platforms"]["instagram"]=["campaign"]
        put(self.d/"request.json",self.req)
        self.assertEqual(self.call("forecast")["independent_reviews"],27)
        for name in ledger.RANKED:
            self.assertEqual(ledger.worker_for({"codex_reviews":{"model":"fixture"}},name)[0],"codex")

    def test_excluded_idea_cannot_return(self):
        self.held_exercise()
        packet=self.call("minds")
        self.assertIsNone(packet["candidates"]["clever"][1])
        self.assertEqual(packet["excluded"],{"clever2":"missing route"})
        with self.assertRaisesRegex(ValueError,"Edit the pending.*Cannot retain held idea"):
            self.answer(["kill"])

    def test_one_bound_idea_recheck(self):
        self.held_exercise()
        before=read(self.f/"records/clever-critique.json")
        row=output("clever")["expanded"][1]
        fix=dict(index=2,premise="seed0",replacement=row)
        action=lambda:self.call("repair",kind="creative",lens="clever",reason="missing route")
        put(self.f/"correction.json",fix)
        with self.assertRaisesRegex(ValueError,"unchanged"):
            action()
        row.update(turn="the map opens")
        put(self.f/"correction.json",fix)
        action()
        with self.assertRaisesRegex(ValueError,"spent"):
            action()
        self.go()
        self.answer(["clever-recheck"])
        self.assertEqual(self.call("minds")["candidates"]["clever"][1],row)
        self.assertEqual(read(self.f/"records/clever-critique.json"),before)
        self.answer(["kill"])

    def test_shared_or_incomplete_hold(self):
        from creative import exclusions
        for change in (dict(scope="shared"),dict(items=[]),dict(verdict="HOLD")):
            with self.assertRaises(ValueError):
                exclusions(dict(output("clever-critique"),**change),"clever")
        with self.assertRaises(ValueError):
            exclusions(dict(verdict="HOLD",reason="no detail"),"clever")

    def test_story_criterion_reaches_ranked_judges(self):
        rule=self.game_prompts("story","ranked")
        self.assertEqual(rule,brand.game_check({}))
        self.assertIn("personal consequence",rule)
        self.assertIn("what that move changes in the game",rule)

    def test_demo_criterion_reaches_sequential_judges(self):
        self.assertIn("in-game result",self.game_prompts("demonstration","sequential"))
        with self.assertRaises(ValueError):
            brand.game_check({"direction":{"purpose":"waiver"}})

    def test_delegated_focus_before_binding(self):
        self.start()
        run=core.Run("sim")
        choice=run.load("choices.json")["slots"]["ig-01"]
        obs=scout.collect(run)
        run.b["facts"]["other"]=dict(run.b["facts"]["0"],verified=True,permitted=True)
        scout.direction(run,"ig-01",obs)
        choice["by"]="delegated"
        with self.assertRaisesRegex(ValueError,"focus_reason"):
            scout.direction(run,"ig-01",obs)
        choice["facts"].append("other")
        scout.direction(run,"ig-01",obs)
        choice.update(facts=["0"],focus_reason="Only this detail fits the requested event.")
        scout.direction(run,"ig-01",obs)

    def test_game_expansion_requires_visible_action(self):
        from creative import exercise
        draft=output("smart")
        with self.assertRaisesRegex(ValueError,"player_action"):
            exercise(draft,"smart",{"0":dict(move=move())},True)
        for x,goal in zip(draft["expanded"],("save a route","escape","block a rival")):
            x.update(story=f"One region. Teams divide territory to {goal} and two regions remain",visible_before="One region",player_action="divide territory",visible_result="two regions remain",player_question="Where should I cut?")
        exercise(draft,"smart",{"0":dict(move=move())},True)
        draft["expanded"][1]["player_action"]="earn bonus points"
        with self.assertRaisesRegex(ValueError,"visible player action"):
            exercise(draft,"smart",{"0":dict(move=move())},True)

    def test_reveal_only_and_unverified_precision(self):
        from creative import exercise
        d=output("smart")
        facts={"0":{"unsupported_phrases":["equal areas"],"move":move()}}
        for x in d["expanded"]:
            x.update(visible_before="One region",player_action="divide territory",visible_result="two regions remain",player_question="How can I get equal areas?",story="One region. I divide territory and two regions remain")
        with self.assertRaisesRegex(ValueError,"unsupported control"):
            exercise(d,"smart",facts,True)
        d["expanded"][0].update(player_question="Where is the weak connection?",story="Two regions remain. I divide territory. One region.")
        with self.assertRaisesRegex(ValueError,"starting state"):
            exercise(d,"smart",facts,True)

    def test_play_evidence_missing_or_invented(self):
        from story import gameplay
        action=dict(story="Two inventory stacks change",caption="I share supplies",facts=["share"],story_moves=True)
        facts={"share":{"verified":True,"move":move()}}
        beats=[action,dict(story="Final beat")]
        def verify():
            gameplay(beats,facts,True,dict(next_curiosity="Who needs supplies?",audience_question="Where are the ducks?"))
        with self.assertRaisesRegex(ValueError,"verified player"):
            verify()
        action["play"]=dict(visible_before="One stack",action="share supplies",visible_result="Two inventory stacks change",question="Who needs supplies?",fact="share",fiction="Ducks walking",instead="keep them")
        with self.assertRaisesRegex(ValueError,"visually"):
            verify()
        action["story"]="One stack. I could keep them. I share supplies. Two inventory stacks change."
        verify()
        for field,value in (("fiction",""),("action","get coins"),("question","Where are the ducks?"),("fact","coins"),("visible_result","share supplies"),("visible_result","Ducks walking"),("fiction","Two inventory stacks change"),("instead",""),("instead","sell them"),("instead","share supplies"),("instead","supplies"),("instead","inventory stacks")):
            with patch.dict(action["play"],{field:value}),self.assertRaises(ValueError):
                verify()
        with patch.dict(action["play"],{"instead":""}):
            gameplay(beats,facts,True,choice=False)
        with patch.dict(action,story="One stack. I share supplies. I could keep them. Two inventory stacks change."),self.assertRaisesRegex(ValueError,"passed up"):
            verify()
        facts["share"].pop("move")
        with self.assertRaisesRegex(ValueError,"feature name"):
            verify()
        facts["share"].update(move=move(),verified=False)
        with self.assertRaises(ValueError):
            verify()
        facts["share"]["verified"]=True
        beats.reverse()
        with self.assertRaises(ValueError):
            verify()

    def test_game_brief_needs_moves(self):
        b=fixture("game")
        with self.assertRaisesRegex(ValueError,"Need 8 moves"):
            brief(b)
        game_brief(b)
        brief(b)
        self.assertIn("What visibly changes: Team 0 is in two groups",brand.describe(b["facts"]["0"]))
        self.assertEqual(brand.describe(b["facts"]["14"]),b["facts"]["14"]["statement"])
        for change in (dict(limit=""),dict(result="Split team 0"),dict(action="Split team 1",result="Team 1 is in two groups")):
            with self.subTest(change=change),patch.dict(b["facts"]["0"]["move"],change),self.assertRaises(ValueError):
                brief(b)
        brief(fixture("travel"))

    def test_idea_on_a_feature_name(self):
        from creative import exercise
        with self.assertRaisesRegex(ValueError,"feature name"):
            exercise(output("smart"),"smart",{"0":{}},True)

    def test_name_never_gets_its_own_caption(self):
        from story import no_intro
        move_beat=dict(story="Split the camp",caption="In Rain Court I split it",play={})
        no_intro([dict(story="A flag waves",caption="Why now?"),move_beat],"Rain Court")
        no_intro([dict(story="A sign reads Rain Court",caption="Why now?")],"Rain Court")
        after=dict(story="Two camps stand",caption="Rain Court split them")
        no_intro([dict(move_beat,play=dict(visible_result="Two camps stand")),after],"Rain Court")
        no_intro([dict(story="A flag waves",spoken="Rain Court got me again",caption="Rain Court got me again"),move_beat],"Rain Court")
        with self.assertRaisesRegex(ValueError,"introduces the game"):
            no_intro([dict(story="A flag waves",caption="We play Rain Court"),move_beat],"Rain Court")
        with self.assertRaisesRegex(ValueError,"inside the story"):
            no_intro([dict(story="A flag waves",caption="Why now?")],"Rain Court")

    def test_curiosity_stops_a_loved_story(self):
        import ranking
        judges=lambda: [ranking.ballot(order,dict(session=role,output=output(role))) for order,role in zip(ranking.ORDERS,ranking.ROLES)]
        votes=judges()
        votes[0]["curiosity"]["B"]="HOLD"
        self.assertEqual(ranking.decide(votes)["winner"],"B")
        votes[1]["curiosity"]["B"]="HOLD"
        with self.assertRaisesRegex(ValueError,"curious about the story"):
            ranking.decide(votes)
        loser=judges()
        for v in loser:
            v["curiosity"]["A"]="HOLD"
        self.assertEqual(ranking.decide(loser)["winner"],"B")
        with self.assertRaisesRegex(ValueError,"curiosity"):
            ranking.ballot("ABC",dict(session="s",output=dict(output("rank1"),curiosity={"1":"PASS"})))

    def test_new_opening_keeps_the_choice(self):
        from story import opening_guard
        from opening import beats as cut, decide
        facts={"split":dict(verified=True,move=move())}
        scene=[dict(start_s=0,end_s=3,story="One camp. A gate or the wall. A sign reads Rain Court",spoken="",caption="Which one?",facts=["split"],story_moves=True),
               dict(start_s=3,end_s=9,story="The player breaks the wall. Two camps",spoken="",caption="",facts=["split"],story_moves=True,
                    play=dict(fact="split",visible_before="one camp",action="breaks the wall",visible_result="two camps",instead="a gate or",question="Where next?",fiction="clay")),
               dict(start_s=9,end_s=12,story="A nod",spoken="",caption="",facts=[],story_moves=True)]
        fits=opening_guard(scene,facts,True,"Rain Court")
        current=cut(dict(beats=scene),10) if "opening_excerpt" in scene[2] else [
            {k:x[k] for k in ("start_s","end_s","story","spoken","caption")} for x in scene[:2]]
        self.assertTrue(fits(current))
        good=deepcopy(current)
        good[0]["caption"]="Why that one?"
        self.assertTrue(fits(good))
        for lost in ("A gate or the wall. A sign reads Rain Court","One camp. A sign reads Rain Court","One camp. A gate or the wall"):
            bad=deepcopy(current)
            bad[0]["story"]=lost
            self.assertFalse(fits(bad),lost)
        seen=[]
        def ask(role,material,after,blind):
            seen.append(role)
            if role=="opening":
                return dict(score=4,strong_claim_or_question=False,swipe_points=[])
            bad=deepcopy(material["opening"])
            bad[0]["story"]="A flag waves for "+role
            return dict(options=[bad,bad])
        scene[2]["opening_excerpt"]="A nod"
        self.assertEqual(decide(dict(beats=scene),"independent",ask,None,fits)["kept_or_new"],"kept")
        self.assertEqual(len(seen),4)

    def test_sequential_curiosity_stop(self):
        original=output
        def bored(role):
            row=original(role)
            if role in ("C1","C2"):
                row["curiosity"]={"1":"HOLD","2":"HOLD"}
            return row
        with patch.dict(vars(support),output=bored),self.assertRaisesRegex(AssertionError,"curious about the story"):
            self.through_votes()

    def test_three_way_split(self):
        import ranking
        def ballots(first=(1,2,3),**change):
            """One favourite each. C is second twice, so it has the best combined order."""
            rows=[]
            for order,best in zip(ranking.ORDERS,("CBA","BCA","ACB")):
                out=dict(output("rank1"),ranking=[order.index(k)+1 for k in best],**change)
                rows.append(ranking.ballot(order,dict(session=order,output=out)))
            return rows
        pick=dict(winner="C",by="delegated",authority="delegated picks",reason="best combined order")
        with self.assertRaisesRegex(ValueError,"split.json"):
            ranking.decide(ballots())
        result=ranking.decide(ballots(),pick)
        self.assertEqual((result["winner"],result["split"]["by"]),("C","delegated"))
        with self.assertRaisesRegex(ValueError,"best combined"):
            ranking.decide(ballots(),dict(pick,winner="A"))
        self.assertEqual(ranking.decide(ballots(),dict(pick,winner="A",by="user"))["winner"],"A")
        with self.assertRaisesRegex(ValueError,"authority"):
            ranking.decide(ballots(),dict(pick,authority=""))
        bored=ballots(curiosity={"1":"HOLD","2":"HOLD","3":"HOLD"})
        with self.assertRaisesRegex(ValueError,"curious about the story"):
            ranking.decide(bored,pick)
        upset=ballots()
        upset[0].update(objection=True,blocker=dict(scope="script",code="claim",script=3,evidence="Script 3 says so."))
        with self.assertRaisesRegex(ValueError,"objection"):
            ranking.decide(upset,pick)
        clear=[ranking.ballot(o,dict(session=r,output=output(r))) for o,r in zip(ranking.ORDERS,ranking.ROLES)]
        with self.assertRaisesRegex(ValueError,"majority already"):
            ranking.decide(clear,pick)
