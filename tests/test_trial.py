"""The trial: which format can tell the best story for this brand."""
import test_order as T  # its helpers, never its class by name: its tests would all run here once more
from support import *
import batch_past


class Trial(Base):
    def setUp(self):
        super().setUp(); p=patch.object(order,"REQUIRED",True); p.start(); self.addCleanup(p.stop); self.home=self.d.parents[1]
        p=patch.object(batch_past,"fresh",lambda: None); p.start(); self.addCleanup(p.stop)  # no test reaches for the team's list

    advise, ask, brief, scout, seen, yes = T.Order.advise, T.Order.ask, T.Order.brief, T.Order.scout, T.Order.seen, T.Order.yes

    def test_the_best_story_of_this_brand_decides_the_formats(self):
        """24 Dec, the owner: how do we come from research to formats? By ideas for this brand in each of them, compared by somebody who wrote none."""
        import trial, choices_auto, batch, batch_story
        self.ask(brand="B",said="s",videos=dict(instagram=6),market="m",look="l",product="p",formats_from="fresh",formats=2,decide="you decide",decide_covers=["all"]); self.brief("job","B")
        self.scout("job","instagram","ABC"); self.advise("job"); (self.home/"runs/job/trial.json").unlink()
        run=core.Run("job"); advice=scout.recommend(run); self.assertTrue(trial.needed(run,advice))
        fact=next(iter(self.b["facts"])); asked=[]
        class Desk:
            def ask(self,role,who,prompt,need,**how):
                if role=="meaning": return dict(reminds="nothing",unkind="no")
                asked.append((role,who,prompt)); code=who[-1]
                if role=="ideas": return dict(ideas=[dict(id="1",title="Story "+code,subject="s",fact=fact,turn="t",**{k:"two words" for k in batch_story.FORM if k not in ("subject","turn","fact")}),dict(id="2",title="thin")])
                return dict(ideas={f"f{n}.1":dict(send=n,comment=1,story="yes") for n in (1,2,3)},formats={f"f{n}":dict(best=f"f{n}.1",why=f"why {n}",against="x") for n in (1,2,3)},order=["f3","f1","f2"])
        (self.home/"references").mkdir(exist_ok=True); (self.home/"references/taste.md").write_text("Warm.",encoding="utf-8")
        with patch.object(core,"HOME",self.home),patch.object(batch,"HOME",self.home): got=trial.trial(run,Desk())
        self.assertEqual([r["format"] for r in got["platforms"]["instagram"]],["C","A","B"]); self.assertEqual([a[0] for a in asked].count("ideas"),3)
        last=asked[-1][2]; self.assertTrue("found_in" in last and "9 views" in last and "Story A" in last,"the ideas and how strongly each format works are looked at together")
        run=core.Run("job"); self.assertFalse((run.root/".work/trial-ideas.json").exists()); two=dict(advice,recommendation_id="x",platforms=dict(advice["platforms"],youtube=dict(reference=advice["platforms"]["instagram"]["fresh"][:1])))
        self.assertEqual(trial.rows(two)["youtube"],[]); self.assertFalse(trial.needed(run,advice)); self.assertEqual([r["format"] for r in trial.ranked(run,advice,"instagram","fresh",advice["platforms"]["instagram"]["fresh"])],["C","A","B"])
        choices_auto.write(run,digest(scout.collect(run)),advice); made=read(self.home/"runs/job/choices.json")["slots"]
        self.assertEqual({r["fresh"] for r in made.values()},{"C","A"}); self.assertIn("Story C",made["ig-01"]["reason"]); self.assertIn("number 2 for this brand",made["ig-02"]["departure"]); self.assertNotIn("departure",made["ig-01"])
        self.assertEqual([i["title"] for i in trial.seeds(run.root,dict(platform="instagram",name="c"))],["Story C"]); self.assertEqual([i["title"] for i in trial.seeds(run.root.parent/"job-f01",dict(platform="instagram",name="c"))],["Story C"],"a part of a large order finds them too")

    def test_what_people_choose_instead_is_searched_too(self):
        self.yes(brand="B",said="s",videos=dict(instagram=1),market="m",look="l",product="p",formats_from="fresh"); self.brief("job","B"); self.scout("job","instagram","A"); path=self.home/"runs/job/fresh.json"; had=read(path); del had["coverage"]["instagram"]["indirect"]; put(path,had)
        with self.assertRaisesRegex(ValueError,'no "indirect" area'): scout.collect(core.Run("job"))

    def test_channel_numbers(self):
        sys.path.insert(0,str(KIT/"adapters")); import channel_results
        got=channel_results.results([dict(days=d,views=v,title="t") for d,v in ((9,100),(5,300),(4,100),(1,9000))])
        self.assertEqual((got["settled"],got["too_new"],got["normal_views"],got["videos"][0]["times_normal"]),(3,1,100,3.0))
        self.assertIn("Too few",got["warning"])
        self.assertEqual(channel_results.results([])["videos"],[])
