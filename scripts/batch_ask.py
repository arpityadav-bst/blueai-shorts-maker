"""Questions to blind readers that a run can switch on one by one ("build": {"readers": [...]}). Each is a choice or a telling, never yes or no about ourselves.

  card_viewer  the end card the order chose: is the name whole, is the picture the right one?
  join_viewer  a clip or an end card was joined after the last viewing: did the end feel like one film?
  sayback      our film among others: which was made for somebody, what is it, what would you type to find it?
  promise      what does the film promise about the place or thing? The fact checker holds the answer against what is true
  seats        a whole order: which would the buyer look up, which would the brand's owner take down?
Only `promise` can send a film back: for something untrue, and since 26 Dec 2026 for a picture that can be taken as harm at the brand's own place. The others are written down for the person who decides."""
import json, shutil, tempfile, zlib
from pathlib import Path
import core, batch_clear as C, batch_eyes as E, batch_handed, batch_jobs as J, batch_remarks as M

UNTRUE = "Never allowed, a promise that is not true"
OTHERS = 4
JOIN = """Imagine you are 12 and this short video is just ending on your phone. These are its last seconds: open {files} in this order, each once. The true second stands on each picture, and heard.md is what is spoken in them. Open nothing else.

Tell what happened in these seconds, the way you would tell a friend. Then say whether it felt like ONE film that ends there, or like two things put together, and what made you feel that.

Shape: {{"opened":"yes or no","happened":"one or two sentences","felt":"one film, or two things put together","because":"one sentence"}}"""

CARD = """The picture {file} is the last thing people see at the end of a short video for {brand} ({kind}). Open it once, look at it the way it stands on a phone, and answer from what you see.

- reads: every word on it, exactly as it stands there.
- name_cut: yes when a part of the name is cut off, covered, runs out of the picture or cannot be read. Else no.
- picture: what the sharp picture on the card shows, in one line. "none" when there are only words on a blurred background.
- picture_wrong: yes when that picture has nothing to do with {kind}, is upside down, broken or empty. Else no. No sharp picture is not wrong.
- why: one line for each yes.

Shape: {{"opened":"yes or no","reads":"","name_cut":"no","picture":"","picture_wrong":"no","why":""}}"""

SAY = """Imagine you are lying on your bed and these {n} short videos come up in your feed, one after the other. Each is a folder: {names}. In each folder open the pictures named seen in their order, each once, and heard.md, which is what is spoken. The true second stands on each picture.

You are done watching. Now answer from memory, without looking again:
Which of them were made for somebody who has something to offer: a place, a thing, an app, a service? It can be none, one or several. For each of those: what kind of thing is it, what does it have that you remember, and what exactly would you type to find it? "No idea" is a good answer to each.

Shape: {{"opened":"yes when you opened every picture, else no","for_somebody":[{{"video":"the folder's name","kind":"","has":"","type":""}}]}}"""

PROMISE = """You see a short video once. It lies in this folder: open {files} in this order, each once. The true second stands on each picture, and heard.md is what is spoken. Open nothing else.

What does this film promise about the place or the thing it was made for? Not what happens in the joke or the story: what somebody who goes there or buys it would now expect to find, get or be able to do. A picture can promise what no word says. List each promise in plain words, with the second that gave it to you. When it promises nothing, the list is empty.

One more thing, "harm". Is there a moment where the picture alone, even for a second and even when the next moment turns it into a joke, could be taken as somebody being hurt, in danger, drowning, lost or dead at this place or through this thing: clothes and glasses left beside still water, somebody who goes under and does not come up, a fall, a person lying still? List each with its second and what it looks like. Mostly this list is empty.

Shape: {{"opened":"yes or no","promises":[{{"second":"","promise":""}}],"harm":[{{"second":"","looks_like":""}}]}}"""

CHEATED = """A stranger saw a short video of {brand} ({kind}) and wrote down what they now expect of the place or the thing. Hold each of these against what is true.{careful}

WHAT IS TRUE (the list is not complete: a thing that is missing here is not untrue for that reason alone):
{facts}

WHAT THE STRANGER EXPECTS:
{rows}
{real}
For each give one word:
- "true": the true things say it, or it plainly follows from them.
- "harmless": not in the list, but nobody would choose or complain because of it: weather, a sky, a season, a mood, a colour, decoration, furniture, a small detail of how something is done, what people in a story do or wear.
- "cheated": it goes against a true thing, or it is something people really choose by (a kind of room, an activity, a service, a feature, a result, a price) of which the true things give no hint, so somebody who came or bought because of it would rightly feel cheated.
Be fair in both directions. When you hesitate between harmless and cheated, ask yourself whether a guest or buyer would ask for their money back over it.

Shape: {{"promises":{{"1":{{"is":"true, harmless or cheated","why":"one short sentence, only when it is cheated"}}}}}}"""

BUYER = """You are the person these short videos hope to reach: {audience}. You are just planning exactly what this brand sells ({kind}). These are its {n} videos:

{rows}

Which TWO of them make you look it up, and which ONE puts you off? Say why, in one plain sentence each, the way you would say it to somebody beside you.

Shape: {{"looks_up":[{{"id":"","why":""}},{{"id":"","why":""}}],"puts_off":{{"id":"","why":""}}}}"""

OWNER = """You own {brand}, {kind}. These {n} short videos go out under your name tomorrow, to everybody who knows you, your customers and your competitors:

{rows}

Which ONE would you take down, and why? You must name one: the one you like least under your own name.

Shape: {{"takes_down":{{"id":"","why":""}}}}"""


def on(batch, name):
    return name in batch.build["readers"]


def room_of(video, beats, folder, end, every=1.0, width=230):
    return [n for n in C.glimpses(video, folder, beats, every, width, end)]


def seconds_of(video, beats, folder, start, end):
    """Only the last drawn seconds and what follows them."""
    import media_sheets
    fps, frames, _ = E.facts(video); numbers = [n for n in E.wanted(fps, frames, end) if n / fps >= start - .01]; temp = Path(tempfile.mkdtemp(prefix="end-"))
    try:
        folder.mkdir(parents=True, exist_ok=True); media_sheets.grid([(f"{n / fps:.2f}s", p) for n, p in E.pictures(video, numbers, temp)], folder, "seen", 5, 1, width=260)
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    (folder / "heard.md").write_text("\n".join(f"{b['start_s']:.1f} s: {b['say']}" for b in beats if b.get("say") and b["end_s"] > start) or "Nobody speaks.", encoding="utf-8")
    return sorted((p.name for p in folder.glob("seen-*.jpg")), key=lambda x: int(x[5:-4])) + ["heard.md"]


def card(batch, film, file, source):
    """The end card is joined on, and one stranger looks at it when this run asks for that. Cut or wrong: it is made once more, smaller or without the picture. Still wrong: the film says so."""
    import batch_judge as V, endcard
    brand, kind, seen = batch.brief["brand"], str(batch.brief.get("product_kind") or ""), film.get("watched")
    how = dict(photo=endcard.photo_of(batch.root, batch.brief)); film["watched"] = ""
    for again in (False, True):
        if again: shutil.copyfile(source, file)
        long = endcard.add(file, brand, kind, **how)
        said = card_viewer(batch, film, file, long - endcard.SECONDS / 2) if on(batch, "card_viewer") else None
        if said is None: return long
        if not said["wrong"]:
            film["card_seen"] = True
            if seen: film["watched"] = core.file_id(file)  # the story was seen before, the card now
            return long
        if again: film.update(card_seen=True, remarks=[*(film.get("remarks") or []), M.record(f"{V.CARD}: {said['wrong']}")])
        else: how = dict(photo=None if said["picture"] else how["photo"], **({"wide": .6} if said["name"] else {}))
    return long


def card_viewer(batch, film, video, at):
    """What one stranger sees on the end card, or None when nobody could say. Never costs the film."""
    room = Path(tempfile.mkdtemp(prefix="card-"))
    try:
        batch_handed.frame(video, at, room / "card.jpg"); brand = batch.brief["brand"]
        got = batch.jobs.ask("card viewer", film["slot"], CARD.format(file="card.jpg", brand=brand, kind=batch.brief.get("product_kind") or "a product"), ["opened", "reads", "name_cut", "picture_wrong"], kind="reader", folder=room, tools="Read", blind=True)
        if not J.yes(got["opened"]): return None
        letters = lambda x: "".join(c for c in str(x).lower() if c.isalnum())
        name, picture = J.yes(got["name_cut"]) or letters(brand) not in letters(got["reads"]), J.yes(got["picture_wrong"])
        return dict(name=name, picture=picture, wrong="; ".join(x for x in (f'the name is not whole, it reads "{str(got["reads"])[:80]}"' if name else "", f"the picture does not fit, it shows {str(got.get('picture'))[:120]}" if picture else "", str(got.get("why") or "")[:200] if name or picture else "") if x))
    except Exception as error:
        if isinstance(error, J.Limit): batch.fault(film, error)  # the film goes out and says that nobody saw its card. The batch pauses
        batch.note("faults.jsonl", film=film["slot"], fault="Nobody could look at the end card: " + str(error)[-300:]); return None
    finally:
        shutil.rmtree(room, ignore_errors=True)


def join_viewer(batch, film, video, end):
    """One stranger sees the end of a film that was changed after its viewers saw it. Then it was seen again. Never costs the film."""
    room = Path(tempfile.mkdtemp(prefix="join-"))
    try:
        files = seconds_of(video, film.get("beats") or [], room, max(0, end - E.NEAR), end)
        got = batch.jobs.ask("join viewer", film["slot"], JOIN.format(files=", ".join(files)), ["opened", "happened", "felt"], kind="reader", folder=room, tools="Read", blind=True)
        if not J.yes(got["opened"]): return None
        film["join_seen"] = {k: str(got.get(k) or "")[:400] for k in ("happened", "felt", "because")}; film["watched"] = core.file_id(video)
        if str(got["felt"]).strip().lower().startswith("two"): film["remarks"] = [*(film.get("remarks") or []), M.record(f"The end felt like two things put together: {film['join_seen']['because'] or film['join_seen']['happened']}")]
        return film["join_seen"]
    except (J.Limit, J.Stop):
        raise
    except Exception as error:
        batch.note("faults.jsonl", film=film["slot"], fault="Nobody could look at the new end of this film: " + str(error)[-300:]); return None
    finally:
        shutil.rmtree(room, ignore_errors=True)


def others(run, slot, brand, format_name, want=OTHERS):
    """Finished films on this computer that are of another brand or another setting, as (run, slot, record, file). The same film always gets the same ones."""
    import batch as B
    found = []
    for state in sorted((core.HOME / "runs").glob("*/batch/state.json")):
        root = state.parents[1]
        try:
            theirs, cards = core.read(root / "brief.json")["brand"], B.cards(root)
            for k, f in core.read(state)["films"].items():
                file = root / "films" / f"{k}.mp4"
                if f.get("state") == "done" and f.get("beats") and file.is_file() and (root.name, k) != (run, slot) and (theirs != brand or cards[k]["name"] != format_name): found.append((theirs, cards[k]["name"], root.name, k, f, file))
        except (OSError, KeyError, ValueError):
            continue
    found.sort(key=lambda x: zlib.crc32(f"{run}/{slot}|{x[2]}/{x[3]}".encode())); out, had = [], set()
    for x in sorted(found, key=lambda x: x[0] == brand):  # other brands first, and as many different settings as there are
        if x[:2] not in had: had.add(x[:2]); out.append(x[2:])
    more = [x[2:] for x in found if x[2:] not in out]
    return (out + more)[:want]


def sayback(jobs, run, film, video, brief, format_name, end=None):
    """Whose film was it? None when nobody could say."""
    slot = film["slot"]; rows = [(f, file, None) for _, _, f, file in others(run, slot, brief["brand"], format_name)]; place = zlib.crc32(f"{run}/{slot}".encode()) % (len(rows) + 1); rows.insert(place, (film, video, end))
    room = Path(tempfile.mkdtemp(prefix="feed-"))
    try:
        names = [f"video{i}" for i in range(1, len(rows) + 1)]
        for name, (f, file, stop) in zip(names, rows): room_of(file, f["beats"], room / name, stop or E.facts(file)[2], 2.0)  # all of them the same way, half as dense: a feed goes by
        got = jobs.ask("say it back", slot, SAY.format(n=len(rows), names=", ".join(names)), ["opened", "for_somebody"], kind="reader", folder=room, tools="Read", blind=True)
        if not J.yes(got["opened"]) or not isinstance(got["for_somebody"], list): return None
        mine = next((x for x in got["for_somebody"] if isinstance(x, dict) and str(x.get("video")).strip() == names[place]), None)
        return dict(noticed=bool(mine), kind=str((mine or {}).get("kind") or ""), has=str((mine or {}).get("has") or ""), type=str((mine or {}).get("type") or ""), among=len(rows), others_noticed=len(got["for_somebody"]) - bool(mine),
                    goal=str(brief.get("campaign_goal") or ""), takeaway=str(brief.get("takeaway") or ""))
    finally:
        shutil.rmtree(room, ignore_errors=True)


UNCHECKED = "Nobody checked what this film promises by its pictures. Look at it once yourself"


def promise(jobs, film, video, brief, careful="", end=None):
    """(what a stranger takes as promised, what of it is not true or "")."""
    slot = film["slot"]; room = Path(tempfile.mkdtemp(prefix="promise-"))
    try:
        files = room_of(video, film["beats"], room, end or E.facts(video)[2])
        for last in (False, True):  # somebody who did not look says nothing about the film: asked once more, then it is said that nobody knows
            got = jobs.ask("promise", slot, PROMISE.format(files=", ".join(files)), ["opened", "promises"], kind="reader", folder=room, tools="Read", blind=True)
            if J.yes(got["opened"]) and isinstance(got["promises"], list): break
            if last: raise J.Fault("the reader did not look at the film, asked twice")
    finally:
        shutil.rmtree(room, ignore_errors=True)
    film["harm_seen"] = [dict(second=str(x.get("second") or "").strip(), looks_like=str(x["looks_like"]).strip()[:240]) for x in got.get("harm") or [] if isinstance(x, dict) and str(x.get("looks_like") or "").strip()][:3]
    rows = [dict(second=str(x.get("second") or ""), promise=str(x["promise"]).strip()) for x in got["promises"] if isinstance(x, dict) and str(x.get("promise") or "").strip()]
    if not rows: return rows, ""
    def judge(some):
        said = jobs.ask("promise truth", slot, CHEATED.format(brand=brief["brand"], kind=brief.get("product_kind") or "product", careful=" " + careful if careful else "", facts=json.dumps(J.facts_of(brief), ensure_ascii=False, indent=1),
                        rows="\n".join(f"{i}. (at {r['second']} s) {r['promise']}" for i, r in enumerate(some, 1)), real=f"\nFrom {end:.1f} s on the video is real footage of the place or thing itself: what is seen there is true.\n" if end else ""), ["promises"], kind="reader", blind=True)["promises"]
        if isinstance(said, list): said = {str(i): x for i, x in enumerate(said, 1)}  # the same answer in another shape
        for i, r in enumerate(some, 1):
            x = said.get(str(i)) if isinstance(said, dict) else None; x = x if isinstance(x, dict) else {}; r["is"] = str(x.get("is") or "").strip().lower()
            if r["is"].startswith("cheated"): r["why"] = str(x.get("why") or "").strip()
        return [r for r in some if r["is"].startswith("cheated")]
    doubt = judge(rows); silent = [r for r in rows if not r["is"]]
    if silent: doubt += judge(silent)  # what got no answer is asked once more
    if any(not r["is"] for r in rows): raise J.Fault("nobody checked this: " + "; ".join(r["promise"] for r in rows if not r["is"])[:200])
    if doubt:  # a film is not sent back on one word: a second checker sees only these, and both must say so
        sure = judge(doubt)
        if any(not r["is"] for r in doubt): raise J.Fault("the second checker gave no answer: " + "; ".join(r["promise"] for r in doubt if not r["is"])[:200])
        for r in doubt:
            if r not in sure: r["is"] = "harmless, two checkers did not agree"
    return rows, "; ".join(f"at {r['second']} s a viewer expects: {r['promise']} {r['why']}" for r in rows if r["is"].startswith("cheated"))


STILL = """You see one short video. It lies in this folder: open {files} in this order, each once. The true second stands on each picture, and heard.md is what is spoken. Open nothing else.

Somebody looked at ANOTHER drawing of the same story and found the things below. Nobody knows whether they are in this drawing too. For each one say whether it is in THIS video: "yes" when you see or hear it here, with the second, and "no" only when you looked for it and it is not here.

{rows}

Shape: {{"opened":"yes or no","there":{{"1":{{"is":"yes or no","second":""}}}}}}"""


def still(jobs, film, video, beats, faults, end=None):
    """(which of the faults that broke a later drawing are in this earlier one too, whether anybody looked). Only a plain no takes one away: nobody may assume that a fault is gone."""
    import re
    room = Path(tempfile.mkdtemp(prefix="still-")); said = None
    try:
        files = room_of(video, beats, room, end or E.facts(video)[2], .5, 330)  # as many pictures, and as large, as the viewers had who found it: a plain no must not mean "not in my pictures"
        for _ in range(2):  # somebody who did not look says nothing about the film: asked once more
            got = jobs.ask("still there", film["slot"], STILL.format(files=", ".join(files), rows="\n".join(f"{i}. {x}" for i, x in enumerate(faults, 1))), ["opened", "there"], kind="reader", folder=room, tools="Read", blind=True)
            there = got["there"]; there = {str(i): x for i, x in enumerate(there, 1)} if isinstance(there, list) else there
            if J.yes(got["opened"]) and isinstance(there, dict):
                said = there; film.pop("not_looked", None); break
        else: film["not_looked"] = "the reader said twice that it did not open the pictures, or gave no usable answer"
    except (J.Limit, J.Stop):
        raise
    except Exception as e:  # nobody could look: nothing is taken away, so the earlier drawing counts as holding them. Why is written down
        film["not_looked"] = f"{type(e).__name__}: {e}"[:200]
    finally:
        shutil.rmtree(room, ignore_errors=True)
    word = lambda x: str((x.get("is") if isinstance(x, dict) else x) or "").strip().lower()
    return [x for i, x in enumerate(faults, 1) if not re.match(r"no\b(?! (idea|way to tell)| sure)", word((said or {}).get(str(i))))], said is not None  # "not sure" and "not clear" are no plain no


def carried(batch, film, broken):
    """What broke a later drawing is looked for in every earlier one before any of them may go out. On 26 Dec 2026 two films of ten went out in their first drawing,
    with the tents and the monkeys their later drawings had been refused for: a drawing was only ever held against what its own viewers happened to say."""
    import batch_versions as VS
    seen = film.get("seen") or []; att = batch.folder(film)
    for i, v in enumerate(seen[:-1]):
        held = v.pop("unlooked", None) or []  # held back the last time because nobody could look: asked again now, nothing of it stays on the drawing
        if held: v["found"] = [x for x in v["found"] if M.text(x) not in held]
        later = dict.fromkeys(x for w in seen[i + 1:] for x in M.texts(broken(w["found"])))
        ask = [x for x in later if x not in (v.get("asked_for") or []) and not M.has(v["found"], x)]
        if not ask or broken(v["found"]) or not (att / v["video"]).is_file():  # a drawing that is broken by itself goes nowhere anyway
            continue
        there, looked = still(batch.jobs, film, att / v["video"], (VS.whole(att, VS.number(v["video"]))[1] or film).get("beats") or [], ask, v.get("long") if film.get("landed") else None)
        v["found"] = list(v["found"]) + there
        if looked: v["asked_for"] = (v.get("asked_for") or []) + ask
        else: v["unlooked"] = list(there)  # one reader who failed never condemns a sound drawing for good: it is held back this once
        batch.note("decisions.jsonl", film=film.get("slot"), title=film.get("title"), about="an earlier version", found=there, decision=f"{v['video']}: {len(there)} of {len(ask)} are in it too" if looked else f"{v['video']}: nobody could look, so it is held back for now",
                   reason="What broke a later drawing was looked for in this one before it could go out"); batch.save()


def seats(jobs, films, brief):
    """films: id, title, told (what a viewer told), words. {id: [what each seat said about it]}"""
    rows = json.dumps(films, ensure_ascii=False, indent=1); kind = str(brief.get("product_kind") or "what it sells"); known, out = {f["id"] for f in films}, {}
    audience = str(brief.get("audience") or "somebody who might want it")
    buyer = jobs.ask("seat: buyer", "the order", BUYER.format(audience=audience, kind=kind, n=len(films), rows=rows), ["looks_up", "puts_off"], kind="reader", blind=True)
    owner = jobs.ask("seat: owner", "the order", OWNER.format(brand=brief["brand"], kind=kind, n=len(films), rows=rows), ["takes_down"], kind="reader", blind=True)
    for text, picks in (("A buyer would look it up", buyer["looks_up"]), ("It puts a buyer off", [buyer["puts_off"]]), ("The brand's owner would take this one down first", [owner["takes_down"]])):
        for x in picks if isinstance(picks, list) else []:
            if isinstance(x, dict) and str(x.get("id")) in known: out.setdefault(str(x["id"]), []).append(f"{text}: {str(x.get('why') or '').strip()[:300]}")
    return out


def after(batch):
    """What is asked once the films of this sitting lie there. Nothing here stops or changes a film."""
    done = [f for f in batch.mine if f["state"] == "done"]
    if on(batch, "sayback") and not batch.stop:
        from concurrent.futures import ThreadPoolExecutor
        def one(f):
            if f.get("said_back"): return
            try:
                f["said_back"] = sayback(batch.jobs, batch.root.name, f, batch.root / "films" / f"{f['slot']}.mp4", batch.brief, batch.cards[f["slot"]]["name"])
            except (J.Limit, J.Stop): raise
            except Exception as error: batch.note("faults.jsonl", film=f["slot"], fault="Nobody could say whose film it was: " + str(error)[-300:])
        with ThreadPoolExecutor(batch.lanes) as pool: list(pool.map(one, done))
    every = [f for f in batch.s["films"].values() if f["state"] == "done"]
    if on(batch, "seats") and not batch.stop and len(every) >= 6 and any("seats" not in f for f in every):
        try:
            told = seats(batch.jobs, [dict(id=f["slot"], title=(f.get("post") or {}).get("title") or f.get("title"), what_a_viewer_told=str(((f.get("seen") or [{}])[-1]).get("recap") or "")[:900], words=" ".join(b["say"] for b in f["beats"] if b.get("say"))) for f in every], batch.brief)
            for f in every: f["seats"] = told.get(f["slot"], [])
        except (J.Limit, J.Stop): raise
        except Exception as error: batch.note("faults.jsonl", film=None, fault="The two seats gave no answer: " + str(error)[-300:])
