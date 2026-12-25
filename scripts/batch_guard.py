"""Two guards for a film that is worked on again (26 Dec 2026).

A liked film was told anew: its strongest joke got lost, one remark after the other was mended by taking something away, strangers understood less of it, and it went
out all the same, because the remake had only ever been looked at beside its own versions. So:
  1. before the first mending somebody who does not write the film names the moment that carries it, and what has to be seen before it. Whoever mends is told to keep both,
     and a new script without them goes back to its writer once
  2. a film that was told anew is looked at beside the film it should replace. It goes out only when it wins. Else the film from before stays, the new one is kept,
     and `shorts.py other RUN SLOT` puts it in its place when the person wants it all the same."""
import json, shutil, zlib
import batch_jobs as J, batch_remarks as M, batch_versions as VS

KEPT = "The new telling lost against the film from before"
HEART = """Read this short video, beat by beat. It will be worked on, and the one moment that carries it must not get lost on the way.

ITS IDEA
{idea}

ITS BEATS
{beats}

"moment": the one thing SEEN in it that makes somebody laugh, feel something or send it on. One plain sentence that somebody could draw from.
"before": what has to be seen before that moment so that it works: what sets it up, makes the viewer wait for it, or gives it its meaning. One or two things at most, each a picture. Empty when it works alone.
Name only what stands in the beats. A sign, a logo or the brand's name is never the moment.

Shape: {{"moment":"","before":""}}"""
LOST = """A short video was written again. Is what carried it still in the new script?

THE MOMENT THAT CARRIES IT: {moment}
WHAT HAS TO BE SEEN BEFORE IT: {before}
{wish}
THE SCRIPT BEFORE, beat by beat
{old}

THE NEW SCRIPT, beat by beat
{beats}

Another place, another angle or other words are fine, and so is another picture that does the same job. Think of somebody who sees the film once, on a phone, and knows neither script: would they get it as surely as from the script before? It is lost when the picture is gone, when it is smaller, shorter or covered so that they may miss it, when they can no longer tell what it is (a photo that no longer looks like a photo), when only the voice still tells it, or when the moment now comes before what has to be seen first.

Shape: {{"moment_there":"yes or no","before_there":"yes, no or none","missing":"what is gone, harder to see or in the wrong order, in one plain sentence, or empty"}}"""


def told(beats):
    return "\n".join(f"{i}. Seen: {b.get('show')}" + (f" Said: \"{b['say']}\"" if b.get("say") else "") + (f" Written: \"{b['written']}\"" if b.get("written") else "") for i, b in enumerate(beats, 1))


def asked(batch, film, role, prompt, need):
    """One reader's answer, or nothing: a reader that fails never costs a film."""
    try:
        return batch.jobs.ask(role, film["slot"], prompt, need, kind="reader", blind=True)
    except (J.Limit, J.Stop):
        raise
    except Exception as error:
        batch.note("faults.jsonl", film=film["slot"], fault=f"Nobody answered ({role}): " + str(error)[-200:]); return {}


def heart(batch, film):
    """What carries this film, named once, from its beats as they were before anybody mended it."""
    if not film.get("heart") and film.get("beats"):
        got = asked(batch, film, "heart", HEART.format(idea=json.dumps({k: v for k, v in film["idea"].items() if k in ("title", "subject", "want", "turn", "ending", "saying") and v}, ensure_ascii=False), beats=told(film["beats"])), ["moment"])
        if str(got.get("moment") or "").strip(): film["heart"] = dict({k: str(got.get(k) or "").strip()[:400] for k in ("moment", "before")}, script=told(film["beats"]))
    return film.get("heart")


def keep(batch, film):
    """The same for everybody who mends, or nothing when nobody could name it."""
    had = heart(batch, film)
    if not had: return ""
    return ("\n\nWHAT CARRIES THIS FILM, named before anybody changed it. Make it plainer, bigger or longer when somebody stumbled over it. Never take it out, never put something else in its place and never show it before what prepares it. Only a wish of the person this film is for, or something that must never be shown, goes before this:\n- the moment: "
            + had["moment"] + (f"\n- what has to be seen before it: {had['before']}" if had["before"] else ""))


def lost(batch, film, beats):
    """What a new script lost of it, in words for its writer. Asked once: what is still missing after that is written down and the script goes on to its readers."""
    had = film.get("heart")
    if not had: return ""
    got = asked(batch, film, "heart check", LOST.format(moment=had["moment"], before=had["before"] or "nothing", old=had.get("script") or "(not kept)", wish=f"\nTHE PERSON THIS FILM IS FOR WANTS: {film['wish']}\nWhat this wish itself takes away is not lost: answer yes there.\n" if film.get("wish") else "", beats=told(beats)), ["moment_there"])
    gone = [k for k in ("moment", "before") if str(got.get(k + "_there") or "").strip().lower().startswith("no") and not str(got.get(k + "_there")).strip().lower().startswith("none") and had[k]]
    if not gone: return ""
    batch.note("decisions.jsonl", film=film["slot"], title=film.get("title"), about="what carries it", decision="back to its writer", reason=str(got.get("missing") or "")[:400])
    return "Your new script lost what carries this film, or shows it less clearly than before: " + " / ".join(had[k].rstrip(".") for k in gone) + f". {str(got.get('missing') or '').strip()[:300]} Write it again with that in it, seen and in its order."


FIELDS = ("seconds", "post", "way", "first", "landed", "dress", "changed", "watched", "remarks", "setting", "landing", "held")


def pack(att, film, video, name, words, **more):
    """A finished film with everything it was made from, so that it can be put back whole."""
    home = VS.keep(att, film, name, long=more.get("seconds", film.get("seconds"))); shutil.copyfile(video, home / "film.mp4")
    return json.loads(json.dumps(dict(folder=f"versions/{name}", review=True, had={**{k: film.get(k) for k in (*FIELDS, *words)}, **more})))


def stays(batch, film, good):
    """Whether the film from before stays out, because the one told anew did not win against it. Nine readers, not three: on the film this was built for three were once 2 to 1 for the wrong one, nine were 8 to 1 for the right one. A film with something broken in it, or with a fact that changed since, never stays."""
    import batch_eyes, batch_judge as V, batch_pair, batch_parts
    was = film.get("was") or {}; had = was.get("had") or {}; att = batch.folder(film)
    if not was.get("retold") or was.get("heard"): return False
    old, new = att / was["folder"] / "film.mp4", att / good["video"]
    if not old.is_file() or not new.is_file() or not had.get("beats") or V.broken(had.get("remarks") or []) or batch_parts.moved(batch.root, batch.brief, had): return False
    try:
        before = {**film, **had, "seen": []}
        votes = batch_pair.compare(lambda *a, **how: batch.jobs.ask("beside the film before", film["slot"], *a, **how),
                                   [dict(video=v, beats=f["beats"], end=batch_eyes.drawn(batch, f, v) if f.get("landed") else None) for v, f in ((old, before), (new, film))], readers=batch_pair.PROOF, what="two versions of the same short video", first=bool(zlib.crc32(film["slot"].encode()) % 2))
    except (J.Limit, J.Stop):
        raise
    except Exception as error:
        batch.note("faults.jsonl", film=film["slot"], fault="The new telling could not be looked at beside the film from before: " + str(error)[-300:]); votes = []
    if not votes:
        film["doubts"] = [*(film.get("doubts") or []), "Nobody could look at this film beside the one it replaces: look at both yourself"]; return False
    tell = batch_pair.said(votes); wins = tell["for_b"] > tell["for_a"]; why = " / ".join(w for _, w in votes)[:600]
    batch.note("decisions.jsonl", film=film["slot"], title=film.get("title"), about="beside the film before", decision="the new one goes out" if wins else "the film from before stays", votes=["same" if n is None else ("before", "new")[n] for n, _ in votes], reason=why)
    if wins: return False
    wish = str(was.get("asked") or "").strip(); mine = pack(att, film, new, "remake", V.WORDS, seconds=good["long"], watched=good.get("of") or "", remarks=M.records(V.reasons(film, good), film.get("beats"), good.get("long")))
    V.before(batch, film, why, M.record(f"{KEPT}: {tell['for_a']} of {tell['readers']} liked the one from before better, {tell['for_b']} the new one, {tell['same']} saw no difference." + (f" You asked: {wish[:200]}." if wish else "")
                                        + f" The new one is kept: {att / 'versions/remake/film.mp4'}. To take it all the same: shorts.py other {batch.root.name} {film['slot']}"))
    with batch.lock: film.update(remake=dict(mine, bare=True), doubts=[]); film.pop("wish", None); batch.save()
    return True


def take(run, slot):
    """`other RUN SLOT`: the film that lost goes out all the same, because the person wants it. The other one is kept the same way, so the same command turns it round."""
    import batch_judge as V, batch_tools, core
    b, film, att = batch_tools.finished(run, slot); new = film.get("remake"); out = b.root / "films" / f"{slot}.mp4"
    core.check(new and (att / new["folder"] / "film.mp4").is_file(), f"There is no other version of {slot} in {run} to take")
    core.check(out.is_file(), f"{out} is not there")
    other = pack(att, film, out, "remake-b" if new["folder"].endswith("/remake") else "remake", V.WORDS, remarks=[x for x in film.get("remarks") or [] if not M.starts(x, KEPT)])
    film["was"] = new; V.place(att / new["folder"] / "film.mp4", out); V.before(b, film, "the person wants this one", None)
    b.note("decisions.jsonl", film=slot, title=film.get("title"), about="beside the film before", decision="the other one goes out", reason="the person wants it")
    with b.lock: film.update(remake=other, plain=None, post=new["had"].get("post")); b.save()  # a title belongs to its telling: one that has none yet gets it from the next `batch RUN`
    if new.get("bare") and b.card:  # it was put aside before it got its end card
        import batch_ask
        try: film["seconds"] = batch_ask.card(b, film, out, att / new["folder"] / "film.mp4"); b.save()
        except Exception as error: b.note("faults.jsonl", film=slot, fault="The end card could not be added, the film goes out without it: " + str(error)[-300:])
    V.landed(b, film, out)
    return dict(state="TAKEN", film=slot, file=str(out), other=str(att / other["folder"] / "film.mp4"), **({} if film.get("post") else dict(next=f"python -B -X utf8 scripts/shorts.py batch {run}")))
