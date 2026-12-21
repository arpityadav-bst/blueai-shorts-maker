"""Archived ballots, repeated concerns and platform layouts."""
import support
from support import *


class Optimization(Base):
    def test_archived_margins(self):
        if not (OLD.parent/"ask-log.jsonl").is_file():
            self.skipTest("Archived ballots unavailable")
        from replay_reviews import replay
        stats=replay(OLD.parent)
        self.assertEqual((len(stats["rounds"]),stats["unanimous"],stats["split"],stats["would_skip"]),(9,8,1,0))
        self.assertEqual(stats["final_specificity"],12)
        self.assertEqual(sum(stats["entries"].values()),60)

    def test_duplicate_concerns_stall_before_next_review(self):
        original=output
        def flagged(role):
            answer=original(role)
            if role in ("B1","B2","B3","C1","C2","C3"):
                answer.update(reason="Good pacing but another resort could wear that name.")
            return answer
        with patch.dict(vars(support),output=flagged):
            p,versions=self.through_votes()
        report=read(self.f/".concerns.json")
        self.assertEqual(list(report["issues"]),["specificity"])
        self.assertFalse(self.queue())
        response=dict(input_id=report["input_id"],responses={"specificity":dict(status="addressed",beat=1,fact="14",
            reason="The rain crosses a recognizable bench",evidence="Look at the etching")})
        put(self.f/"resolutions.json",response)
        self.assertIn("HOLD",str(self.call()["needs"]))
        self.assertFalse(self.queue())
        winner=read(self.f/".vote.json")["winner"]
        idx=next(i for i,b in enumerate(versions[winner]["beats"],1) if "0" in b["facts"])
        response["responses"]["specificity"].update(beat=idx,fact="0")
        put(self.f/"resolutions.json",response)
        self.assertEqual(set(self.go()["ready"]),{"opening"})
        response.update(input_id="stale")
        put(self.f/"resolutions.json",response)
        self.assertIn("HOLD",str(self.call()["needs"]))
        self.assertFalse(self.queue())

    def test_profile_union_expiry_and_tamper(self):
        self.layout()
        self.layout(820,"compact")
        self.req["ui_layouts"]={"instagram":["lab","compact"],"youtube":["missing"]}
        put(self.d/"request.json",self.req)
        shape=layouts.resolve(core.Run("sim"),"instagram")
        self.assertEqual(len(shape["blocked"]),4)
        with self.assertRaises(FileNotFoundError):
            layouts.resolve(core.Run("sim"),"youtube")
        with patch.object(layouts,"today",return_value=layouts.today()+timedelta(days=31)):
            with self.assertRaisesRegex(ValueError,"expired"):
                layouts.resolve(core.Run("sim"),"instagram")
        root=layouts.folder("instagram","lab")
        path=root/read(root/"current.json")["id"]/"profile.json"
        put(path,dict(shape,blocked=[]))
        with self.assertRaisesRegex(ValueError,"Changed profile"):
            layouts.resolve(core.Run("sim"),"instagram")

    def test_screenshot_crop(self):
        self.layout()
        root=layouts.folder("instagram","lab")
        raw=read(root/read(root/"current.json")["id"]/"measurement.json")
        raw.update(video=[-90,-160,1260,2240])
        shape=layouts.derive(raw)
        self.assertEqual(len(shape["blocked"]),7)
        self.assertAlmostEqual(shape["blocked"][0][2],90/1260)
        self.assertAlmostEqual(shape["text_safe"][0],240/1260)
        with self.assertRaisesRegex(ValueError,"overlaps"):
            layouts.derive(dict(raw,text=[0,0,800,800]))
        with self.assertRaisesRegex(ValueError,"fingerprint"):
            layouts.install(raw,self.d/"brief.json")
        self.assertFalse(layouts.plan("instagram")["clearance"])

    def test_preflight_no_old_mask_shortcut(self):
        put(self.d/"ui/instagram.json",dict(source="legacy",blocked=[[0,0,1,.1]]))
        self.assertEqual(production.ui_profile(core.Run("sim"),"instagram"),layouts.published("instagram","organic"))

    def test_direct_risk_cannot_move_to_loser(self):
        report=concerns.collect([dict(champion="A",challenger="B",judges=[
            dict(session="one",reason="Concern on both",risks=dict(A=["claim"],B=[]))])],"A",[])
        response=dict(input_id=report["input_id"],responses=dict(claim=dict(
             reason="not applicable",evidence="story",beat=1,status="other_version",losing_detail="in the other cut")))
        with self.assertRaisesRegex(ValueError,"winner"):
            concerns.validate(report,response,[{}],{})

    def test_metadata_only_refresh(self):
        self.req.update(ui_layouts={"instagram":["lab"]})
        put(self.d/"request.json",self.req)
        self.layout()
        prior=layouts.resolve(core.Run("sim"),"instagram")
        root=layouts.folder("instagram","lab")
        raw=read(root/read(root/"current.json")["id"]/"measurement.json")
        raw["revision"]="new version, same geometry"
        layouts.register(raw,layouts.derive(raw))
        self.assertEqual(prior,layouts.resolve(core.Run("sim"),"instagram"))

    def test_published_portrait_layouts(self):
        for platform,organic,ad in [("youtube",[70,200,920,1500],[48,288,888,1248]),
                                    ("instagram",[60,180,890,1600],[65,269,890,1248])]:
            def pixels(shape):
                return [round(x*n) for x,n in zip(shape["text_safe"],[1080,1920,1080,1920])]
            self.assertEqual(pixels(layouts.resolve(core.Run("sim"),platform)),organic)
            r=core.Run("sim")
            r.req["ui_layouts"]={platform:["ad"]}
            self.assertEqual(pixels(layouts.resolve(r,platform)),ad)
            r.req["ui_layouts"][platform].append("organic")
            combined=pixels(layouts.resolve(r,platform))
            self.assertEqual(combined,[max(organic[0],ad[0]),max(organic[1],ad[1]),min(organic[2],ad[2]),min(organic[3],ad[3])])

    def test_public_controls_block_right_edge_on_motion(self):
        p=finish_plan(brand.template("plan"))
        for platform in ("instagram","youtube"):
            run=core.Run("sim")
            p.update(duration_s=10,platform=platform)
            j=dict(frames=300,contacts=[],bounds=[["product",0,299,.2,.2,.65,.6],["action",0,28,.86,.22,.92,.30]])
            production.geometry(run,"ig-01",j,p)
            j["bounds"].append(["action",29,30,.86,.54,.92,.64])
            with self.assertRaisesRegex(ValueError,"intersects"):
                production.geometry(run,"ig-01",j,p)
