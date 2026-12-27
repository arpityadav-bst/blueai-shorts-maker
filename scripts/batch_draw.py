"""Several films drawn by one writer in one job, and a batch that ends after the first drawing.

With "batch_draw": 2 or 3 the first shot lists of so many films of one setting are written together: the rules, the board and the example are read once.
From there each film goes on alone: its list is checked by the computer, and it gets its own look, its own viewers, its own mending and a writer's session of its own.
A film whose list is missing from the answer is drawn alone, as ever."""
import json, shutil, threading
import core, batch_film as F, batch_jobs as J, batch_mend, batch_paint, batch_play as P, batch_setting

SEVERAL = """

----- NOT ONE FILM BUT {n}
Everything above holds for each of these films by itself. The script above is the one of film "{first}". Below are the others, to be staged on the same stage with the same rules.
{others}

They are {n} different films that the same person may see one after the other. Stage each as well as if it were the only one, from its own script: its own first picture, its own way of moving the camera, its own poses. Never carry one film's staging over to another.

Answer with one JSON object and nothing else: {{"films": {{{shape}}}}}, where each "..." is one whole shot list in the shape described above."""


def able(batch, film, home):
    """Whether this film's next step is a first shot list on a setting with a board."""
    desk = batch.folder(film) / "desk"; seen = film.get("changed") or film.get("seen") or film.get("review")
    return (not batch.paint and P.ready(home) and not film.get("first") and not film.get("change") and not film.get("rework") and bool(film.get("beats"))
            and not (seen and film.get("way") == "code") and not (film.get("way") == "player" and (desk / "shots.json").is_file()))


def together(batch, films, home):
    """One job, one shot list for each film. Every list is saved at once, so a stop costs none of them."""
    writers = []
    for film in films:
        batch_setting.mark(film, home); desk = batch.folder(film) / "desk"
        writers.append(P.Player(batch, film, home, desk, batch_mend.script_of(batch, film)))
    first, *rest = writers
    prompt = first.whole() + SEVERAL.format(n=len(films), first=first.key, others="\n\n".join(f'FILM "{w.key}"\n{w.own()}' for w in rest), shape=", ".join(f'"{w.key}": ...' for w in writers))
    room = batch.dir / "drawn-together" / first.key; room.mkdir(parents=True, exist_ok=True)
    got, _ = P.asked(batch, "shots", ",".join(w.key for w in writers), prompt, room, fixed=first.fixed(), form=False)
    lists = got.get("films") if isinstance(got.get("films"), dict) else {}
    for w in writers:
        one = lists.get(w.key)
        if not isinstance(one, dict) or not isinstance(one.get("things"), dict) or not isinstance(one.get("beats"), list) or not one["beats"]:
            batch.note("faults.jsonl", film=w.key, fault="The writer of several films left this one out, so it is drawn alone", trace=""); continue
        core.clear(w.desk); w.desk.mkdir(parents=True); core.write_json(w.desk / "shots.json", one, replace=True)
        with batch.lock: w.film.update(way="player", session=None); batch.save()  # two films never share a writer's session: each begins its own with its own list


class Gather:
    """Takes every film whose script passed and sends it on: alone, or with others of its setting when the run draws several at once. A film that waits here holds no seat."""

    def __init__(self, batch, pool):
        self.batch, self.pool, self.n, self.gone, self.rows = batch, pool, 0 if batch.build["own_pace"] else int(batch.build["batch_draw"] or 0), set(), {}  # a film that goes its own way waits for no other film's script

    def send(self, films):
        with self.batch.lock:
            for film in films:
                self.gone.add(film["slot"]); home = None
                if self.n > 1:
                    home = batch_setting.of(self.batch, film)
                    if not able(self.batch, film, home): home = None
                if home is None: self.pool.submit(self.batch.lane, film)
                else: self.rows.setdefault((home, P.dress(film, self.batch.folder(film) / "desk", self.batch.build)["life"]), []).append(film)
        self.flush()

    def flush(self, last=False):
        """Full groups go. A rest goes when no other film of its format is still on its way to a script."""
        with self.batch.lock:
            for (home, life), rows in self.rows.items():
                while rows:
                    coming = any(f["group"] == rows[0]["group"] and f["slot"] not in self.gone and f["state"] in ("idea", "script", "read") for f in self.batch.mine)
                    if len(rows) < self.n and coming and not last: break
                    some = rows[:self.n]; del rows[:self.n]; ready = threading.Event()
                    for i, film in enumerate(some): self.pool.submit(self.one, film, some if i == 0 else None, home, ready)

    def one(self, film, group, home, ready):
        if group:
            try:
                if len(group) > 1:
                    with self.batch.seats:
                        if not self.batch.stop:
                            for one in group: self.batch.voiced(one)  # the shot lists are cut to the real voice
                            together(self.batch, group, home)
            except J.Limit as error:
                self.batch.fault(film, error)
            except Exception as error:  # nothing is lost: each film is drawn alone
                self.batch.note("faults.jsonl", film=",".join(f["slot"] for f in group), fault=f"They could not be drawn together, so each is drawn alone: {type(error).__name__} {str(error)[:900]}", trace="")
            finally:
                ready.set()
        else:
            ready.wait()
        self.batch.lane(film)


# ---- "until": "drawn"
def only_played(batch):
    """A run that ends after the first drawing takes only films that are played from a shot list on a setting with a board. Said before any job."""
    bad = [f["slot"] for f in batch.mine if f["state"] not in ("done", "drawn") and (batch.paint or f.get("first") or not P.ready(batch_setting.of(batch, f)) or f.get("way") == "code" and (f.get("changed") or f.get("seen") or f.get("review")))]
    core.check(not bad, f'"until": "drawn" ends a film after its first shot list, and {", ".join(bad)} would not be played from one (a setting without a board, a format\'s first film, a film drawn in code or bought clips). Take the line out of batch.json, or leave these films out with --only')


def first_drawing(batch, film, way):
    """The film as its first list draws it, before any look: first-drawing.mp4. Never a name that begins with video-, which would count as a watched version."""
    folder = way.built(); frames = way.script["frames"]
    F.film(folder, film["slot"], frames, batch.folder(film) / "first-drawing.mp4")
    with batch.lock: film["state"] = "drawn"; batch.save()


def answer(batch):
    return dict(state="PAUSED" if batch.paused else "STOPPED" if batch.stop else "DRAWN", **({"fault": batch.stop} if batch.stop else {}),
                films={f["slot"]: str(batch.folder(f) / "first-drawing.mp4") if f["state"] == "drawn" else f"not drawn: {f['state']}" for f in batch.mine},
                next='Nobody looked at these drawings. Take "until" out of batch.json and start the same command again: each film goes on from its own list')
