"""A whole batch of films, from locked formats to finished files, with nobody asked on the way.

  python -B -X utf8 scripts/shorts.py batch RUN [--lanes 6] [--only ig-01,yt-02]

Needs runs/RUN/brief.json and binding.json: the order, the scout and the format choice are done. Run it in the background. It can be
started again at any time and goes on where it stopped. Everything it makes is in runs/RUN/batch/, the finished films in runs/RUN/films/.

Asked for N, it delivers N: a script or film that fails is fixed, and after two fixes replaced by the next idea. Decisions about the
videos are taken by an answerer who knows what the owner wants (references/taste.md) and are listed in the report. The voice is the free
one unless batch.json names a bought one with the user's own yes. A fault of the skill itself is written to faults.jsonl. Nothing here
changes the skill, uploads or posts, and it spends only on that voice, inside the limit the user named."""
import json, re, shutil, threading, time, traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
import core, batch_film as F, batch_jobs as J, batch_play as P
from batch_jobs import Fault, yes


class Replaced(Fault):
    """This idea did not make a film that may ship. The next idea takes its place. Not a fault of the skill."""
from ledger import exclusive

HOME = Path(__file__).resolve().parents[1]
TRIES, FIXES, LOOKS, CHUNK = 4, 2, 3, 10   # ideas a film may use up, fixes per script and per film, picture rounds, scripts per reader
TOOLS = "Read,Write,Edit,Glob,Grep"
WORDS = lambda text: set(re.findall(r"[a-z]{4,}", str(text).lower()))


def cards(root):
    """One card per film: its platform, its length and how its format works, from the clips that were watched. Films of one format share a group."""
    binding, out = core.read(root / "binding.json"), {}
    for slot in binding["slots"]:
        row = core.read(root / slot / "slot.json"); d = row["direction"]
        how = [x for rows in binding.get("studied", {}).get(slot, {}).values() for x in rows][:2]
        fmt = dict(hook=d["hook"], progression=d["progression"], payoff=d["payoff"], voice=d.get("voice"), style=d.get("style"),
                   how_it_works=[{k: str(x[k])[:700] for k in ("goal", "engine", "why_a_child_follows", "best_moment", "must_not_be_dropped") if x.get(k)} | ({"rounds": x["rounds"]} if x.get("rounds") else {}) for x in how])
        group = row["platform"][:2] + "-" + core.digest(fmt)[:8]
        name = "+".join(str(d[s]) for s in str(row.get("source_mode", "")).split("+") if d.get(s)) or group
        out[slot] = dict(platform=row["platform"], seconds=d["seconds"], format=fmt, group=group, name=re.sub("[^a-z0-9+]+", "-", name.lower()).strip("-"))
    return out


def near(idea, history, most=6):
    mine = WORDS(" ".join(str(idea.get(k, "")) for k in ("title", "subject", "setup", "turn", "ending")))
    scored = sorted(((len(mine & WORDS(line)) / (len(mine | WORDS(line)) or 1), line) for line in history), reverse=True)
    return [line[:220] for score, line in scored[:most] if score > .08]


class Batch:
    def __init__(self, name, lanes=None, jobs=None, only=None):
        self.root = (HOME / "runs" / core.identifier(name)).resolve(); self.dir = self.root / "batch"
        for need in ("brief.json", "binding.json"):
            core.check((self.root / need).is_file(), f"runs/{name}/{need} is missing. Finish the order, the brief, the scout and the format choice first (SKILL.md)")
        self.dir.mkdir(exist_ok=True)
        self.brief = core.read(self.root / "brief.json"); self.cards = cards(self.root)
        self.cfg = core.read(self.root / "batch.json") if (self.root / "batch.json").is_file() else {}
        asked = core.read(self.root / "request.json").get("order", {}) if (self.root / "request.json").is_file() else {}
        core.check(asked.get("scripts") != "wait", "This order says every script waits for the user's yes. The batch asks nobody: use the step by step way (advance), or take that wish out of the order and get a new yes")
        if only:  # some of the films now, the others on a later call
            core.check(set(only) <= set(self.cards), f"Unknown film in --only. This run has {', '.join(self.cards)}")
            self.cards = {k: v for k, v in self.cards.items() if k in only}
        self.lanes = lanes or self.cfg.get("lanes", 6)
        self.taste = (HOME / "references/taste.md").read_text(encoding="utf-8")
        if self.brief.get("no_go"):
            self.taste += "\nThis brand also never shows: " + "; ".join(self.brief["no_go"]) + ".\n"
        self.jobs = jobs or J.Jobs(self.dir / "jobs.jsonl", self.cfg.get("models"), self.cfg.get("max_jobs", 40 * len(self.cards) + 20), self.cfg.get("effort"))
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
        F.ears(self.lang)  # the speech check needs its model on this computer before anything is made, in every language
        import order
        notes = order.brand_notes(self.brief["brand"])
        if notes:
            self.taste += "\nSTANDING NOTES FROM THE OWNER, they hold for every video of this brand:\n" + notes + "\n"
        self.home = lambda card: self.stages / (card["name"] + ("-fine" if self.fine else ""))  # a format has one stage per grade
        self.photos = {p: F.photos(self.brief, self.root, p) for p in {c["platform"] for c in self.cards.values()}}  # real pictures a film may show, by platform

    # ---- records
    def save(self):
        with self.lock:
            core.write_json(self.dir / "state.json", self.s, replace=True)
            if not self.stop and (self.dir / "stop").is_file():  # the clean way to stop a running batch: make this file, it ends after the jobs in hand
                self.stop, self.paused = "stopped by the stop file. Start the same command again to go on", True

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
        limit = self.cfg.get("spend_limit_usd")
        coming = sum(len(str(b.get("voice") or b.get("say") or "")) for b in beats) / 1000 * F.VOICE_USD_PER_1000 if str(self.cfg.get("voice", "")).startswith("fal:") else 0
        if limit is not None and self.spent() + coming > float(limit):
            raise J.Limit(f"The paid voice has cost {self.spent():.2f} US dollars and the next lines would pass the agreed limit of {float(limit):.2f}. Raise spend_limit_usd in batch.json only on the user's word, then start the same command again")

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
        import batch_past
        return batch_past.others(self.root, self.brief["brand"]) + rows  # the team's list and the other parts of the same order, then this skill's own films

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
            elif len(self.seen[key]) >= 3 or not film:
                self.stop, self.paused = text[:400], False

    def technical(self, film, error):
        """True when this fault is the machine's (the voice, the speech check, a busy maker) and the film has not been tried again twice for it."""
        if isinstance(error, J.Limit) or self.stop or not re.search(r"voice|speech|words were heard|could not be fetched", str(error), re.I):
            return False
        film["tech"] = film.get("tech", 0) + 1
        return film["tech"] <= 2

    def decide(self, film, what, found):
        """The answerer decides for the owner. Every decision is kept for the report."""
        case = dict(about=what, idea=film["idea"], script=[dict(say=b["say"], show=b["show"]) for b in film.get("beats", [])], found=found,
                    fixes_so_far=film.get("fixed", []),
                    can_change="the lines and the pictures of the script" if what == "script" else
                    "the picture, the sound effects and words on objects. The spoken lines are recorded and stay as they are, so never ask for a changed or added spoken line")
        got = self.jobs.ask("answerer", film["slot"], J.answer(case, self.taste), ["decision", "reason"])
        said = str(got["decision"]).strip().lower()  # an unclear word becomes a fix, the cheapest way to be wrong
        choice = next((c for c in ("ship", "fix", "replace") if said.startswith(c)), None) or next((c for c in ("replace", "fix", "ship") if re.search(rf"\b{c}", said)), "fix")
        self.note("decisions.jsonl", film=film["slot"], title=film["idea"]["title"], about=what, found=found, decision=choice, fix=got.get("fix", ""), reason=got["reason"])
        if choice == "fix":
            film.setdefault("fixed", []).append(f"{what}: {got.get('fix') or got['reason']}")
        return choice, str(got.get("fix") or got["reason"])

    # ---- ideas
    def fill(self, group, want):
        """Write ideas for one format, let the picker choose, and keep the ranked rest as spares."""
        slot = next(s for s, c in self.cards.items() if c["group"] == group); card = self.cards[slot]
        taken = [dict(title=i["title"], subject=i["subject"], ending=i.get("ending_device", "")) for i in self.s["used"]]
        self.history = self.past()  # read again each time: another part of the same order may have chosen its ideas meanwhile
        got = self.jobs.ask("ideas", group, J.ideas(card, self.brief, self.taste, max(6, want * 2), taken + [dict(earlier=x[:160]) for x in self.history[-40:]],
                                                    P.world(self.brief["brand"], self.home(card))), ["ideas"])
        ideas = {str(i["id"]): i for i in got["ideas"] if isinstance(i, dict) and all(i.get(k) for k in ("id", "title", "subject", "turn", "ending")) and i.get("fact") in self.brief["facts"]}
        if not ideas:
            raise Fault("The idea writer returned no usable idea")
        past = self.history + [f"{i['title']}: {i['subject']}. {i['turn']} Ends: {i['ending']}" for i in self.s["used"]]
        rows = [dict(i, near=near(i, past)) for i in ideas.values()]
        verdict = self.jobs.ask("picker", group, J.pick(card, rows, self.taste, want), ["verdicts", "ranking"])
        ranked, devices = [], {}
        with self.lock:  # endings already taken in this batch count too, in every format
            for old in self.s["used"] + [i for rows in self.s["pool"].values() for i in rows]:
                device = " ".join(sorted(WORDS(old.get("ending_device", ""))))
                devices[device] = devices.get(device, 0) + 1
        for key in verdict["ranking"]:
            idea = ideas.get(str(key)); v = verdict["verdicts"].get(str(key), {})
            if not idea or not yes(v.get("make", "yes")) or str(v.get("repeat", "new")).lower().startswith("repeat"):
                continue
            device = " ".join(sorted(WORDS(idea.get("ending_device", ""))))
            devices[device] = devices.get(device, 0) + 1
            (ranked if devices[device] <= max(2, len(self.s["films"]) // 5) or not device else []).append(idea)  # at most two films in ten may end in the same kind of way
        self.note("decisions.jsonl", film=group, about="ideas", decision=f"{len(ranked)} of {len(ideas)} kept",
                  reason="; ".join(f"{k}: {v.get('reason', '')}" for k, v in verdict["verdicts"].items() if not yes(v.get("make", "yes")))[:900])
        with self.lock:
            self.s["pool"].setdefault(group, []).extend(ranked); self.save()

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
        with self.lock:
            if not idea:
                if not self.stop:
                    film["state"] = "short"; film["why"] = f"it used up {film['tries']} ideas" if film["tries"] >= TRIES else "no usable idea could be written for it"
                self.save(); return False
            film.pop("post", None)  # a new idea is a new film: its title and caption are written again
            film.update(idea=idea, tries=film["tries"] + 1, state="script", fixes=0, redo=0, note="", fixed=[])
            for old in ("beats", "session", "title", "retell", "way"):
                film.pop(old, None)
            self.s["used"].append(film["idea"]); self.save(); return True

    def ideas(self):
        groups = {}
        for film in self.mine:
            if film["state"] == "idea":
                groups[film["group"]] = groups.get(film["group"], 0) + 1
        def one(g):  # a format whose ideas fail here gets them when its films ask for one
            try:
                self.fill(g[0], g[1])
            except J.Limit as error:
                self.fault(None, error)
            except Exception as error:
                self.fault(next(f for f in self.mine if f["group"] == g[0]), error)
        with ThreadPoolExecutor(self.lanes) as pool:
            list(pool.map(one, [(g, n) for g, n in groups.items() if len(self.s["pool"].get(g, [])) < n]))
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
        """One script, timed from the real voice. Too long or too short goes back to the writer with the numbers, twice at most."""
        card, fix, note = self.cards[film["slot"]], film.get("note", ""), ""
        if fix and film.get("beats"):  # the writer is a new one every time: it gets the script the fix is about
            fix += "\n\nTHE SCRIPT THAT WAS SENT BACK. Keep what worked and change what the note asks:\n" + json.dumps(dict(title=film.get("title"), name_on=film.get("name_on"),
                   beats=[dict(say=b["say"], show=b["show"], feel=b["feel"]) for b in film["beats"]]), ensure_ascii=False, indent=1)
        for _ in range(3):
            got = self.jobs.ask("script", film["slot"], J.script(card, film["idea"], self.brief, self.taste, "\n".join(x for x in (fix, note) if x),
                                                                    P.world(self.brief["brand"], self.home(card)), self.lang, self.photos[card["platform"]]), ["beats", "title"])
            beats = [b for b in got["beats"] if isinstance(b, dict) and b.get("show")]
            if len(beats) < 3 or not any(b.get("say") for b in beats):
                note = "Send at least three beats, each with what is seen, and the narrator's lines."; continue
            words = " ".join(b.get("say") or "" for b in beats)
            name = r"\s+".join(map(re.escape, re.findall(r"[a-z0-9']+", self.brief["brand"].lower())))
            if re.search(r"[\u2013\u2014]|https?://|www\.", words) or re.search(rf"\b{name}\b", " ".join(re.findall(r"[a-z0-9']+", words.lower()))):
                note = "No dashes, no web address and never the brand name in a spoken line."; continue
            if self.lang != "hi":
                for b in beats:
                    b.pop("voice", None)  # only a Hindi script has a second writing for the narrator
            elif any(bool((b.get("say") or "").strip()) != bool(str(b.get("voice") or "").strip()) or (b.get("say") or "").strip() and (not re.search(r"[\u0900-\u097f]", str(b.get("voice", ""))) or re.search(r"[A-Za-z0-9]", str(b.get("voice", "")))) for b in beats):
                note = 'Every spoken beat needs both "say" (Roman letters) and "voice": the same line in Devanagari only, every word, with no Roman letter and no digit. A silent beat has neither.'; continue
            self.afford(beats)
            takes = F.speak(beats, self.cfg.get("voice"), self.cfg.get("speed", 1.1), self.dir / "voice-cache", self.lang)
            timed = F.timed(beats, takes)
            note = F.fits(timed, card["seconds"])
            if not note:
                break
        else:
            raise Fault("The script did not reach a usable length in three tries: " + note)
        with self.lock:
            film.pop("post", None)  # the words changed: the title and caption are written from the new ones
            film.update(beats=timed, title=str(got["title"]), name_on=str(got.get("name_on", "")), facts=[f for f in got.get("facts", []) if f in self.brief["facts"]] or [film["idea"]["fact"]],
                        state="read", note=""); self.save()

    def read(self, films):
        """One young reader and one truth checker for each ten scripts. Plain yes or no, nothing read from the wording."""
        out = {}
        def chunk(part):
            rows = [dict(id=f["slot"], script=[dict(heard=b["say"], seen=b["show"]) for b in f["beats"]]) for f in part]
            facts = [dict(id=f["slot"], script=[dict(said=b["say"], shown=b["show"], **({"read_aloud_as": b["voice"]} if b.get("voice") else {})) for b in f["beats"]], true_things=J.facts_of(self.brief)) for f in part]  # every true thing of the brand: a script may show one it did not list
            with ThreadPoolExecutor(2) as two:
                a = two.submit(self.jobs.ask, "reader", ",".join(f["slot"] for f in part), J.read(rows, self.brief), ["scripts"], kind="reader", blind=True)
                b = two.submit(self.jobs.ask, "truth", ",".join(f["slot"] for f in part), J.truth(facts), ["scripts"], kind="reader", blind=True)
                a, b = a.result(), b.result()
            for f in part:
                r, t = a["scripts"].get(f["slot"], {}), b["scripts"].get(f["slot"], {})
                found = []
                if not yes(r.get("understood")): found.append(f"A 13 year old did not follow it: {r.get('unclear') or r.get('why', '')}. They retold it as: {r.get('retell', '')}")
                if not yes(r.get("like")): found.append(f"A 13 year old would not watch it to the end: {r.get('why', '')}")
                if not yes(r.get("curious")): found.append("The first line did not make the reader curious")
                clean = J.exactly(t.get("unsupported"), "no") and J.exactly(t.get("banned"), "no") and (self.lang != "hi" or J.exactly(t.get("same"), "yes"))  # no answer, or "no, but", is not a pass
                if not clean: found.append(f"Truth or a banned thing: {t.get('problem') or 'the checker gave no clear yes for this script'}")
                out[f["slot"]] = dict(found=found, retell=str(r.get("retell", "")), must=not clean or not yes(r.get("understood")))
            ids = {f["slot"] for f in part}
            for pair in a.get("alike") or []:
                if isinstance(pair, list) and len(pair) >= 3 and pair[0] in ids and pair[1] in ids:
                    out[pair[1]]["found"].append(f"It reads like the same video as {pair[0]}: {pair[2]}. Make that part different")
        with ThreadPoolExecutor(self.lanes) as pool:
            list(pool.map(chunk, [films[i:i + CHUNK] for i in range(0, len(films), CHUNK)]))
        return out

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
                        self.write(film)
                    except Exception as error:
                        self.fault(film, error)
                        if not self.technical(film, error):  # a voice or speech fault is no fault of the idea: the same idea is tried again
                            self.next_idea(film)
            with ThreadPoolExecutor(self.lanes) as pool:
                list(pool.map(one, todo))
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
                v = verdicts[film["slot"]]; film["retell"] = v["retell"]
                if not v["found"]:
                    film["state"] = "build"; return
                if film["fixes"] >= FIXES:
                    self.note("decisions.jsonl", film=film["slot"], title=film["idea"]["title"], about="script", found=v["found"], decision="replace", reason="Two fixes did not clear it")
                    self.next_idea(film); return
                try:
                    if v["must"] and not film["fixes"]:  # a first finding that must be fixed needs no judge: it goes straight back to the writer
                        choice, fix = "fix", " ".join(v["found"])
                        self.note("decisions.jsonl", film=film["slot"], title=film["idea"]["title"], about="script", found=v["found"], decision="fix", reason="A first finding that must be fixed, sent back without asking the answerer")
                    else:
                        choice, fix = self.decide(film, "script", v["found"])
                except J.Limit as error:  # out of jobs: the film stays as it is and is read again on the next start
                    self.fault(film, error); return
                except Exception as error:  # no answer: the finding itself is the fix
                    self.fault(film, error); choice, fix = "fix", " ".join(v["found"])
                if choice == "ship" and not v["must"]:
                    film["state"] = "build"
                elif choice == "replace":
                    self.next_idea(film)
                else:
                    film.update(state="script", fixes=film["fixes"] + 1, note=fix if choice == "fix" else " ".join(v["found"]))
            with ThreadPoolExecutor(self.lanes) as pool:
                list(pool.map(judge, todo))
            self.save()
            if send:
                send([f for f in todo if f["state"] == "build"])
            todo = [f for f in todo if f["state"] in ("script", "read")] + wait

    def held(self, film):
        """A format's first film is written and made alone. Its other films wait until the stage is kept, so their stories are written for what really exists."""
        home = self.home(self.cards[film["slot"]])
        if P.settled(home) or (home / "stage.tsx").is_file():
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
                return F.stage(self.root / "brief.json", key, f"batch-{self.root.name}-{film['slot']}-t{film['tries']}", frames, F.source(desk, first),
                               F.cues_of(desk, frames / F.FPS), desk.parent / "voice.wav", {"stage.tsx": desk / "stage.tsx"},
                               {k: p["row"] for k, p in self.photos[self.cards[film["slot"]]["platform"]].items()})
            except Fault as error:
                if last:
                    raise
                why = str(error) + ("\n\nstage.tsx was put back as it was given to you: it may not be changed. Build what you need in scene.tsx." if changed else "")
                self.jobs.run("scene repair", film["slot"], J.BROKEN.format(error=why), folder=desk, tools=TOOLS, resume=film["session"])

    def look(self, film, desk, key, frames, rounds):
        """Draw the frames the scene writer chose and let it fix what it sees. Returns the build that goes to render."""
        card, folder = self.cards[film["slot"]], None
        for n in range(rounds + 1):
            folder = self.built(film, desk, key, frames)
            if n == rounds:
                break
            try:
                wanted = [f for f in json.loads((desk / "frames.json").read_text(encoding="utf-8-sig"))["look"] if 0 <= int(f) < frames]
            except (OSError, ValueError, KeyError, TypeError):
                wanted = []
            wanted = wanted or sorted({*range(0, frames, max(1, frames // 26)), *[round(b["start_s"] * F.FPS) + 4 for b in film["beats"]]})
            try:
                faults = F.measure(folder, key, frames, card["platform"])
                names = F.draw(folder, key, wanted, desk, card["platform"])
            except Fault as error:  # it builds but breaks while drawing: back to its writer, the round is used
                self.jobs.run("scene repair", film["slot"], J.BROKEN.format(error=error), folder=desk, tools=TOOLS, resume=film["session"]); continue
            words, _ = self.jobs.run("scene look", film["slot"], J.LOOK.format(names=", ".join(names), faults=("\nMEASURED: " + faults + "\n") if faults else ""),
                                     folder=desk, tools=TOOLS, resume=film["session"])
            if words.strip().upper().startswith("DONE"):
                break
        return folder

    def view(self, film, video, cues, folder):
        """A viewer who knows nothing watches the frames, retells, then answers plain questions."""
        card = self.cards[film["slot"]]
        files = F.sheets(video, folder, film["beats"], cues, card["platform"])
        recap, session = self.jobs.run("viewer", film["slot"], J.view_first(files["clip"], str(self.brief.get("language", ""))), kind="reader", folder=folder, tools="Read", blind=True)
        need = ["understood", "liked", "knows_kind", "child", "robot", "other_brand", "money_or_link", "words_cut"]
        got = self.jobs.ask("viewer answers", film["slot"], J.view_second(self.brief.get("kind_words", [self.brief.get("product_kind", "product")])[0], files["buttons"]), need,
                            kind="reader", folder=folder, tools="Read", blind=True, resume=session)
        never = dict(child="a character who looks under 18", robot="a robot or mascot standing for an AI", other_brand="another brand or a famous character",
                     money_or_link="money, a web address or a sales line", words_cut="a caption or the brand name cut off or hidden")
        breakers = {k: J.seen(got[k]) for k in never if J.seen(got[k])}
        must = [f"{x.get('second')} s: {x.get('what')}" for x in got.get("faults") or [] if isinstance(x, dict) and str(x.get("how_bad", "")).lower().startswith("must")]
        found = [f"Never allowed, {never[k]}: {v}" for k, v in breakers.items()] + [f"Picture fault at {m}" for m in must]
        if not yes(got["understood"]): found.append("The viewer did not follow it. They retold it as: " + recap[:500])
        if not yes(got["liked"]): found.append("The viewer would not watch it to the end")
        if not yes(got["knows_kind"]): found.append(f"The viewer could not tell what kind of thing it is about, they said: {got.get('what_is_it', '')}")
        core.write_json(folder.parent / "viewer.json", dict(recap=recap, answers=got, found=found, sound=dict(effects=files["effects"], loudness=files["loudness"])), replace=True)
        return found, bool(breakers), recap

    def make(self, film):
        """The first film of a format builds the stage of that format, alone, and the stage then gets its board. Every later film is played on it from a shot list."""
        home = self.home(self.cards[film["slot"]])
        if not P.settled(home):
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
            return None if self.stop else self.shoot(film, home, False)

    def shoot(self, film, home, first):
        """Voice, scene, frames looked at, render, a blind viewer. Fixed twice at most, then the next idea takes its place."""
        card, att, key = self.cards[film["slot"]], self.folder(film), film["slot"]
        self.shots[key] = (home, first)
        beats = film["beats"]; frames = round(beats[-1]["end_s"] * F.FPS)
        takes = F.speak(beats, self.cfg.get("voice"), self.cfg.get("speed", 1.1), self.dir / "voice-cache", self.lang)
        F.voice(att, beats, takes, self.cfg["voice"] if str(self.cfg.get("voice", "")).startswith("fal:") else "kokoro " + (self.cfg.get("voice") or F.TONGUES[self.lang]["voice"]), self.lang)
        photos = self.photos[card["platform"]]
        desk = att / "desk"
        script = dict(photos=[dict(id=k, file=p["file"], path=p["path"], shows=p["shows"], ratio=p["ratio"]) for k, p in photos.items()], platform=card["platform"], frames=frames, seconds=beats[-1]["end_s"], title=film["title"], brand=self.brief["brand"], brand_name_on=film.get("name_on", ""),
                      look=self.brief.get("recognition_asset", ""), beats=[dict(b, first_frame=round(b["start_s"] * F.FPS), last_frame=round(b["end_s"] * F.FPS) - 1,
                      **({"voice_starts_frame": round(b["say_at"] * F.FPS)} if "say_at" in b else {})) for b in beats])
        way = P.Player(self, film, home, desk, script) if P.ready(home) and not first else None  # a stage with a board: the film is a shot list, not code
        if way:
            way.start()
        elif not (film.get("session") and film.get("first") == first and film.get("way") != "player" and (desk / "scene.tsx").is_file()):  # started again after a stop: the scene that exists is kept, if its stage is still the same one
            shutil.rmtree(desk, ignore_errors=True)  # nothing of an older story may be left in this folder
            example = F.desk(desk, self.brief["brand"], script, None if first else home, self.fine)
            _, film["session"] = self.jobs.run("scene" if first else "scene on stage", key, J.SCENE.format(frames=frames, platform=card["platform"], example=example, stage=(J.FIRST if first else J.NEXT) + (J.FINE if self.fine else "")),
                                               folder=desk, tools=TOOLS)
            film["first"] = first; film["way"] = "code"; self.save()
        rounds = self.cfg.get("looks", 1) if way else LOOKS  # a played film is framed by the player and measured: one look is enough
        while True:
            folder = way.look(rounds) if way else self.look(film, desk, key, frames, rounds)
            video = F.film(folder, key, frames, att / f"video-{film['redo']}.mp4")
            found, breaker, recap = self.view(film, video, F.cues_of(desk, frames / F.FPS), att / "view")
            try:
                choice, fix = ("ship", "") if not found else self.decide(film, "finished film", found)
            except J.Limit:
                raise
            except Exception as error:  # no answer: the findings themselves are the fix
                self.fault(film, error); choice, fix = "fix", "; ".join(found)
            if choice == "ship" and not breaker:
                break
            if choice == "replace" or film["redo"] >= FIXES:
                self.note("decisions.jsonl", film=key, title=film["idea"]["title"], about="finished film", found=found, decision="replace", reason="The answerer chose another idea" if choice == "replace" else "Two fixes did not clear it")
                raise Replaced("Film replaced by the next idea: " + "; ".join(found)[:300])
            if way:
                way.redo(fix if choice == "fix" else "; ".join(found), recap)
            else:
                self.jobs.run("scene redo", key, J.REDO.format(fix=fix if choice == "fix" else "; ".join(found), seen=recap[:900]), folder=desk, tools=TOOLS, resume=film["session"])
            film["redo"] += 1; rounds = 1; self.save()  # counted once the fix was really made
        if first:
            F.keep(home, folder, key)
        if way:
            way.keep()
        (self.root / "films").mkdir(exist_ok=True)
        shutil.copyfile(video, self.root / "films" / (key + ".mp4"))
        self.clean(film)
        with self.lock:
            film.update(state="done", seconds=beats[-1]["end_s"]); self.save()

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
                    if self.next_idea(film):
                        self.settle([film])
                except Exception as error:
                    self.fault(film, error)
                    if not self.stop:
                        film["state"] = "short"

    # ---- the end
    def titles(self):
        done = [f for f in self.mine if f["state"] == "done" and not f.get("post")]
        for i in range(0, len(done), 20):
            part = done[i:i + 20]
            rows = [dict(id=f["slot"], platform=f["platform"], working_title=f["title"], happens=f.get("retell") or f["idea"]["ending"], lines=[b["say"] for b in f["beats"] if b["say"]]) for f in part]
            got = self.jobs.ask("titles", "all", J.titles(rows, self.brief), ["films"], kind="reader")["films"]
            clean = lambda t: re.sub(r"\s+", " ", re.sub(r"https?://\S+|www\.\S+", "", re.sub(r"\s*[\u2013\u2014]\s*", ", ", str(t)))).strip()
            for f in part:
                row = got.get(f["slot"], {})
                f["post"] = dict(title=clean(row.get("title") or f["title"])[:95], description=clean(row.get("description", "")),
                                 hashtags=[h for h in dict.fromkeys(clean(x).lower() for x in row.get("hashtags") or []) if re.fullmatch(r"#[a-z0-9_]+", h)][:3])
        self.save()

    def report(self, t0):
        import batch_report
        return batch_report.write(self, t0)

    def go(self):
        t0 = time.time()
        (self.dir / "stop").unlink(missing_ok=True)  # a stop asked for an earlier sitting is over
        (self.root / "films").mkdir(exist_ok=True)
        try:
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
