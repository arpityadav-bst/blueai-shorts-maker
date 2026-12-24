"""How many formats an order gets, and how they are shared out."""
import support
from support import *


class Formats(Base):
    def setUp(self):
        super().setUp(); self.home = self.d.parents[1]

    def test_a_format_carries_about_ten_films_and_ten_formats_is_the_most(self):
        h=dict(ready=[])
        got={n:wishes.suggested(dict(videos=dict(instagram=n)),h) for n in (1,3,5,10,29,30,50,60,100,200)}
        self.assertEqual(got,{1:1,3:3,5:3,10:3,29:3,30:4,50:5,60:6,100:10,200:10})

    def test_two_places_share_the_agreed_formats_and_too_few_good_ones_never_stop_the_run(self):
        """24 Dec, second audit: 5 Shorts and 5 Reels left to the skill used 6 formats where 3 were agreed, and a scout with 2 good ones for 3 stopped the run in the middle."""
        import choices_auto
        a, b = ("youtube", "fresh"), ("instagram", "fresh")
        self.assertEqual(choices_auto.shared(3, {a: 5, b: 5}, {a: 4, b: 4}), {a: 2, b: 1}); self.assertEqual(choices_auto.shared(3, {a: 10}, {a: 2}), {a: 2}); self.assertEqual(choices_auto.shared(1, {a: 1, b: 1}, {a: 3, b: 3}), {a: 1, b: 1})
        run = NS(req=dict(order=dict(plan="p")), slots={f"ig-0{i}": dict(platform="instagram", source="fresh") for i in (1, 2, 3)}, root=self.home / "runs/kept")
        put(run.root / ".work/agreed.json", dict(order=dict(formats=3)))
        def used(*codes): run.load = lambda name: dict(slots={k: dict(fresh=c) for k, c in zip(run.slots, codes)}); return order.kept(run, dict(platforms=dict(instagram=dict(fresh=[dict(format=x) for x in good]))))
        good = "AB"; used("A", "B", "A")
        with self.assertRaisesRegex(ValueError, "agreed to 3 formats, choices.json uses 1"): used("A", "A", "A")
        good = "ABC"
        with self.assertRaisesRegex(ValueError, "uses 2"): used("A", "B", "A")

    def test_a_place_without_a_layout_is_refused_at_the_start(self):
        with self.assertRaisesRegex(ValueError, "posted on TikTok by hand"): wishes.tidy(dict(brand="Sunny", said="make 2 tiktoks", videos=dict(tiktok=2)), dict(ready=[]))


if __name__ == "__main__":
    unittest.main()
