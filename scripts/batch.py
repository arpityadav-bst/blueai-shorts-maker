"""A whole batch of films, from locked formats to finished files, with nobody asked on the way.

  python -B -X utf8 scripts/shorts.py batch RUN [--lanes 6] [--only ig-01,yt-02]

Needs runs/RUN/brief.json and binding.json: the order, the scout and the format choice are done. Run it in the background. It can be
started again at any time and goes on where it stopped. Everything it makes is in runs/RUN/batch/, the finished films in runs/RUN/films/.

Asked for N, it delivers N. Only a broken film or a broken brand is ever replaced by the next idea (batch_judge.py). Everything else that
a reader or viewer says is mended once, the best version goes out and the report lists what was said. The voice is the free
one unless batch.json names a bought one with the user's own yes. A fault of the skill itself is written to faults.jsonl. Nothing here
changes the skill, uploads or posts, and it spends only on that voice, inside the limit the user named."""
import json, math, re, shutil, threading, time, traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
import core, batch_film as F, batch_jobs as J, batch_judge as V, batch_paint, batch_past, batch_play as P, batch_post, batch_report, batch_round, batch_story as S, batch_view, endcard, trial
from batch_jobs import Fault, yes


class Replaced(Fault):
    """This idea did not make a film that may ship. The next idea takes its place. Not a fault of the skill."""
from ledger import exclusive

HOME = Path(__file__).resolve().parents[1]
TRIES, FIXES, MENDS, LOOKS, CHUNK = 4, 2, 1, 3, 10   # ideas a film may use up, fixes per script and per film, picture rounds, scripts per reader
TOOLS = "Read,Write,Edit,Glob,Grep"
WORDS = lambda text: set(re.findall(r"[a-z]{4,}", str(text).lower()))


def cards(root):
    """One card per film: its platform, its length and how its format works, from the clips that were watched. Films of one format share a group."""
    binding, out = core.read(root / "binding.json"), {}
    for slot in binding["slots"]:
        row = core.read(root / slot / "slot.json"); d = row["direction"]
        how = [x for rows in binding.get("studied", {}).get(slot, {}).values() for x in rows][:2]
        fmt = dict(hook=d["hook"], progression=d["progression"], payoff=d["payoff"], voice=d.get("voice"), style=d.get("style"),
                   how_it_works=[{k: str(x[k])[:700] for k in ("goal", "engine", "why_a_child_follows", "best_moment", "ending", "must_not_be_dropped") if x.get(k)} | ({"rounds": x["rounds"]} if x.get("rounds") else {}) for x in how])
        group = row["platform"][:2] + "-" + core.digest(fmt)[:8]
        fmt.update(S.people(root, row["platform"], [(s, d.get(s)) for s in str(row.get("source_mode", "")).split("+")]))  # after the group's name, so a run that began before goes on
        name = "+".join(str(d[s]) for s in str(row.get("source_mode", "")).split("+") if d.get(s)) or group
        out[slot] = dict(platform=row["platform"], seconds=d["seconds"], format=fmt, group=group, name=re.sub("[^a-z0-9+]+", "-", name.lower()).strip("-"))
    return out


def near(idea, history, most=6, least=.08):
    mine = WORDS(" ".join(str(idea.get(k, "")) for k in ("title", "subject", "want", "turn", "ending")))
    scored = sorted(((len(mine & WORDS(line)) / (len(mine | WORDS(line)) or 1), line) for line in history), reverse=True)
    return [line[:220] for score, line in scored[:most] if score > least]


class Batch:
    def __init__(self, name, lanes=None, jobs=None, only=None):
        self.root = (HOME / "runs" / core.identifier(name)).resolve(); self.dir = self.root / "batch"
        for need in ("brief.json", "binding.json"):
            core.check((self.root / need).is_file(), f"runs/{name}/{need} is missing. Finish the order, the brief, the scout and the format choice first (SKILL.md)")
        self.dir.mkdir(exist_ok=True)
        F.STEPS, self.skill = self.dir / "steps.jsonl", batch_report.skill_mark()
        self.brief = core.read(self.root / "brief.json"); self.cards = cards(self.root)
        self.cfg = core.read(self.root / "batch.json") if (self.root / "batch.json").is_file() else {}
        asked = core.read(self.root / "request.json").get("order", {}) if (self.root / "request.json").is_file() else {}
        self.card = asked.get("end_card") == "yes"
        core.check(asked.get("scripts") != "wait", "This order says every script waits for the user's yes. The batch asks nobody: use the step by step way (advance), or take that wish out of the order and get a new yes")
        self.total = len(self.cards)
        if only:  # some of the films now, the others on a later call
            core.check(set(only) <= set(self.cards), f"Unknown film in --only. This run has {', '.join(self.cards)}")
            self.cards = {k: v for k, v in self.cards.items() if k in only}
        self.lanes = lanes or self.cfg.get("lanes", 6)
        self.taste = (HOME / "references/taste.md").read_text(encoding="utf-8")
        if self.brief.get("no_go"):
            self.taste += "\nThis brand also never shows: " + "; ".join(self.brief["no_go"]) + ".\n"
        self.jobs = jobs or J.Jobs(self.dir / "jobs.jsonl", self.cfg.get("models"), self.cfg.get("max_jobs", 60 * len(self.cards) + 90), self.cfg.get("effort"))
        self.lock, self.refill, self.stop, self.seen, self.paused = threading.RLock(), threading.Lock(), "", {}, False
        self.seats = threading.BoundedSemaphore(self.lanes)
        self.stages, self.firsts, self.shots = HOME / "state/stages" / re.sub("[^a-z0-9]+", "-", self.brief["brand"].lower()).strip("-"), {}, {}
        path = self.dir / "state.json"
        self.s = core.read(path) if path.is_file() else dict(started=datetime.now().isoformat(timespec="seconds"), pool={}, used=[], films={})
        for slot, c in self.cards.items():
            self.s["films"].setdefault(slot, dict(slot=slot, group=c["group"], platform=c["platform"], tries=0, state="idea", fixes=0, redo=0))
        self.mine = [f for k, f in self.s["films"].items() if k in self.cards]
        for film in self.mine:  # started again: a film that ran out of ideas gets a new set
            if film["state"] == "short":
                film.update(state="idea", tries=0)
        self.history = self.past()
        self.lang = F.tongue(self.brief)  # the narrator's language, from the brief
        import batch_rules
        batch_rules.settings(self.root, name, self.cfg, self.s, self.lang)  # the look and the voice were chosen, and match what the run was timed from
        grade = str(self.cfg.get("grade", "plain")).strip().lower().replace("-", " ")
        core.check(grade in ("", "plain", "high", "fine", "high fidelity"), f'batch.json: "grade" is "plain" or "high", not "{self.cfg.get("grade")}"')
        self.fine = grade in ("high", "fine", "high fidelity")  # the grade of 3D this run is drawn in
        core.check(self.s.setdefault("grade", "high" if self.fine else "plain") == ("high" if self.fine else "plain"),
                   f"This run was started in the {self.s['grade']} grade. Films of one run are all drawn in one grade: put batch.json back, or start a new run for the other grade")
        if self.cfg.get("until") != "ideas": F.ears(self.lang)  # the speech check needs its model on this computer before anything is made, in every language
        import order
        notes = order.brand_notes(self.brief["brand"])
        if notes:
            self.taste += "\nSTANDING NOTES FROM THE OWNER, they hold for every video of this brand:\n" + notes + "\n"
        self.lessons, self.own = {}, {}  # for each format, why its last ideas were refused, and whether one of its own kind was good enough
        self.spare = {}  # for each format, whole stories just under the bar
        self.paint = str(self.cfg.get("way") or "") == "clips"  # a bought look: the film is made from moving clips, not drawn here (batch_paint.py)
        self.home = lambda card: self.stages / (card["name"] + ("-" + batch_paint.home_of(self.cfg.get("look", "")) if self.paint else "-fine" if self.fine else ""))  # a format has one stage per grade and per bought look
        self.photos = {p: F.photos(self.brief, self.root, p) for p in {c["platform"] for c in self.cards.values()}}  # real pictures a film may show, by platform
        self.clips = {p: F.clips(self.brief, self.root, p) or {k: dict(r, file=r["path"]) for k, r in self.photos[p].items()} for p in self.photos}  # what a film may land on: real clips, or a real photo with a slow camera when there is no clip

    # ---- records
    def save(self):
        with self.lock:
            core.write_json(self.dir / "state.json", self.s, replace=True)
            if not self.stop and (self.dir / "stop").is_file():  # the clean way to stop a running batch: make this file, it ends after the jobs in hand
                self.stop, self.paused = "stopped by the stop file. Start the same command again to go on", True

    def world(self, card):
        """What a story of this format can be shot with."""
        return batch_paint.WORLD.format(look=self.cfg.get("look")) if self.paint else P.world(self.brief["brand"], self.home(card))

    def spent(self):
        """US dollars bought for this run so far (a paid voice), from spend.jsonl. A line that cannot be read is skipped, never a crash."""
        log, total = self.dir / "spend.jsonl", 0.0
        for line in log.read_text(encoding="utf-8").splitlines() if log.is_file() else []:
            try:
                total += float(json.loads(line).get("usd", 0))
            except (ValueError, TypeError, AttributeError):
                continue
        return round(total, 4)

    def afford(self, beats=()):
        """A bought voice stays inside what the user agreed to: batch.json "spend_limit_usd". Before the lines that would pass it, the batch pauses and says so."""
        coming = sum(len(str(b.get("voice") or b.get("say") or "")) for b in beats) / 1000 * F.VOICE_USD_PER_1000 if str(self.cfg.get("voice", "")).startswith("fal:") else 0
        limit = self.cfg.get("spend_limit_usd"); agreed = limit is not None
        if not agreed and coming: limit = round(.5 * max(1, self.total), 2)  # nobody named an amount: several times what these voices normally cost, so only something gone wrong is stopped
        if limit is not None and self.spent() + batch_paint.HELD.get(str(self.dir), 0.0) + coming > float(limit):  # what other films are buying at this moment counts too
            raise J.Limit(f"The paid voice has cost {self.spent():.2f} US dollars and the next lines would pass {'the agreed limit' if agreed else 'the usual limit of half a dollar a film (nobody named another)'}: {float(limit):.2f}. Raise spend_limit_usd in batch.json only on the user's word, then start the same command again")

    def speed(self, film):
        """How fast this film is told: the run's speed, unless a person asked for this one film to be slower or faster."""
        return film.get("speed") or self.cfg.get("speed", 1.1)

    def speak(self, beats, speed=None):
        """The narrator's lines, with their cost set aside while they are being bought, so no picture or clip can take the same money."""
        self.afford(beats)
        coming = sum(len(str(b.get("voice") or b.get("say") or "")) for b in beats) / 1000 * F.VOICE_USD_PER_1000 if str(self.cfg.get("voice", "")).startswith("fal:") else 0
        if coming:
            batch_paint.reserve(self, coming)
        try:
            return F.speak(beats, self.cfg.get("voice"), speed or self.cfg.get("speed", 1.1), self.dir / "voice-cache", self.lang)
        finally:
            if coming:
                batch_paint.settle(self, coming, "voice", False)  # what was really bought F.speak wrote down itself

    def note(self, file, **row):
        with self.lock, (self.dir / file).open("a", encoding="utf-8") as out:
            out.write(json.dumps(dict(when=datetime.now().isoformat(timespec="seconds"), **row), ensure_ascii=False) + "\n")

    def past(self):
        """Every earlier film of this brand as one short line: this skill's own list, and the run's used-ideas.md when it has one."""
        rows, made = [], HOME / "state/made.jsonl"
        if made.is_file():
            for line in made.read_text(encoding="utf-8").splitlines():
                r = json.loads(line)
                if r["brand"] == self.brief["brand"]:
                    rows.append(f"{r['title']}: {r['subject']}. {r['turn']} Ends: {r['ending']}")
        used = self.root / "used-ideas.md"
        if used.is_file():
            rows += [x.lstrip("- ").strip() for x in used.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")]  # the order writes plain lines, a person may write a list
        return batch_past.others(self.root, self.brief["brand"], lambda why: getattr(self, "s", {}).update(list_not_fresh=why)) + rows  # the team's list and the other parts of the same order, then this skill's own films

    def fault(self, film, error):
        """Written down, never worked around. The same fault on three films is the skill's own and stops the batch."""
        text = f"{type(error).__name__} {error}"
        self.note("faults.jsonl", film=film and film["slot"], fault=text[:1500], trace="" if isinstance(error, Fault) else traceback.format_exc()[-1500:])
        key = re.sub(r"\d+", "N", text)[:90]
        with self.lock:
            self.seen.setdefault(key, set()).add(film and film["slot"])
            if isinstance(error, J.Limit):
                if not self.stop:  # a real stop is not turned into a pause afterwards
                    self.stop, self.paused = text[:400], True
            elif self.paused:
                pass  # already pausing (a limit, the stop file): what fails while it winds down is not a broken skill
            elif isinstance(error, J.Stop):
                self.stop = self.stop or text[:400]  # no next idea can cure it: stop now, before another script is written or another line is bought
            elif len(self.seen[key]) >= 3 or not film:
                self.stop, self.paused = text[:400], False

    def technical(self, film, error):
        """True when this fault is the machine's (the voice, the speech check, a busy maker) and the film has not been tried again twice for it."""
        if isinstance(error, J.Limit) or self.stop or not re.search(r"voice|speech|words were heard|could not be fetched|could not be bought|reader (gave|failed)|viewer gave|says nothing about the film|no usable|timed out|overloaded", str(error), re.I):
            return False
        film["tech"] = film.get("tech", 0) + 1
        return film["tech"] <= 2

    # ---- ideas
    def fill(self, group, want):
        """Write ideas for one format, let the picker choose, and keep the ranked rest as spares."""
        slot = next(s for s, c in self.cards.items() if c["group"] == group); card = self.cards[slot]
        taken = [dict(title=i["title"], subject=i["subject"], ending=i.get("ending_device", "")) for i in self.s["used"] + [x for rows in self.s["pool"].values() for x in rows]]  # what waits in any format is taken too
        self.history = self.past()  # read again each time: another part of the same order may have chosen its ideas meanwhile
        count = min(20, max(12, want * 7))  # many are written so that few can be chosen
        got = self.jobs.ask("ideas", group, S.ideas(card, self.brief, self.taste, count, taken + [dict(earlier=x[:160]) for x in self.history[-40:]], self.world(card), drawn=not self.paint, lessons=self.lessons.get(group, "")), ["ideas"])
        ideas = {str(i["id"]): i for i in got["ideas"] if isinstance(i, dict) and all(i.get(k) for k in ("id", "title", "subject", "turn")) and not S.missing(i) and i.get("fact") in self.brief["facts"]}
        if group not in self.s.setdefault("seeded", []):  # the ideas that won this format its place compete once with the new ones
            self.s["seeded"].append(group); ideas.update({i["id"]: i for i in trial.seeds(self.root, card) if i.get("fact") in self.brief["facts"]})
        if not ideas:
            raise Fault("The idea writer returned no idea with a whole story in it")
        past = self.history + [f"{i['title']}: {i['subject']}. {i['turn']} Ends: {i['ending']}" for i in self.s["used"]]
        rows = [dict(i, near=near(i, past)) for i in ideas.values()]
        verdict = self.jobs.ask("picker", group, S.pick(card, rows, self.taste, want), ["verdicts", "ranking"])
        ranked = S.chosen(verdict, ideas, want, str(got.get("format_kind") or "").strip().lower())
        self.note("decisions.jsonl", film=group, about="ideas", decision=f"{len(ranked)} of {len(ideas)} kept",
                  reason="; ".join(f"{k}: send {v.get('send')}, comment {v.get('comment')}, brand {v.get('brand')}, clear {v.get('clear')}, {v.get('reason', '')}" for k, v in verdict["verdicts"].items() if isinstance(v, dict))[:1500])
        self.lessons[group] = "\n".join(f"- {ideas[k]['title']}: {v.get('reason', '')}" for k, v in verdict["verdicts"].items() if k in ideas and isinstance(v, dict) and ideas[k] not in ranked)[:4000]
        self.own[group] = any(S.kind(i) == str(got.get("format_kind") or "").strip().lower() for i in ranked)
        with self.lock:
            self.spare[group] = [i for i in S.spare(verdict, ideas) if i not in ranked] + self.spare.get(group, [])
            for i in ideas.values():
                if str(self.brief.get("language", "")).lower().startswith("no words"):
                    i["words"] = "none"
                i["id"] = f"{group}.{i['id']}"  # two formats may name an idea alike
            pool = self.s["pool"].setdefault(group, []); pool[:] = (ranked + pool) if self.own[group] else (pool + ranked); self.save()  # an idea of the format's own kind goes first

    def next_idea(self, film):
        """The next idea for this film, or False when it used up its tries. Asked for N, deliver N: the pool is refilled when empty."""
        if self.stop:  # a stopped batch leaves every film as it is, to go on from there
            return False
        self.clean(film)
        with self.lock:
            pool = self.s["pool"].setdefault(film["group"], [])
        idea = None
        with self.refill:  # one film at a time takes an idea, so a refill cannot be taken by another film
            for n in range(3):  # take one, else refill and look again, twice at most
                with self.lock:
                    idea = pool.pop(0) if pool and film["tries"] < TRIES else None
                if idea or film["tries"] >= TRIES or self.stop or n == 2:
                    break
                try:
                    self.fill(film["group"], 2)
                except Exception as error:
                    self.fault(film, error)
            if not idea and film["tries"] < TRIES and not self.stop and self.spare.get(film["group"]):  # N asked is N made: the best of those just under the bar, and the report says so
                idea = self.spare[film["group"]].pop(0)
                self.note("decisions.jsonl", film=film["slot"], title=idea["title"], about="ideas", decision="taken below the bar", reason="Three rounds brought no idea that somebody would surely send. This is the best whole story among them: look at this film first")
        with self.lock:
            if not idea:
                if not self.stop:
                    film["state"] = "short"; film["why"] = f"it used up {film['tries']} ideas" if film["tries"] >= TRIES else "no usable idea could be written for it"
                self.save(); return False
            film.pop("post", None)  # a new idea is a new film: its title and caption are written again
            film.update(idea=idea, tries=film["tries"] + 1, state="script", fixes=0, redo=0, note="", seen=[])
            for old in ("beats", "session", "title", "retell", "way", "first", "sound", "was", "change", "changed", "remarks", "doubts", "wish", "rework", "voice_by", "speed", "stumbled", "key", "told", "why_left", "answered", "past", "reads", "broken", "dirty", "viewers"):
                film.pop(old, None)
            self.s["used"].append(film["idea"]); self.save(); return True

    def ideas(self):
        groups = {}
        for film in self.mine:
            if film["state"] == "idea":
                groups[film["group"]] = groups.get(film["group"], 0) + 1
        def one(g):  # a format whose ideas fail here gets them when its films ask for one
            try:
                for _ in range(math.ceil(g[1] / 5) + 1):  # five at most from one round of twenty: one in four stays true for a large order
                    left = g[1] - len(self.s["pool"].get(g[0], []))
                    if left < 1 or self.stop:
                        break
                    self.fill(g[0], min(5, left))
                if not self.own.get(g[0], True) and not self.stop:  # nothing of the kind this format lives from was good enough: one more round, now with the reasons. The best of both is used
                    self.fill(g[0], 1)
            except J.Limit as error:
                self.fault(None, error)
            except Exception as error:
                self.fault(next(f for f in self.mine if f["group"] == g[0]), error)
        with ThreadPoolExecutor(self.lanes) as pool:
            list(pool.map(one, [(g, n) for g, n in groups.items() if len(self.s["pool"].get(g, [])) < n]))
        full = {g: (next(c for c in self.cards.values() if c["group"] == g), n, self.s["pool"][g]) for g, n in groups.items() if self.s["pool"].get(g)}
        sisters = batch_past.parts(self.root)  # a large order runs one format at a time: what its other parts chose is looked at too
        if full and (len(full) > 1 or sisters) and not self.stop:
            try:
                answer = self.jobs.ask("picker", "the whole set", S.together(full, self.taste, sisters), ["order"])
                with self.lock:
                    self.s["pool"].update(S.sorted_out(answer, {g: row[2] for g, row in full.items()})); self.save()
                self.note("decisions.jsonl", film="the whole set", about="ideas", decision=f"{len(answer.get('same') or {})} taken out as a repeat", reason=json.dumps(answer.get("same") or {}, ensure_ascii=False)[:1500])
            except Exception as error:
                self.fault(None if isinstance(error, J.Limit) else self.mine[0], error)
        for film in self.mine:
            if film["state"] == "idea":
                self.next_idea(film)

    def clean(self, film):
        """The build folder of a film that is finished or given up."""
        shutil.rmtree(F.studio.RUNTIME / "v3-local" / f"batch-{self.root.name}-{film['slot']}-t{film['tries']}", ignore_errors=True)

    # ---- scripts
    def folder(self, film):
        path = self.dir / film["slot"] / f"t{film['tries']}"; path.mkdir(parents=True, exist_ok=True); return path

    def write(self, film):
        """One script, timed from the real voice. The story sets its length: only what no platform takes goes back."""
        card, fix, note = self.cards[film["slot"]], film.get("note", ""), ""
        if fix and film.get("beats"):  # the writer is a new one every time: it gets the script the fix is about
            fix += "\n\nTHE SCRIPT THAT WAS SENT BACK. Keep what worked and change what the note asks:\n" + json.dumps(dict(title=film.get("title"), name_on=film.get("name_on"),
                   beats=[dict(say=b["say"], show=b["show"], feel=b["feel"], **({"written": b["written"]} if b.get("written") else {})) for b in film["beats"]]), ensure_ascii=False, indent=1)
        for _ in range(3):
            got = self.jobs.ask("script", film["slot"], J.script(card, film["idea"], self.brief, self.taste, "\n".join(x for x in (fix, note) if x),
                                                                    self.world(card), self.lang, self.photos[card["platform"]], clips=self.clips[card["platform"]], often=batch_round.often(self, "script"), **({"look": self.cfg["look"]} if self.paint else {})), ["beats", "title"])
            beats = [b for b in got["beats"] if isinstance(b, dict) and b.get("show")]
            if len(beats) < 2:
                note = "Send the beats, each with what is seen."; continue
            if str(film["idea"].get("words", "")).strip().lower() == "none":
                for b in beats:
                    b["say"] = ""; b.pop("voice", None)
            note = V.wording(beats, self.brief["brand"], self.lang)
            if note:
                continue
            if self.paint:
                batch_paint.sheets(self, self.home(card), card)  # the people and the place first: a look that cannot be made stops the batch before a voice is bought for it
            takes = self.speak(beats, self.speed(film))
            timed = F.timed(beats, takes)
            note = f"It runs {timed[-1]['end_s']:.0f} seconds, and the platforms take at most three minutes." if timed[-1]["end_s"] > V.MOST else ""
            if not note:
                break
        else:
            raise Fault("The script could not be used in three tries: " + note)
        with self.lock:
            film.pop("post", None); film.pop("key", None)  # the words changed: the title and caption are written from the new ones, and so are the questions for its strangers
            film["answered"] = V.replies(got.get("answered"))
            film.update(beats=timed, title=str(got["title"]), name_on=str(got.get("name_on", "")), facts=[f for f in got.get("facts", []) if f in self.brief["facts"]] or [film["idea"]["fact"]],
                        state="read", note="", lands_on=str(got.get("lands_on") or "") if str(got.get("lands_on") or "") in self.clips[card["platform"]] else ""); self.save()

    def read(self, films):
        return batch_view.scripts(self, films, CHUNK)

    def settle(self, films, send=None):
        """Write, read, fix or replace, until every one of these films has a script that passed. `send` takes each film on to its scene as soon as its script passed."""
        todo = [f for f in films if f["state"] in ("script", "read")]
        while todo and not self.stop:
            wait = [f for f in todo if self.held(f)]  # their format has no stage yet and another film is building it
            todo = [f for f in todo if f not in wait]
            if not todo:
                time.sleep(.5); todo = [f for f in wait if f["state"] in ("script", "read")]; continue
            def one(film):
                while film["state"] == "script" and not self.stop:
                    try:
                        self.write(film); film.pop("tech", None)
                    except Exception as error:
                        self.fault(film, error)
                        if not self.stop and not self.technical(film, error) and not V.back(film):  # a voice or speech fault is no fault of the idea: the same idea is tried again
                            self.next_idea(film)
            with ThreadPoolExecutor(self.lanes) as pool:
                list(pool.map(one, todo))
            if send: send([f for f in todo if f["state"] == "build"])  # a mending that failed: the script before it goes on
            todo = [f for f in todo if f["state"] == "read"]
            if self.stop:
                break
            if not todo:
                todo = wait; continue
            for last in (False, True):
                try:
                    verdicts = self.read(todo); break
                except Exception as error:  # one reader that fails is asked once more before the batch stops
                    if last or isinstance(error, J.Limit):
                        self.fault(None, error); return
            def judge(film):
                """Only a story nobody can follow or an untrue one is given up. Every other remark is heard once, then the script goes on."""
                v = verdicts[film["slot"]]; film.update(retell=v["retell"], told=v.get("told", "")); V.script(film, v["found"])
                told = V.heard(v["found"], v["sent"]); film["past"] = [*(film.get("past") or []), *(x for x in told if x not in (V.UNREAD, V.NOBODY))]; way = V.go_on(v["found"], v["sent"], film["fixes"], MENDS + V.weighty(told), FIXES)  # two strangers stumbled over the same words: now they cost a minute, once spoken and drawn they stay
                if told:
                    self.note("decisions.jsonl", film=film["slot"], title=film["idea"]["title"], about="script", found=told, decision=dict(mend="fix").get(way, way),
                              reason=dict(mend="Mended by one list", keep="Nothing in it breaks the film or the brand: it goes on, and whoever draws it is told what was still said", replace="The story still breaks after its mending").get(way))
                film["stumbled"] = [x for x in told if x != V.UNREAD][:12]  # advice is not lost here: the drawing is the next chance to mend it, and the film's own viewer checks it
                if way == "keep":
                    film["state"] = "build"
                elif way == "mend":
                    V.give_a_voice(self, film, v["found"]); film.update(state="script", fixes=film["fixes"] + 1, note=("What the person this film is for wants: " + film["wish"] + "\n" if film.get("wish") else "") + "\n".join("- " + x for x in told))
                elif not V.back(film):
                    self.next_idea(film)
            with ThreadPoolExecutor(self.lanes) as pool:
                list(pool.map(judge, todo))
            self.save()
            if send:
                send([f for f in todo if f["state"] == "build"])
            todo = [f for f in todo if f["state"] in ("script", "read")] + wait

    def held(self, film):
        """A format's first film is written and made alone. Its other films wait until the stage is kept, so their stories are written for what really exists."""
        home = self.home(self.cards[film["slot"]])
        if self.paint or P.settled(home) or (home / "stage.tsx").is_file() or self.cfg.get("until") == "scripts":
            return False
        lead = next((f for f in self.mine if f["group"] == film["group"] and f["state"] not in ("done", "short")), film)
        return lead is not film

    # ---- films
    def built(self, film, desk, key, frames):
        """Stage and compile. What does not build goes back to the scene writer with the error, three times at most."""
        for last in (False, False, False, True):
            try:
                home, first = self.shots[film["slot"]]
                changed = not first and (not (desk / "stage.tsx").is_file() or (desk / "stage.tsx").read_bytes() != (home / "stage.tsx").read_bytes())
                if not first:
                    F.restore(home, desk)
                return F.stage(self.root / "brief.json", key, f"batch-{self.root.name}-{film['slot']}-t{film['tries']}", frames, F.source(desk, first, self.brief["brand"]),
                               F.cues_of(desk, frames / F.FPS), desk.parent / "voice.wav", {"stage.tsx": desk / "stage.tsx"},
                               {k: p["row"] for k, p in self.photos[self.cards[film["slot"]]["platform"]].items()})
            except Fault as error:
                if last:
                    raise
                why = str(error) + ("\n\nstage.tsx was put back as it was given to you: it may not be changed. Build what you need in scene.tsx." if changed else "")
                self.jobs.run("scene repair", film["slot"], J.BROKEN.format(error=why), folder=desk, tools=TOOLS, resume=film["session"])

    def look(self, *a):
        return batch_round.look(self, *a)

    def view(self, *a):
        return batch_view.film(self, *a)

    def make(self, film):
        """The first film of a format builds the stage of that format, alone, and the stage then gets its board. Every later film is played on it from a shot list."""
        home = self.home(self.cards[film["slot"]])
        if film.get("change") or film.get("changed") or film.get("seen") and (home / "stage.tsx").is_file():  # drawn and watched already: it stays the film it is
            with self.seats:
                return self.shoot(film, home, bool(film.get("first")))
        if not P.settled(home) and not self.paint:
            with self.lock:
                gate = self.firsts.setdefault(home.name, threading.Lock())
            with gate:  # the other films of this format wait here until the stage and its board are kept, without taking a seat
                first = not (home / "stage.tsx").is_file()
                if first or not P.settled(home):
                    with self.seats:
                        if self.stop:
                            return None
                        try:
                            if first:
                                return self.shoot(film, home, True)
                        finally:
                            if (home / "stage.tsx").is_file():
                                P.board(self, home)
        with self.seats:
            if self.stop:
                return None
            return self.shoot(film, home, False)

    def shoot(self, film, home, first):
        """Voice, scene, frames looked at, render, a blind viewer. Mended by one list, then the best version goes out. Only a broken one makes way for the next idea."""
        card, att, key = self.cards[film["slot"]], self.folder(film), film["slot"]
        self.shots[key] = (home, first)
        beats = film["beats"]; frames = round(beats[-1]["end_s"] * F.FPS)
        if self.paint:
            batch_paint.sheets(self, home, card)
        takes = F.speak(beats, self.cfg.get("voice"), self.speed(film), self.dir / "voice-cache", self.lang)
        F.voice(att, beats, takes, self.cfg["voice"] if str(self.cfg.get("voice", "")).startswith("fal:") else "kokoro " + (self.cfg.get("voice") or F.TONGUES[self.lang]["voice"]), self.lang)
        photos = self.photos[card["platform"]]
        desk, drawn = att / "desk", film.get("change") or film.get("changed") or film.get("seen")  # a person watched this film and asked for something: it stays the film it is
        script = dict(**V.ending(self, film, card), **({"strangers_stumbled_here": film["stumbled"]} if film.get("stumbled") else {}), **({"strangers_often_stumble_over": batch_round.habits(self, "film")} if batch_round.habits(self, "film") else {}), photos=[dict(id=k, file=p["file"], path=p["path"], shows=p["shows"], ratio=p["ratio"]) for k, p in photos.items()], platform=card["platform"], frames=frames, seconds=beats[-1]["end_s"], title=film["title"], brand=self.brief["brand"], brand_name_on=film.get("name_on", ""),
                      look=self.brief.get("recognition_asset", ""), beats=[dict(b, first_frame=round(b["start_s"] * F.FPS), last_frame=round(b["end_s"] * F.FPS) - 1,
                      **({"voice_starts_frame": round(b["say_at"] * F.FPS)} if "say_at" in b else {})) for b in beats])
        V.rework(film, desk, script); drawn = drawn or film.get("change")
        way = batch_paint.Painter(self, film, home, desk, script) if self.paint else P.Player(self, film, home, desk, script) if P.ready(home) and not first and not (drawn and film.get("way") == "code") else None  # pictures, a shot list on a stage with a board, or code
        if way:
            way.start()
            if film.get("change"):
                longer = way.change(film["change"]) if isinstance(way, P.Player) else way.redo("The person this film was made for watched it and wants: " + film["change"], ""); film["changed"] = film.pop("change")
                if longer: V.retime(film, takes, longer); self.save(); return self.shoot(film, home, first)  # silent beats got a new length: the same shot list on the new times
                self.save()
        elif film.get("change"):  # a person watched the finished film and asked for something: the scene that exists is changed
            V.change(self, film, desk, first, TOOLS); self.save()
        elif not (film.get("session") and film.get("first") == first and film.get("way") != "player" and (desk / "scene.tsx").is_file()):  # started again after a stop: the scene that exists is kept, if its stage is still the same one
            shutil.rmtree(desk, ignore_errors=True)  # nothing of an older story may be left in this folder
            example = F.desk(desk, self.brief["brand"], script, None if first else home, self.fine)
            _, film["session"] = self.jobs.run("scene" if first else "scene on stage", key, J.SCENE.format(frames=frames, platform=card["platform"], example=example, stage=(J.FIRST if first else J.NEXT) + (J.FINE if self.fine else "")),
                                               folder=desk, tools=TOOLS)
            film["first"] = first; film["way"] = "code"; self.save()
        rounds = self.cfg.get("looks", 1) if way else LOOKS  # a played film is framed by the player and measured: one look is enough
        while True:
            last = V.owed(film, att, not first or (home / "stage.tsx").is_file())
            if last:
                found, recap, sent = last["found"], last.get("recap") or "", last["sent"]
            else:
                folder = way.look(rounds) if way else self.look(film, desk, key, frames, rounds)
                frames = frames if way else V.length(desk, frames, beats, F.FPS)
                ends = frames / F.FPS
                video = F.film(folder, key, frames, att / f"video-{len(film.get('seen') or [])}.mp4")  # one file for each version that was seen: nothing is drawn over
                real = None if self.card else self.clips[card["platform"]].get(film.get("lands_on")) or self.cfg.get("landing")  # the film lands on a real clip of the brand: joined before the viewer sees it, so the viewer judges the whole film
                if real:
                    try:
                      with F.step("landing", key):
                        ends = endcard.land(video, self.root / str(real["file"]), self.brief["brand"], str(real.get("words") or self.brief.get("product_kind") or ""), float(real.get("from", 0)), float(real.get("seconds", 3)), float(real.get("speed", 1)), shows=str(real.get("shows") or ""))
                    except Exception as error:  # a clip that cannot be joined never costs the film
                        real = None; self.note("faults.jsonl", film=key, fault="The real clip could not be joined, the film is delivered without it: " + str(error)[-300:])
                film["landed"] = bool(real)
            seen = film.setdefault("seen", [])
            if not last:
                found, recap, sent = V.watched(self, film, video, F.cues_of(desk, frames / F.FPS), att / "view", first)
                seen.append(dict(video=video.name, found=found, sent=sent, long=ends, frames=frames, recap=recap[:batch_round.LONG], understood=film.get("understood"), viewers=film.get("viewers", 1)))
                film["past"] = [*(film.get("past") or []), *(x for x in found if x != V.UNSEEN)]; self.save()  # what the strangers said is never lost to a stop
            told = V.heard(found, sent); go = V.go_on(found, sent, film["redo"], MENDS, FIXES)
            if go == "keep":  # advice is not skipped: what is still said is mended once more or stays for a reason that is written down
                more = V.weigh(self, film, told, film["redo"] < (FIXES if V.weighty(told) else MENDS) and not self.paint)
                go, told = ("mend", more) if more else (go, told)
            if told:
                self.note("decisions.jsonl", film=key, title=film["idea"]["title"], about="finished film", found=told, decision=dict(mend="fix").get(go, go),
                          reason=dict(mend="Mended by one list", keep="Nothing in it breaks the film or the brand: the best version goes out, and the report says why each remark stayed", replace="The film or the brand is still broken after its mending").get(go))
            if go == "keep":
                break
            if go == "replace" and not V.broken(V.best(seen)["found"]):
                break  # a mending that broke something never costs the version before it
            if go == "replace":
                if first and not last and not film.get("dirty") and not any(x.startswith(("Never allowed", V.C.LOST)) for x in found):
                    F.keep(home, folder, key)  # only the story failed, the picture was clean: the stage it built is kept, so the format's other films need not wait for a second one
                raise Replaced("Film replaced by the next idea: " + "; ".join(V.broken(found))[:300])
            found = told
            fix = "\n".join("- " + x for x in found)
            if way:
                film["answered"] = V.replies(way.redo(fix, recap))
            else:
                film["answered"] = V.replies(self.jobs.run("scene redo", key, J.REDO.format(fix=fix, seen=recap[:batch_round.LONG]), folder=desk, tools=TOOLS, resume=film["session"])[0])
            film["redo"] += 1; rounds = 1; self.save()  # counted once the fix was really made
        if first and not (home / "stage.tsx").is_file() and V.UNSEEN not in found:  # a stage nobody looked at is no model for other films
            F.keep(home, folder, key)
        if way:
            way.keep()
        V.deliver(self, film)

    def lane(self, film):
        while film["state"] == "build" and not self.stop:
            try:
                self.make(film)
            except Exception as error:
                if not isinstance(error, Replaced):  # a replaced film is the batch working as meant
                    self.fault(film, error)
                    if self.technical(film, error):
                        continue  # the same film once more: a voice or speech fault is no fault of the idea
                try:
                    if self.stop or V.rescue(self, film, error): return
                    if self.next_idea(film):
                        self.settle([film])
                except Exception as error:
                    self.fault(film, error)
                    if not self.stop:
                        film["state"] = "short"

    # ---- the end
    def titles(self):
        return batch_post.titles(self)

    def report(self, t0):
        return batch_report.write(self, t0)

    def go(self):
        t0 = time.time()
        (self.dir / "stop").unlink(missing_ok=True)  # a stop asked for an earlier sitting is over
        (self.root / "films").mkdir(exist_ok=True)
        try:
            self.ideas()
            if self.cfg.get("until") == "ideas":  # the order stops here: the picked ideas, best first, and nothing is made
                self.save(); return dict(state="PAUSED" if self.paused else "STOPPED" if self.stop else "IDEAS", **({"fault": self.stop} if self.stop else {}), films={f["slot"]: f["idea"] for f in self.mine if f.get("idea")}, spare=[i for rows in self.s["pool"].values() for i in rows])
            if self.cfg.get("until") == "scripts":  # the maker of a small test wants to hold the stories against a list before anything is drawn. Taken out of batch.json, the same command builds them
                self.settle(self.mine); self.save()
                return dict(state="PAUSED" if self.paused else "STOPPED" if self.stop else "SCRIPTS", **({"fault": self.stop} if self.stop else {}), films={f["slot"]: dict(state=f["state"], title=f.get("title"), kind=S.kind(f["idea"]), words=f["idea"].get("words"), seconds=f["beats"][-1]["end_s"]) for f in self.mine if f.get("beats")}, read="runs/" + self.root.name + "/batch/state.json", next=V.SCRIPTS_NEXT)
            for again in (False, True):  # N asked is N delivered: a film that ran out of ideas gets one more whole set by itself
                if again:
                    out = [f for f in self.mine if f["state"] == "short"]
                    if not out or self.stop:
                        break
                    for f in out: f.update(state="idea", tries=0)
                    self.ideas()
                with ThreadPoolExecutor(max(1, len(self.mine))) as pool:  # every film has its own thread, `seats` says how many are worked on at once
                    send = lambda films: [pool.submit(self.lane, f) for f in films]
                    send([f for f in self.mine if f["state"] == "build"])
                    self.settle(self.mine, send)
            self.titles()
        except Exception as error:
            self.fault(None, error)
        self.save()
        return self.report(t0)


def batch(name, lanes=None, only=None):
    core.check((HOME / "runs" / core.identifier(name) / "binding.json").is_file(), f"runs/{name}/binding.json is missing. Finish the order, the brief, the scout and the format choice first (SKILL.md)")
    with exclusive(HOME / "runs" / core.identifier(name) / "batch/batch.lock"):
        return Batch(name, lanes, only=only.split(",") if only else None).go()
