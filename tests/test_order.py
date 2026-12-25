"""The order: real wishes in, honest options out, and a run that keeps to the answer."""
import support
from support import *

class Order(Base):
    def setUp(self):
        super().setUp()
        p=patch.object(order,"REQUIRED",True); p.start(); self.addCleanup(p.stop)
        self.home=self.d.parents[1]; own=self.home/"state/brand-notes/_all.md"; own.parent.mkdir(parents=True,exist_ok=True); own.write_text("",encoding="utf-8")  # a computer whose owner keeps notes: the shipped rules page has its own test (test_any_brand.py)

    def test_what_the_owner_already_said_about_a_brand_rides_on_every_answer(self):
        notes=self.home/"state/brand-notes"; notes.mkdir(parents=True,exist_ok=True)
        (notes/"sunny.md").write_text("- Instagram only, never YouTube Shorts.\n",encoding="utf-8")
        got=self.ask(brand="Sunny Stays Goa",said="make 2 reels for sunny stays")
        self.assertIn("Instagram only",got["standing"]); self.assertIn("never ask what they already answer",got["mind"])
        self.assertNotIn("standing",self.ask("other",brand="Airtap",said="make 2 videos for airtap"))
        self.assertEqual(order.brand_notes("Sunny"),"- Instagram only, never YouTube Shorts.")
        (notes/"sunny.md").write_text('- Instagram only.\n- order: {"platform": "instagram", "market": "India, Hinglish"}\n- batch: {"voice": "fal:eleven-v3:Chris", "voice_yes": "this one"}\n',encoding="utf-8")
        asked,took=order.from_notes(dict(brand="Sunny Stays Goa",said="make 5 videos",videos=dict(any=5)))
        self.assertEqual((asked["videos"],asked["market"],took),({"instagram":5},"India, Hinglish",["platform","market"]))  # what the notes answer is never asked
        said=order.from_notes(dict(brand="Sunny Stays Goa",said="x",videos=dict(youtube=2),market="US, English"))[0]
        self.assertEqual((said["videos"],said["market"]),({"youtube":2},"US, English"))  # what the user says in this order wins over the notes
        self.assertEqual(order.noted("Sunny Stays Goa","batch")["voice"],"fal:eleven-v3:Chris")
        (notes/"sunny.md").write_text('- order: {not json}\n',encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"not one JSON object"):
            order.noted("Sunny Stays Goa","order")
        (notes/"sunny.md").write_text('- order: {"platform": "instagram"} (said 3 March)\n',encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"not one JSON object"):  # a machine line with words after it is never silently ignored
            order.noted("Sunny Stays Goa","order")
        (notes/"sunny.md").write_text('- order: {"platform": ["instagram"]}\n',encoding="utf-8")
        self.assertEqual(order.from_notes(dict(brand="Sunny Stays Goa",said="x",videos=dict(any=2)))[0]["videos"],{"any":2})  # a platform that is not one name is not used

    def seen(self,ident,rounds=6,seconds=50):
        put(self.home/"state/watched"/(ident+".json"),dict(seconds=seconds,rounds=rounds,speech="captions",watched="2026-12-22",
            scenes=[dict(start=str(i),picture=f"picture {i} of {ident}",spoken="so") for i in range(4)],**dict({k:k+" of "+ident for k in scout.STUDY.split()},look="plain 3D shapes, the look of "+ident)))

    def card(self,name="How a X becomes a Y",platform="youtube",days=0,ids="abc"):
        for i in ids: self.seen(name[-1]+i)
        link=dict(youtube="https://www.youtube.com/watch?v=",instagram="https://www.instagram.com/reel/")[platform]
        put(self.home/"formats"/(order.slug(name)+".json"),dict(name=name,platform=platform,seen=(datetime.now()-timedelta(days=days)).date().isoformat(),
            clips=[dict(url=link+name[-1]+i,creator="maker "+i,seconds=50,views=9) for i in ids],watched={}))

    def ask(self,name="job",**row):
        path=self.home/"runs"/name/"order.json"
        old=read(path) if path.is_file() else {}
        if not old: row.setdefault("end_card","no")  # the end card has its own test; everywhere else it is already answered
        put(path,{k:v for k,v in dict(old,**row).items() if v is not None})
        return order.order(name)

    def yes(self,name="job",words="Yes, go",**row):
        plan=self.ask(name,**row)
        self.assertEqual(plan["state"],"PLAN",plan)
        return self.ask(name,agreed=dict(plan=plan["plan_id"],words=words))

    def fields(self,got):
        self.assertEqual(got["state"],"ASK",got)
        for q in got["questions"]:
            self.assertTrue(2<=len(q["options"])<=4,q)
        return {q["field"]:[x["value"] for x in q["options"]] for q in got["questions"]}

    def scout(self,name,platform,codes,source="fresh"):
        """What a real scout leaves behind: evidence, two watched clips of each format, advice."""
        folder=self.home/"runs"/name
        now=datetime.now().astimezone()
        link=dict(youtube="https://www.youtube.com/shorts/",instagram="https://www.instagram.com/reel/")[platform]
        rows={}
        for c in codes:
            for i in "12": self.seen(platform[0]+c+i,seconds=20)
            rows[c]=dict(name="Format "+c,observed=now.date().isoformat(),opening="o",pacing="p",payoff="e",voice="v",structure_basis="b",look="3d plain",
                transfer=dict(area="direct",query="q direct",driver="d",risk="r",job="where it turns"),examples=[dict(url=link+platform[0]+c+i,creator="m"+c+i,posted=(now-timedelta(days=9)).date().isoformat(),metric="9 views",
                seconds=20,viewed=True,opening="o",middle="m",ending="e",audio="a",observed_at=now.isoformat(),access="public",metric_type="views",samples=[0,10,19]) for i in "12"])
        old=read(folder/"fresh.json") if (folder/"fresh.json").is_file() else dict(brand=read(folder/"order.json")["brand"],formats={},coverage={})
        old["formats"][platform]=rows
        old["coverage"][platform]={a:dict(queries=["q "+a,"q "+a+" 2","q "+a+" 3"],access="public",finding="f",limits="l",status="observed",none_because="n") for a in scout.AREAS}
        old["coverage"][platform]["breakout"]=support.breakout_row()
        old["search_plan"]=dict(checked_by="a fresh reader",added=[],said="nothing to add")
        put(folder/"fresh.json",old)

    def brief(self,name,brand_name):
        b=deepcopy(self.b); b["brand"]=brand_name
        for f in b["facts"].values():
            if "scope" in f: f["scope"]=[brand_name,b["market"],b["edition"]]
        put(self.home/"runs"/name/"brief.json",b)

    def advise(self,name):
        got=shorts.inspect_step(NS(action="scout",slot=None),core.Run(name))
        put(self.home/"runs"/name/"recommendations.json",dict(evidence_id=got["evidence_id"],platforms={p:{s:{c:dict(status="recommend",rank=i,
            subject="s",reason="r "+c,transfer="t",payoff="p",risk="k") for i,c in enumerate(codes,1)} for s,codes in rows.items()} for p,rows in got["formats"].items()}))
        advice=scout.recommend(core.Run(name))  # the trial ideas agreed with the scout; the trial itself has its own test
        put(self.home/"runs"/name/"trial.json",dict(recommendation_id=advice["recommendation_id"],platforms={p:[dict(format=r["format"],source=s,best="t",why="w",ideas=[dict(id="i")]) for s,rows in srcs.items() for r in rows] for p,srcs in advice["platforms"].items()}))
        return got["evidence_id"]

    def choose(self,name,picks):
        """The real binding, with the person's formats per slot."""
        folder=self.home/"runs"/name
        shorts.inspect_step(NS(action="scout",slot=None),core.Run(name))
        run=core.Run(name)
        rows={}
        for key,row in run.slots.items():
            src=row["source"]
            rows[key]={**dict(hook="h",progression="p",voice="v",payoff="e",audience_question="q?",reason="r",style=row.get("style","s"),timing_basis="t",seconds=picks.get("seconds",20),
                by="user",authority="offline",facts=["0"],contributions={src:"x"},departure="the user's pick"),src:picks[key]}
        put(folder/"choices.json",dict(evidence_id=digest(scout.collect(run)),recommendation_id=scout.recommend(core.Run(name))["recommendation_id"],slots=rows,
            passed_over={p:{f"Format {c}":"kept for later" for c in "ABCDEFGHIJKL"} for p in run.req["platforms"]}))
        return selection.bind(core.Run(name))

    # 1. "Make 1 YouTube and 1 Insta short for Audi's latest car", nobody made anything for Audi before
    def test_a_new_brand_is_told_asked_and_followed(self):
        self.card()
        said=dict(brand="Audi",said="Make 1 yt and 1 insta short for Audi latest car",videos=dict(youtube=1,instagram=1),product="latest car")
        got=self.ask(**said)
        self.assertIn("Audi is new here",got["have"][0])
        fields=self.fields(got)
        self.assertEqual(set(fields),{"market","formats_from"})  # never a question about the user's own photos: the skill looks them up itself
        self.assertEqual(fields["formats_from"][0],"fresh")  # one YouTube format from another brand is an option, never the advice
        self.assertIn("known",fields["formats_from"])
        got=self.ask(market="India, English",look="simple shapes",formats_from="fresh")
        self.assertEqual(got["state"],"NEED")
        self.assertIn("exact name",got["needs"][0])
        plan=self.ask(product="Audi Q0",product_source="https://www.audi.in/")
        self.assertEqual(plan["state"],"PLAN")
        self.assertIn("2 formats for 2 films. I pick them from what was found and tell you why. Say so now if you want to pick yourself.",plan["plan"])
        self.assertIn("simple 3D shapes with the name on it, not an exact copy",str(plan["plan"]))
        self.assertIn("One story for both platforms",str(self.ask(same_story=True)["plan"]))
        self.assertEqual(self.ask(same_story=None)["plan_id"],plan["plan_id"])
        self.assertFalse((self.home/"runs/job/request.json").exists())  # nothing starts before the yes
        go=self.ask(agreed=dict(plan=plan["plan_id"],words="yes go"))
        self.assertEqual(go["state"],"GO")
        self.assertEqual([n.split()[0] for n in go["needs"]],["Scout","Write"])
        req=read(self.home/"runs/job/request.json")
        self.assertEqual(req["platforms"],dict(youtube=[dict(source="fresh")],instagram=[dict(source="fresh")]))
        self.assertIn("No earlier Audi film",req["history_gap"])
        self.brief("job","Audi")
        for p in ("youtube","instagram"): self.scout("job",p,"AB")
        self.assertEqual(order.order("job")["needs"],[])
        self.advise("job")
        self.choose("job",{"yt-01":"A","ig-01":"B"})
        self.assertEqual(order.order("job"),dict(state="GO",next=["batch job"]))

    # 2. "Make 2 YouTube videos for Neuphoria like this one"
    def test_a_language_the_narrator_cannot_speak_is_said_at_the_start(self):
        with self.assertRaisesRegex(ValueError,"not Spanish.*nobody speaks"):
            self.ask(brand="Sunny",said="make 2 reels",videos=dict(instagram=2),market="Spain, Spanish")
        self.ask("quiet",brand="Sunny",said="make 2 reels",videos=dict(instagram=2),market="Spain, no words")

    def test_a_link_is_the_format(self):
        for link in ("https://youtu.be/REF1?si=x","https://www.youtube.com/watch?v=REF1&t=3s","youtube.com/shorts/REF1"):
            with self.subTest(link=link):
                name="like"+str(len(link))
                got=self.ask(name,brand="Neuphoria",said="2 like this",videos=dict(youtube=2),market="India",look="simple shapes",product="the game",references=[dict(link=link)])
                self.assertEqual(got["state"],"PLAN")
                self.assertIn("Formats come from the reference you gave.",got["plan"])
                self.assertIn("Both films follow your reference, nothing else is searched.",got["plan"])
                self.assertNotIn("You pick",str(got["plan"]))
        (self.home/"state/watched/REF1.json").unlink(missing_ok=True)
        go=self.ask(name,agreed=dict(plan=got["plan_id"],words="yes"))
        self.assertIn("Watch the reference first",go["needs"][0])
        self.seen("REF1",seconds=20)
        self.brief(name,"Neuphoria")
        self.assertEqual(order.order(name)["needs"],[])
        self.advise(name)
        self.choose(name,{"yt-01":"ref-1","yt-02":"ref-1"})
        bound=read(self.home/"runs"/name/"binding.json")
        self.assertEqual(bound["studied"]["yt-02"]["reference"][0]["engine"],"engine of REF1")
        self.assertIs(read(self.home/"runs"/name/"request.json")["format_series"],True)

    def test_a_reel_can_lead_a_youtube_film(self):
        self.seen("REEL",seconds=20)
        self.yes(brand="B",said="s",videos=dict(youtube=1),market="m",look="l",product="p",references=[dict(link="https://www.instagram.com/some.maker/reel/REEL/?igsh=1")])
        self.brief("job","B"); self.advise("job")
        self.choose("job",{"yt-01":"ref-1"})

    def test_a_style_by_name(self):
        self.card()
        base=dict(brand="B",said="s",videos=dict(youtube=2),market="m",look="l",product="p")
        got=self.ask("a",**base,references=[dict(style="how x becomes y style")])  # one we watched
        self.assertIn("watch?v=Ya",str(got["plan"]))
        got=self.ask("b",**base,references=[dict(style="cozy night vibe")],formats_from="fresh")
        self.assertEqual(self.fields(got),{"references":["find","link","describe"]})
        for means in ("find","link","describe"):
            self.assertEqual(self.ask("b",references=[dict(style="cozy night vibe",means=means)])["state"],"NEED")
        self.yes("b",references=[dict(style="cozy night vibe",means="slow, dark blue, one lamp")])
        self.assertEqual({s["style"] for s in read(self.home/"runs/b/request.json")["platforms"]["youtube"]},{"cozy night vibe"})

    # 3. The first run on a colleague's computer
    def test_first_run_starts_with_the_shipped_formats(self):
        shipped=read(ROOT/"formats/how-a-x-becomes-a-y.json")
        put(self.home/"formats/x.json",dict(shipped,seen=datetime.now().date().isoformat()))
        self.assertFalse((self.home/"state/formats").exists() or (self.home/"state/watched").exists())
        got=self.ask(brand="Neuphoria",said="make 1 short",videos=dict(youtube=1),market="India",look="l",product="p")
        self.assertIn("How a X becomes a Y (4 clips watched, checked today)",str(got["have"]))
        self.assertIn("known",self.fields(got)["formats_from"])
        self.yes(formats_from="known")
        self.brief("job","Neuphoria"); self.advise("job")
        self.choose("job",{"yt-01":"how-a-x-becomes-a-y","seconds":50})
        for doc in shipped["watched"].values():  # the makers' own words never ship
            self.assertTrue(all(set(s)=={"start","end","picture"} for s in doc["scenes"]))

    def test_an_old_or_other_platform_format_is_not_advised(self):
        self.card(days=60)
        base=dict(said="s",market="m",look="l",product="p")
        got=self.ask(brand="B",videos=dict(youtube=1),**base)
        self.assertIn("may be tired",str(got["have"]))
        self.assertEqual(self.fields(got)["formats_from"][0],"fresh")
        plan=self.ask("mix",brand="B",videos=dict(youtube=1,instagram=1),formats_from="known",**base)
        self.assertIn("Instagram Reels has no watched format yet, so it gets a fresh scout.",plan["plan"])

    def test_everything_open_is_asked_in_one_go_and_the_end_card_is_the_persons_choice(self):
        got=self.ask("one",brand="Newbrand",said="make videos",end_card=None)
        self.assertEqual(set(self.fields(got)),{"videos","product","market","formats_from","end_card"})  # one round, not one question after another
        self.assertIn("in one go",got["then"])
        got=self.ask("one",videos=dict(any=12),product="p",market="m",formats_from="fresh")
        self.assertEqual(self.fields(got),{"videos":[dict(youtube=12),dict(instagram=12),dict(youtube=6,instagram=6)],"end_card":["no","yes"]})  # 12 films: the number of formats is not a question
        plan=self.ask("one",videos=dict(instagram=12),end_card="yes")
        self.assertEqual(plan["state"],"PLAN"); self.assertIn("two second card",str(plan["plan"])); self.assertNotIn("No end card",str(plan["plan"]))
        self.ask("one",agreed=dict(plan=plan["plan_id"],words="yes"))
        self.assertEqual(read(self.home/"runs/one/request.json")["order"].get("end_card"),"yes")
        got=self.ask("slow",brand="B3",said="s",videos=dict(youtube=2),market="m",product="p",formats_from="fresh",scripts="wait",end_card=None)
        self.assertNotEqual(got["state"],"ASK",got)  # the step by step way has no card, so it does not ask for one
        got=self.ask("dec",brand="B4",said="make videos, you decide",decide="you decide",decide_covers=["all"],end_card=None)  # nothing named: each answer is taken in turn, resting on the ones before
        self.assertNotEqual(got["state"],"ASK",got)  # "you decide" leaves no question open, the end card included
        plan=self.ask("two",brand="B2",said="s",videos=dict(youtube=2),market="m",product="p",formats_from="fresh")
        self.assertIn("No end card",str(plan["plan"])); self.assertNotIn("end_card",str(read(self.home/"runs/two/order.json").get("agreed","")))

    def test_a_format_nobody_saw_working_for_two_months_is_taken_out(self):
        self.card(days=45); self.card(name="Old Trick Z", days=75)
        got=self.ask(brand="B",said="s",videos=dict(youtube=2),market="m",look="l",product="p")
        self.assertIn("may be tired",str(got["have"]))  # 45 days: still offered, with the warning
        self.assertIn("Taken out",str(got["have"])); self.assertIn("Old Trick Z",[x for x in got["have"] if "Taken out" in x][0])
        offered=str([q for q in got["questions"] if q["field"]=="formats_from"][0]["options"])
        self.assertIn("How a X becomes a Y",offered); self.assertNotIn("Old Trick Z",offered)  # 75 days: not offered any more, a fresh scout brings it back

    # 4. "Fresh scout, make 100 videos for Neuphoria"
    def hundred(self,name="big"):
        fields=self.fields(self.ask(name,brand="Neuphoria",said="fresh scout, make 100 videos",videos=dict(any=100),market="India",look="l",product="p",formats_from="fresh"))
        self.assertEqual(set(fields),{"videos"})  # how many formats is never asked: the owner's rule sets it (ten for a hundred films) and the plan shows it
        go=self.yes(name,videos=dict(youtube=100),formats=10)
        self.assertIn("order big",go["next"][0])
        self.brief(name,"Neuphoria")
        self.scout(name,"youtube","ABCDEFGHIJKL")
        self.assertEqual(self.go_on(name)["state"],"WAIT")
        evidence=self.advise(name)
        self.assertEqual(self.go_on(name)["state"],"DONE")
        got=order.order(name)
        self.assertEqual((got["state"],len(got["formats"])),("PICK",12))
        self.assertEqual(sum(got["suggested_split"]["youtube"]),100)
        return evidence

    def picks(self,evidence,counts,name="big",**extra):
        rows=[dict(platform="youtube",source="fresh",format=c,videos=n,**extra.get(c,{})) for c,n in counts.items()]
        put(self.home/"runs"/name/"formats.json",dict(evidence_id=evidence,words="these ten",picks=rows))

    def test_a_hundred_become_parts_that_cannot_stop_each_other(self):
        evidence=self.hundred()
        self.picks(evidence,{c:10 for c in "ABCDEFGHI"})
        with self.assertRaisesRegex(ValueError,"plan says 10 formats, formats.json has 9"):
            order.order("big")
        self.assertFalse((self.home/"runs/big/parts.json").exists())
        counts={**{c:10 for c in "ABCDEFGHI"},"J":10}
        self.picks(evidence,counts)
        put(self.home/"runs/big/batch.json",dict(art_style="anime",way="pictures",look="anime",cost_yes="yes",spend_limit_usd=60)); put(self.home/"runs/big/brief-more.json",dict(only_here=[dict(what="x")]))
        got=order.order("big"); self.assertTrue((self.home/"runs/big-f01/brief-more.json").is_file(),"what only this brand has goes with its brief")
        self.assertEqual([(p["run"],p["films"],p["state"]) for p in got["parts"]][0],("big-f01",10,"not started"))
        put(self.home/"runs/big-f03/batch.json",dict(read(self.home/"runs/big-f03/batch.json"),grade="plain")); put(self.home/"runs/big/batch.json",dict(read(self.home/"runs/big/batch.json"),look="oil paint",voice="v2"))
        order.order("big"); late=[read(self.home/"runs"/f"big-f{i:02}"/"batch.json") for i in (3,10)]
        self.assertEqual([(x["look"],x["voice"],x.get("grade")) for x in late],[("oil paint","v2","plain"),("oil paint","v2",None)])  # a look and a voice settled late reach the parts, what one part was given stays
        self.assertEqual([read(self.home/"runs"/p["run"]/"batch.json")["spend_limit_usd"] for p in got["parts"]],[6.0]*10)  # the agreed 60 is for the whole order: ten films of a hundred may spend 6
        self.assertEqual(sum(p["films"] for p in got["parts"]),100)
        self.choose("big-f01",{f"yt-{i:02}":"A" for i in range(1,11)})
        put(self.home/"runs/big-f01/.work/checkpoint.json",dict(state="WAIT",needs={"HOLD stuck":[]}))
        put(self.home/"runs/big-f01/.work/selected.json",{"yt-01":dict(pitch="A bear buys a boat")})
        first=read(self.home/"runs/big-f01/request.json")
        got=order.order("big")
        self.assertEqual(got["parts"][0]["state"],"ready for its films")  # its formats are set: the batch makes its films and asks nobody
        rest=[f"advance big-f{i:02}" for i in range(2,11)]; self.assertEqual(got["next"],["batch big-f01",*rest],"every part that is free, to run side by side")
        put(self.home/"runs/big-f01/batch/state.json",dict(films={f"yt-{i:02}":dict(state="done" if i<10 else "short") for i in range(1,11)}))
        got=order.order("big")
        self.assertEqual((got["parts"][0]["made"],got["parts"][0]["state"],got["next"]),(9,"short, the report says why",rest))  # a film that gave up does not hold the other parts back, its part comes again at the end
        put(self.home/"runs/big-f01/batch/state.json",dict(films={f"yt-{i:02}":dict(state="done") for i in range(1,11)}))
        got=order.order("big")
        self.assertEqual((got["parts"][0]["made"],got["parts"][0]["state"],got["next"]),(10,"done",rest))
        self.assertIn("a bear buys a boat",(self.home/"runs/big-f02/used-ideas.md").read_text(encoding="utf-8"))
        self.choose("big-f02",{f"yt-{i:02}":"B" for i in range(1,11)})  # the next format goes on while the first waits
        self.assertEqual(read(self.home/"runs/big-f01/request.json"),first)
        import choices_auto  # a part has one format, chosen with the plan: the skill writes its choices itself, and they pass the same checks as typed ones
        shorts.inspect_step(NS(action="scout",slot=None),core.Run("big-f03"))
        part=core.Run("big-f03")
        self.assertEqual(choices_auto.write(part,digest(scout.collect(part)),scout.recommend(part)),10)
        # how the watched clips speak reaches the writers, never a narrator for everybody
        for row in part.load("choices.json")["slots"].values(): self.assertIn(row["voice"],[f["proposed"]["voice"] for p in scout.collect(part).values() for s in p.values() for f in s["formats"].values()])
        part=core.Run("big-f03"); seen=scout.collect(part)
        made=[scout.direction(part,key,seen) for key in part.slots]
        self.assertEqual({m["direction"]["by"] for m in made},{"delegated"})
        self.assertGreater(len({tuple(m["direction"]["facts"]) for m in made}),1)  # the true facts are shared out, so the films differ
        self.picks(evidence,counts,C=dict(skip="leave this one"))
        got=order.order("big")
        self.assertEqual(got["parts"][2]["state"],"left out")
        self.assertIn("no format yet: 10 YouTube Shorts",got["tell"])
        with self.assertRaisesRegex(ValueError,"left this format out"):
            self.choose("big-f03",{f"yt-{i:02}":"C" for i in range(1,11)})
        self.picks(evidence,{**counts,"K":10},C=dict(skip="leave this one"))  # a new format takes their place
        got=order.order("big")
        self.assertEqual(got["state"],"PARTS")
        self.assertEqual(sum(p["films"] for p in got["parts"] if p["state"]!="left out"),100)

    def test_more_formats_can_join_a_started_order(self):
        evidence=self.hundred()
        self.picks(evidence,{c:10 for c in "ABCDEFGHIJ"})
        order.order("big")
        with self.assertRaisesRegex(ValueError,"cannot change"):
            self.yes("big",market="Japan")
        got=self.yes("big",market="India",videos=dict(youtube=130),formats=11,agreed=None)
        self.assertEqual((got["state"],[f["format"] for f in got["formats"]],got["films_left"],len(got["parts"])),("PICK",["K","L"],dict(youtube=30),10))
        self.assertEqual(got["formats"][0]["note"],"not chosen last time")
        self.assertEqual(self.go_on("big")["state"],"DONE")  # the main run follows the new yes
        self.picks(evidence,{**{c:10 for c in "ABCDEFGHIJ"},"K":30})
        got=order.order("big")
        self.assertEqual([p["run"] for p in got["parts"]][-2:],["big-f11a","big-f11b"])
        self.assertEqual(sum(p["films"] for p in got["parts"]),130)
        self.picks(evidence,{**{c:10 for c in "ABCDEFGHIJ"},"K":30,"L":10})
        self.yes("big",videos=dict(youtube=140),formats=12,agreed=None)
        got=self.yes("big",videos=dict(youtube=150),formats=13,agreed=None)
        self.assertIn("None is left from the last scout",got["ways"][0])
        self.scout("big","youtube","MN")
        needs=str(self.go_on("big")["needs"])  # the documented way: no false stop, and the code to write
        now=digest(read(self.home/"runs/big/observations.json"))
        self.assertNotIn("Observations changed",needs)
        self.assertIn("Write recommendations.json again for all formats, with evidence_id "+now,needs)
        got=order.order("big")
        self.assertEqual((got["state"],len(got["parts"])),("NEED",13))  # half done, progress stays visible
        self.assertEqual(self.advise("big"),now)
        got=order.order("big")
        self.assertEqual([f["format"] for f in got["formats"]],["M","N"])
        self.picks(evidence,{**{c:10 for c in "ABCDEFGHIJ"},"K":30,"L":10,"M":10})
        with self.assertRaisesRegex(ValueError,"set evidence_id to "+now):
            order.order("big")
        self.picks(now,{**{c:10 for c in "ABCDEFGHIJ"},"K":30,"L":10,"M":10})
        self.assertEqual(sum(p["films"] for p in order.order("big")["parts"]),150)

    def test_films_move_between_formats(self):
        evidence=self.hundred()
        counts={c:10 for c in "ABCDEFGHIJ"}
        self.picks(evidence,counts); order.order("big")
        self.picks(evidence,{**counts,"A":20},B=dict(skip="drop it, give them to the first"))
        got=order.order("big")
        self.assertEqual((got["state"],got["parts"][0]["films"],got["parts"][1]["state"]),("PARTS",20,"left out"))
        self.choose("big-f01",{f"yt-{i:02}":"A" for i in range(1,21)})
        self.picks(evidence,{**counts,"A":25,"C":5},B=dict(skip="drop it"))  # the first has begun, the third not yet
        got=order.order("big")
        self.assertEqual([(p["run"],p["films"]) for p in got["parts"]][:4],[("big-f01",20),("big-f01b",5),("big-f02",10),("big-f03",5)])
        self.choose("big-f01b",{f"yt-{i:02}":"A" for i in range(1,6)})
        self.choose("big-f03",{f"yt-{i:02}":"C" for i in range(1,6)})
        self.picks(evidence,{**counts,"A":5},B=dict(skip="drop it"))
        with self.assertRaisesRegex(ValueError,"already started with 25 films"):
            order.order("big")

    def test_added_films_after_a_drop_are_counted_right(self):
        evidence=self.hundred()
        counts={c:10 for c in "ABCDEFGHIJ"}
        self.picks(evidence,counts); order.order("big")
        self.picks(evidence,counts,B=dict(skip="no")); order.order("big")
        got=self.yes("big",videos=dict(youtube=90),formats=9,agreed=None)
        self.assertEqual(got["state"],"PARTS")
        got=self.yes("big",videos=dict(youtube=100),formats=10,agreed=None)
        self.assertEqual((got["state"],got["films_left"],got["suggested_split"]),("PICK",dict(youtube=10),dict(youtube=[10])))

    def test_the_person_says_how_many_from_each(self):
        base=dict(brand="B",said="1 like this and 3 new",market="m",look="l",product="p",formats_from="reference+fresh",references=[dict(link="https://youtu.be/R1")])
        self.assertIn("YouTube Shorts: 2 from the reference you gave and 2 from a fresh scout.",self.ask("a",videos=dict(youtube=4),**base)["plan"])
        got=self.ask("a",split=dict(reference=1,fresh=3))
        self.assertIn("YouTube Shorts: 1 from the reference you gave and 3 from a fresh scout.",got["plan"])
        self.assertIn("3 formats for 4 films",str(got["plan"]))  # a few films are a test: each tries another way of telling
        self.yes("a")
        self.assertEqual([s["source"] for s in read(self.home/"runs/a/request.json")["platforms"]["youtube"]],["reference","fresh","fresh","fresh"])
        self.ask("b",videos=dict(youtube=2,instagram=2),split=dict(youtube=dict(reference=1,fresh=1),instagram=dict(fresh=2)),**base)
        for bad,words in ((dict(reference=1,fresh=1),"share out the 4 films"),(dict(campaign=4),"between reference and fresh")):
            with self.assertRaisesRegex(ValueError,words):
                self.ask("a",split=bad)

    def go_on(self,name):
        return shorts.run_command(NS(action="advance",run=name,media=False,slot=None,ticket=None,lens=None),core.Run(name))

    def results(self,name):
        put(self.home/"runs"/name/"campaign.json",dict(brand="N",campaign="autumn",platforms=dict(youtube={"OLD":dict(source="own",cohort="c",result="r",
            limit="l",hook="h",progression="p",payoff="e",voice="v",settled=True,seconds=[20])})))

    def test_past_results_and_a_scout_in_one_large_order(self):
        go=self.yes("mix",brand="N",said="s",videos=dict(youtube=14),market="m",look="l",product="p",formats_from="fresh+campaign",formats=3,results=dict(youtube="a list"))
        self.assertIn("Past results are part of this plan",str(go["needs"]))
        self.brief("mix","N"); self.scout("mix","youtube","AB"); self.results("mix")
        self.assertEqual(order.order("mix")["needs"],[])
        self.advise("mix")
        got=order.order("mix")
        self.assertEqual({(f["source"],f["format"]) for f in got["formats"]},{("fresh","A"),("fresh","B"),("campaign","OLD")})
        put(self.home/"runs/mix/formats.json",dict(evidence_id=self.advise("mix"),words="all three",picks=[dict(platform="youtube",source=s,format=f,videos=n)
            for s,f,n in (("fresh","A",5),("campaign","OLD",4),("fresh","B",5))]))
        self.assertEqual(len(order.order("mix")["parts"]),3)
        self.choose("mix-f02",{f"yt-{i:02}":"OLD" for i in range(1,5)})
        self.choose("mix-f03",{f"yt-{i:02}":"B" for i in range(1,6)})
        self.assertEqual(read(self.home/"runs/mix-f02/request.json")["campaign_only"],"all three")

    def test_a_small_mix(self):
        self.yes("mix",brand="N",said="s",videos=dict(youtube=2),market="m",look="l",product="p",formats_from="fresh+campaign",results=dict(youtube="a list"))
        self.brief("mix","N"); self.scout("mix","youtube","A"); self.results("mix")
        order.order("mix"); self.advise("mix")
        self.choose("mix",{"yt-01":"A","yt-02":"OLD"})

    def test_too_few_good_formats_is_said_aloud(self):
        self.yes("few",brand="N",said="s",videos=dict(youtube=40),market="m",look="l",product="p",formats_from="fresh",formats=8)
        self.brief("few","N"); self.scout("few","youtube","ABC"); self.advise("few")
        self.assertIn("3 good formats to choose from, 8 wanted",str(order.order("few")["short"]))

    # The person's word holds
    def test_the_run_keeps_to_the_yes(self):
        base=dict(brand="B",said="s",videos=dict(youtube=2),market="m",look="l",product="p",formats_from="fresh",formats=2)
        plan=self.ask(**base)
        self.assertEqual(self.ask(agreed=dict(plan="old",words="yes"))["state"],"PLAN")
        self.assertEqual(self.ask(agreed=dict(plan=plan["plan_id"],words=""))["state"],"PLAN")
        self.ask(agreed=dict(plan=plan["plan_id"],words="yes"))
        self.brief("job","B"); self.scout("job","youtube","AB"); self.advise("job")
        with self.assertRaisesRegex(ValueError,"agreed to 2 formats, choices.json uses 1"):
            self.choose("job",{"yt-01":"A","yt-02":"A"})
        path=self.home/"runs/job/request.json"
        good=read(path)
        put(path,dict(good,platforms=dict(youtube=["fresh"])))
        with self.assertRaisesRegex(ValueError,"changed after the yes"):
            self.choose("job",{"yt-01":"A"})
        put(path,good)
        self.assertEqual(self.ask(formats=1)["state"],"PLAN")  # a changed mind is a new plan, not an error
        with self.assertRaisesRegex(ValueError,"changed after the yes"):
            self.choose("job",{"yt-01":"A","yt-02":"A"})
        self.yes()
        self.choose("job",{"yt-01":"A","yt-02":"A"})
        with self.assertRaisesRegex(ValueError,"already started"):
            self.ask(videos=dict(youtube=3))

    def test_a_run_without_an_order_does_not_start(self):
        for action in ("scout","advance"):
            got=self.call(action)
        self.assertIn("Start with the order",str(got["needs"]))

    def test_an_agreed_plan_does_not_drift(self):
        self.yes(brand="B",said="s",videos=dict(youtube=3),market="m",look="l",product="p",formats_from="fresh")
        self.brief("job","B"); self.scout("job","youtube","ABC")
        before=order.order("job")
        self.card(); self.card(name="Later Z")
        self.assertEqual(order.order("job"),before)
        self.assertEqual(read(self.home/"runs/job/request.json")["order"]["plan"],before and read(self.home/"runs/job/.work/agreed.json")["plan"])

    def test_you_decide_takes_every_recommendation(self):
        go=self.ask(brand="B",said="you decide",decide="you decide everything",decide_covers=["all"],videos=dict(any=100),product="Thing 2")
        self.assertEqual(go["state"],"GO")
        self.assertIn("100 films for B: 100 YouTube Shorts.",go["plan"])
        self.assertIn("10 formats for 100 films. I pick them and tell you why.",go["plan"])
        self.assertNotIn("Saying yes",str(go["plan"]))
        self.assertIn("without waiting",go["tell"])
        self.assertEqual(read(self.home/"runs/job/request.json")["delegate_picks"],"you decide everything")

    def test_every_choice_that_is_offered_works(self):
        """No option may lead to an error of its own, whatever the count, the platforms and what is on the shelf."""
        import itertools, shutil
        n=0
        for shelf,videos,refs in itertools.product((0,1,2),(dict(youtube=1),dict(youtube=2),dict(youtube=1,instagram=1),dict(youtube=5),dict(youtube=9,instagram=1),
                dict(youtube=11),dict(youtube=50,instagram=50),dict(any=1),dict(any=7),dict(any=100),{}),(0,1,2)):
            if shelf: self.card()
            if shelf>1: self.card(name="Tiny Q",platform="instagram")
            todo=[dict(brand="B",said="s",videos=videos,product="p",market="m",look="l",references=[dict(link="https://youtu.be/R"+str(i)) for i in range(refs)])]
            while todo:
                row=todo.pop()
                n+=1
                try:
                    shutil.rmtree(self.home/"runs/t",ignore_errors=True)
                    got=self.ask("t",**row)
                except ValueError as error:
                    self.fail(f"shelf {shelf} {row}: {error}")
                if got["state"]=="ASK":
                    self.fields(got)
                    qs=got["questions"]  # everything is asked in one go, so every set of answers given together must work
                    todo+=[dict(row,**{q["field"]:x["value"] for q,x in zip(qs,pick)}) for pick in itertools.product(*[q["options"] for q in qs])]
                    continue
                if got["state"]=="NEED" and "where their results are" in str(got["needs"]):
                    todo.append(dict(row,results=dict(youtube="@me"))); continue
                self.assertEqual(got["state"],"PLAN",(row,got))
                go=self.ask("t",agreed=dict(plan=got["plan_id"],words="yes"))
                self.assertEqual(go["state"],"GO",(row,go))
        self.assertGreater(n,200)

    def test_a_computer_that_cannot_make_films_says_so_first(self):
        base=dict(brand="B",said="s",videos=dict(youtube=1),market="m",look="l",product="p",formats_from="fresh+campaign",results=dict(youtube="a list"))
        with patch.object(wishes,"lacking",lambda:["a","b"]):
            plan=str(self.ask(**base)["plan"])
        self.assertIn("needs a one-time setup, small and free. Saying yes to this plan lets me do it for you",plan)
        with patch.object(wishes,"lacking",lambda:["react","Renderer not set up. See renderer/README.md"]):
            plan=str(order.order("job")["plan"])
        self.assertIn("one-time setup, free, up to 3 GB",plan)
        self.assertNotIn("missing",plan)

    # What the first real try showed
    def test_every_format_choice_says_what_it_is(self):
        self.card()
        got=self.ask(brand="N",said="s",videos=dict(youtube=5,instagram=5),market="m",look="l",product="p")
        labels=[x["label"] for q in got["questions"] if q["field"]=="formats_from" for x in q["options"]]
        self.assertIn("Watched formats and a fresh scout",labels)
        self.assertNotIn("Both",labels)

    def test_a_format_that_is_already_set_is_not_offered_as_a_pick(self):
        self.card()
        base=dict(brand="N",said="s",market="m",look="l",product="p")
        plan=str(self.ask("a",videos=dict(youtube=5,instagram=5),formats_from="known+fresh",formats=3,**base)["plan"])
        self.assertIn("3 formats for 10 films. How a X becomes a Y is already set. I pick the other 2 from",plan)
        plan=str(self.ask("b",videos=dict(youtube=2),formats_from="known",formats=1,**base)["plan"])
        self.assertIn("1 format for 2 films. How a X becomes a Y is already set.",plan)
        self.assertNotIn("You pick",plan)
        self.card(name="Tiny Q")
        self.assertIn("I pick them from what was found",str(self.ask("c",videos=dict(youtube=4),formats_from="known",formats=2,**base)["plan"]))
        links=[dict(link="https://youtu.be/R1"),dict(link="https://youtu.be/R2")]
        plan=str(self.ask("d",videos=dict(youtube=4),references=links,formats_from="reference+fresh",formats=3,**base)["plan"])
        self.assertIn("Your 2 references are already set. I pick the other one from",plan)

    def test_past_results_need_no_file(self):
        base=dict(brand="N",said="s",market="m",look="l",product="p",videos=dict(youtube=2,instagram=2),formats_from="fresh+campaign")
        got=self.ask("a",**base)
        self.assertEqual(got["state"],"NEED")
        self.assertIn("a channel link is enough",got["needs"][0])
        got=self.ask("a",results=dict(youtube="youtube.com/@me.x/shorts"))
        self.assertIn("Past results: the public view counts of https://www.youtube.com/@me.x.",got["plan"])
        self.assertIn("Instagram Reels has no past results, so nothing there is based on them.",got["plan"])
        go=self.yes("a")
        self.assertIn("channel_results.py https://www.youtube.com/@me.x",str(go["needs"]))
        self.assertIn('campaign "a"',str(go["needs"]))
        rows=read(self.home/"runs/a/request.json")["platforms"]
        self.assertEqual([[s["source"] for s in rows[p]] for p in ("youtube","instagram")],[["fresh","campaign"],["fresh","fresh"]])
        got=self.ask("b",**dict(base,results=dict(instagram="Title one, 900 views")))
        self.assertIn("Past results: the Instagram Reels numbers you gave.",got["plan"])
        for bad,words in ((dict(results="x"),"where the numbers"),(dict(results=dict(youtube="https://vimeo.com/x")),"Not a YouTube channel"),
                (dict(results=dict(youtube="9 views"),formats_from="fresh"),"leaves past results out"),(dict(scripts="maybe"),"scripts is show")):
            with self.subTest(bad=bad),self.assertRaisesRegex(ValueError,words):
                self.ask("c",**dict(base,**bad))

    def test_results_of_an_earlier_job_are_used_without_asking(self):
        base=dict(brand="N",said="s",market="m",look="l",product="p",formats_from="fresh+campaign")
        self.brief("old","N"); self.results("old")
        got=self.ask("new",videos=dict(youtube=2,instagram=2),**base)
        self.assertIn("what the job old already holds",str(got["plan"]))
        go=self.yes("new")
        self.assertNotIn("Past results",str(go["needs"]))
        self.assertEqual(read(self.home/"runs/new/request.json")["campaign"],"autumn")
        self.assertEqual([s["source"] for s in read(self.home/"runs/new/request.json")["platforms"]["instagram"]],["fresh","fresh"])

    def test_the_person_can_approve_every_script(self):
        base=dict(brand="B",said="s",videos=dict(youtube=1),market="m",look="l",product="p",formats_from="fresh")
        self.assertIn("A 12 year old test reader and a fact checker read every script, not you",str(self.ask("a",**base)["plan"]))
        self.assertIn("I wait for your yes on each one",str(self.ask("a",scripts="wait")["plan"]))
        self.yes("a")
        self.assertEqual(read(self.home/"runs/a/request.json")["order"]["scripts"],"wait")
        folder=self.home/"runs/a/yt-01"; needs=[]
        w=NS(run=NS(req=read(self.home/"runs/a/request.json"),folder=lambda key:folder),need=lambda *x:needs.append(x))
        import advance
        self.assertFalse(advance.agreed(w,"yt-01","story1"))
        self.assertIn('"script": "story1"',needs[0][0])
        put(folder/"script-yes.json",dict(script="story1",words=""))
        self.assertFalse(advance.agreed(w,"yt-01","story1"))
        put(folder/"script-yes.json",dict(script="story1",words="yes good"))
        self.assertTrue(advance.agreed(w,"yt-01","story1"))
        self.assertFalse(advance.agreed(w,"yt-01","story2"))  # a changed script needs a new yes
        w.run.req["order"]["scripts"]="show"
        self.assertTrue(advance.agreed(w,"yt-01","story2"))

    def test_plain_errors(self):
        for bad,words in ((dict(video=1),"does not know: video"),(dict(videos=dict(facebook=1)),"count per platform"),(dict(videos=dict(youtube=0)),"count per platform"),
                (dict(stop="publish"),"stop is"),(dict(references=[dict(link="https://www.youtube.com/@maker")]),"does not open one video"),
                (dict(references=[dict(link="https://vimeo.com/1")]),"Not a YouTube"),(dict(videos=dict(youtube=2),formats=9,formats_from="fresh"),"can hold 1 to 2 formats"),
                (dict(videos=dict(youtube=2,instagram=1),formats_from="fresh",same_story=True),"equal counts")):
            with self.subTest(bad=bad),self.assertRaisesRegex(ValueError,words):
                self.ask("bad"+str(len(str(bad))),**dict(dict(brand="B",said="s",market="m",look="l",product="p"),**bad))


class Links(unittest.TestCase):
    def test_a_channel(self):
        for link in ("@me.x","https://www.youtube.com/@me.x/shorts?a=1","youtube.com/@me.x","m.youtube.com/@me.x/"):
            self.assertEqual(links.channel(link),"https://www.youtube.com/@me.x")
        self.assertEqual(links.channel("https://www.youtube.com/channel/UC_1-a/videos"),"https://www.youtube.com/channel/UC_1-a")
        for link in ("https://www.youtube.com/shorts/ab1","https://notyoutube.com/@a","file:///@a","",None):
            with self.subTest(link=link),self.assertRaises(ValueError):
                links.channel(link)

    def test_every_normal_link(self):
        for link,want in {"https://www.youtube.com/shorts/ab-_1":"ab-_1","https://m.youtube.com/watch?app=desktop&v=ab1&t=9s":"ab1","youtu.be/ab1?si=q":"ab1",
                "https://www.youtube.com/live/ab1?x=1":"ab1","https://www.instagram.com/p/Ab_1/":"Ab_1","https://instagram.com/maker.x/reel/Ab1/?igsh=2":"Ab1",
                "https://www.tiktok.com/@me.x/video/123?lang=en":"123"}.items():
            self.assertEqual(links.video(link)[1],want)
        for link in ("https://www.youtube.com/results?search_query=x","https://www.youtube.com/playlist?list=1","https://vm.tiktok.com/Zx1/","https://www.instagram.com/maker/",
                "https://notyoutube.com/shorts/a","hello","",None,"file:///youtube.com/shorts/a"):
            with self.subTest(link=link),self.assertRaises(ValueError):
                links.video(link)


if __name__=="__main__": unittest.main()
