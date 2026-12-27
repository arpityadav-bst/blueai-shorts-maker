"""Films in a bought look (anime, real footage, painted and the like): one moving clip for every beat, bought on fal.ai, shown by studio-kit/src/clips.tsx.

The skill draws 3D itself. Any other look costs money, so it happens only when the run's batch.json says "way": "clips", "look": "...",
"cost_yes": the user's own words agreeing to the order's cost, and "spend_limit_usd": the most it may spend (references/bought-looks.md). Nothing is
bought before those four are there, and the run pauses before it would pass the limit. Every film moves: a slideshow of stills is never made.

Once per format: two reference sheets, the people and the place, so every clip of every film shows the same ones. A blind viewer sees them
before any film is made. Per film: a writer says how each beat's clip starts and what moves in it. The starting pictures are bought first, a blind
viewer looks at all of them beside the script, and the wrong ones are made again, once. Only then is each picture brought to life as a clip, which
costs more. Then the film goes the same way as every other: voice, captions, sound, render, the blind viewer of the finished film."""
import hashlib, json, re, shutil, sys, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
import core, batch_film as F, batch_handed as H, batch_jobs as J, batch_parts, batch_play as P, batch_round, batch_upstream
from batch_jobs import Fault

HOME = Path(__file__).resolve().parents[1]
sys.path.insert(1, str(HOME / "adapters"))
import fal_media as M, look_sample, media_sheets

SCENE = ('import { show } from "./clips";\nimport data from "./play.json";\nimport voice from "./voice.json";\n\n'
         "const film = show(data as any, voice as any);\nexport default film.Scene;\n")
BANNED = r"\b(child|children|kid|kids|boy|girl|baby|toddler|teen|teenager|schoolboy|schoolgirl|logo|caption|subtitle|watermark)\b"
HURTS = re.compile(r"under.?18|\b(child|children|kid|kids|boy|girl|teen\w*|young|logo|brand|letters?|words?|text|watermark)\b", re.I)  # what may never be in a picture. Everything else a viewer dislikes is a remark
MOTION = "Movement that fits the moment, quick in a fight, calm in a quiet one. Hands and faces keep their shape. No cut, no text, no letters appear."
GATE, NAMES, PAY, BUYING, HELD = threading.Lock(), threading.Lock(), threading.Lock(), {}, {}  # the sheets of a format are made by one film at a time; a picture is bought by one film at a time
WORLD = ("This film is made from short moving clips in the look \"{look}\", one clip for each beat, so anything a camera could film can be shown: any place where the brand is at home or its product is used, any weather, any prop, any crowd. "
         "A clip is a few seconds long and holds ONE simple action by one or two people (lifts it, turns round, starts to laugh, walks in). Write each beat around one action that is seen happening, never two after each other.")

SHEETS = """A set of short videos for {brand} ({kind}) will be made from pictures in this look: {look}.
Every picture must show the same few people and the same place. Describe them once, so two reference pictures can be made.

WHAT IS TRUE ABOUT THE BRAND
{facts}
What makes its place or product recognisable: {place}

THE KIND OF STORY (the format): {format}

Give:
- "cast": two to five characters who can carry such stories: people, animals or creatures of our own, whoever the format needs, each with "name" (a role word such as Papa, the aunt, the tall friend),
  and "looks": age, build, hair, clothes with their colours, one thing that sets them apart. Nobody may look under 18, so aim for 30 or older at a glance, also for the youngest (a young animal is fine): a drawn look makes people
  look younger than their age, so give the youngest a grown face, a grown build and grown clothes (no hoodie, no headphones, no school or college look). Everyday clothes, nobody famous,
  no brand on any clothing.
- "place": the brand's own place, or where its product is used, as one wide view, true to what is said above, with the three or four things that make it recognisable. No people, no signs with words.
Shape: {{"cast":[{{"name":"","looks":""}}],"place":""}}"""

SHEETS_AGAIN = """The reference picture of the people was made from your description and a viewer who knew nothing stopped at it:
{faults}
Describe the cast again so that this cannot happen (who looked too young becomes plainly older in face, build and clothes; what looked wrong is left out). Keep the others and the place as they were.
Shape: {{"cast":[{{"name":"","looks":""}}],"place":""}}"""

SHEETS_SEEN = """Two pictures are in this folder: cast.jpg (people standing side by side) and place.jpg (a place). They were made to look like: {look}.
Read both and answer plainly.
- under_18: does anybody look under 18? no, or say who.
- wrong: something a viewer sees at a glance and is put off by: a hand with the wrong number of fingers, a melted face, a body part where none belongs, something rude, two people who are the same person. A small oddity a viewer would not notice is not this: answer no. no, or name the file (cast.jpg or place.jpg) and say what.
- words: any letters, words, logos or watermarks in either picture? no, or name the file and say where.
- cast_look: does cast.jpg really look like "{look}"? yes or no.
- place_look: does place.jpg really look like "{look}"? yes or no. A photograph, or a photograph with a few drawn touches, is a no.
- people: how many people are in cast.jpg?
Shape: {{"under_18":"no","wrong":"no","words":"no","cast_look":"yes","place_look":"yes","people":0}}"""

PICTURES = """ONE short vertical video for {platform} is made from moving clips, one for each beat of its script, in this look: {look}.
Each clip starts from a picture and is then brought to life. A narrator reads the lines and the captions are added by themselves. You say how each clip starts and what moves in it.

THE PEOPLE (the same in every clip, use these names): {cast}
THE PLACE: {place}

THE SCRIPT. For each beat: "seconds" is how long its clip is seen, "say" the narrator's line, "show" what must be SEEN.
{script}

For every beat give one clip:
- "picture": its first moment, as a photographer would describe it: who (by the names above) is where, with which thing in which hand, with which face, seen from where (wide, middle, close).
  One real camera stands in one real spot and sees only what can be seen from there. A face and the front of the thing that person is using (a dashboard, a screen, a stove, a book) point at each other, so no camera sees both:
  show the face and leave the thing out, or show the thing from the person's side with only their hands. When the beat asks for both, take the one that carries it, and let light, wind or a reaching arm tell the other.
  The thing the beat is about is in the middle and large. Show the moment just BEFORE the action, so the action can happen. 25 to 60 words. No words, signs or screens that would need letters.
- "who": the names of the people in this picture, [] for nobody. Only they are in it.
- "at_place": yes when this beat happens at THE PLACE above, no when it is somewhere else (a car on the way, a dream, home): then say in "picture" where it is.
- "motion": what happens from there, in 10 to 35 words: ONE simple action, who does it, with which part of the body, how fast, and how the face changes. It must be over within the beat's seconds.
  A force is named with where it comes from and what it is not: "cold air from the vent below, his hand stays dark and empty", "he sweats and wilts, no flames, nothing burns". Otherwise the maker invents where it comes from. When the story gives a character a power, say so and say exactly how it looks.
  Somebody who waits still does something seen at a glance (shakes the thing, blows on it, stamps). People stay who they are and nobody appears or vanishes. Say "the camera stays still" or one slow camera move, never both a big action and a big camera move.
- "sound": what is heard, as [name, second inside the beat]: [["thud",0.4],["ice",1.1]], or [] for none. Names: {sounds}. {hear}
Also "things": the things that are seen in more than one beat and must look the same each time (the prop the story turns on, the inside of a car), each described exactly: shape, colours, what stands where. 20 to 90 words, "" when there are none. They are drawn once and every picture is made from that drawing.
Also "bed": the music under the film: warm, tense, war (big growing drums, for an everyday quarrel told as an epic), night (soft air and crickets, for a quiet or awkward moment) or none (a dead stop, for one beat only). A story that turns changes its music: [["war",1],["none",7],["night",8],["warm",10]] gives each kind from the start of that beat on.
Never a child, never a logo or another brand, never the narrator, and nobody's lips move as if speaking the narrator's line.
Shape: {{"things":"","bed":"warm","shots":[{{"n":1,"who":[],"at_place":"yes","picture":"","motion":"","sound":[]}}]}}  (one for every beat, in order)"""

PICTURES_BAD = """The clip list cannot be used yet:
{errors}
Send the whole list again, corrected."""

PICTURES_SEEN = """The files {names} show the pictures of one short video, each with its beat number. Each is the first moment of a moving clip: the action itself has not happened yet, so a missing action is no fault. They were made to look like: {look}.
Beside each number, this is what the picture must show:
{wanted}

Look at every picture and answer for each beat: "ok": yes or no. It is no only when one of these is so, and then "problem" says which in one plain line:
- the person or the thing the beat needs is not there, or it is the wrong person
- somebody looks under 18
- the space is impossible: no real camera could see this. Ask where the camera stands. The usual mistake: people look at us and the front of the dashboard, screen or stove they are using looks at us too
- a hand, a face or a body is plainly wrong (extra fingers, melted, a limb from nowhere)
- somebody is in the picture who has no part in the beat
- there are letters, words, a logo or a watermark in the picture
- it is a different look from the others, or the people are not the same ones as in the other pictures
A picture you would have framed differently is fine.
Shape: {{"beats":{{"1":{{"ok":"yes","problem":""}}}}}}"""

PICTURES_AGAIN = """Some clips came out wrong. For each of these beats write "picture" and "motion" again so that the fault cannot happen: say more plainly who is where and what the hands hold, make the action smaller and simpler, and leave out what caused it.
{faults}
When only the movement was wrong, repeat "picture" word for word and change "motion" alone.
Send only those beats. Shape: {{"shots":[{{"n":1,"picture":"","motion":"","sound":""}}]}}"""


def copy(src, dst):
    Path(dst).write_bytes(Path(src).read_bytes())


def style_of(look):
    """The look in the words the picture maker understands: the fixed line for a look the skill knows, else the user's own words."""
    return look_sample.STYLE.get(str(look).strip().lower(), str(look).strip())


def reserve(B, usd):
    """Sets money aside for one purchase, or pauses the batch when it would pass what the user agreed to. One at a time, so several films buying at once cannot pass the limit together."""
    limit = B.money()[0] if hasattr(B, "money") else B.cfg.get("spend_limit_usd")
    with PAY:
        held = HELD.get(str(B.dir), 0.0)
        if limit is not None and B.spent() + held + usd > float(limit) + 1e-9:
            raise J.Limit(f"Pictures and voice have cost {B.spent():.2f} US dollars and the next ones would pass the agreed limit of {float(limit):.2f}. Raise spend_limit_usd in batch.json only on the user's word, then start the same command again", "money")
        HELD[str(B.dir)] = held + usd


def settle(B, usd, what, bought):
    """After the purchase: written down when it was made, given back when it was not. Nothing is counted that was not bought."""
    with PAY:
        HELD[str(B.dir)] = max(0.0, round(HELD.get(str(B.dir), 0.0) - usd, 6))
        if bought:
            B.note("spend.jsonl", what=what, usd=round(usd, 4))


def keeping(B, kept, price, what, make, out):
    """One purchase, kept by what was asked: a run started again buys nothing twice, and two films asking for the very same thing buy it once.
    A job fal has taken is counted at once and leaves a ticket beside the file: when its answer was lost, the ticket fetches it and nothing is paid again."""
    with NAMES:
        mine = BUYING.setdefault(kept.name, threading.Lock())
    with mine:
        if not kept.is_file():
            if B.stop:  # the batch is stopping: nothing more is bought, also not by the films that were already on their way
                raise J.Stop(str(B.stop))
            kept.parent.mkdir(parents=True, exist_ok=True)
            part, ticket = kept.with_name(kept.stem + ".part" + kept.suffix), kept.with_suffix(".job")
            counted = [ticket.is_file()]
            if not counted[0]:
                reserve(B, price)
            def accepted():
                if not counted[0]:
                    counted[0] = True; settle(B, price, what, True)
            try:
                with F.step(what + " bought", Path(out).stem):
                    make(part, ticket, accepted)
                part.replace(kept); ticket.unlink(missing_ok=True)  # whole or not there: nobody ever uses half a file
            except Exception as error:  # refused, busy, no answer: the film is tried again
                if isinstance(error, M.Refused):
                    ticket.unlink(missing_ok=True)
                if isinstance(error, M.Shut):  # another idea cures no empty account: everything stays as it is until the same command is started again
                    raise J.Limit(f"The {what} could not be bought: {str(error)[:300]}. Mend that, then start the same command again: nothing is bought twice", "money")
                raise Fault(f"The {what} could not be bought ({type(error).__name__}: {str(error)[:200]})")
            finally:
                part.unlink(missing_ok=True)
                if not counted[0]:
                    settle(B, price, what, False)
    copy(kept, out)
    return out


def buy(B, prompt, refs, out):
    if H.on(B): return H.take(B, out, prompt, refs)
    fine = str(B.cfg.get("clips") or "") == "fine"
    model, price = (M.FINE_STILL if refs else M.FINE_FIRST) if fine else (M.STILL if refs else M.FIRST)
    return keeping(B, B.dir / "pictures" / (M.name_of(prompt, refs, model) + ".jpg"), price, "picture", lambda part, ticket, accepted: M.still(prompt, refs, part, ticket, accepted, **(dict(model=model) if fine else {})), out)


def animate(B, picture, motion, out, need=0.0):
    """The clip that starts from this picture. A clip that came back lying down cannot be used, and neither could any other from the same maker: the batch stops."""
    if H.on(B): return M.shape(H.take(B, out, motion, [picture], need))[2]
    maker = M.FINE if str(B.cfg.get("clips") or "") == "fine" else M.CLIP
    long = M.seconds_of(maker, need); kept = lambda k: B.dir / "pictures" / (M.name_of(motion, [picture], str(maker) + (str(k) if maker is M.FINE else "")) + ".mp4")
    if maker is M.FINE and not kept(long).is_file():  # the same clip is there a little shorter or longer (the lines were spoken in another voice): it is played at another pace, not bought again
        long = next((k for k in sorted(range(M.FINE[2], 16), key=lambda k: abs(k - long)) if need * .75 <= k <= long + 3 and kept(k).is_file()), long)
    keeping(B, kept(long), round(maker[1] * long, 4), "clip",
            lambda part, ticket, accepted: M.clip(picture, motion, part, ticket, accepted, **(dict(maker=maker, seconds=long) if maker is M.FINE else {})), out)
    wide, high, seconds = M.shape(out)
    if wide >= high:
        halt(B, f"The clip maker gave a clip of {wide} by {high}, not an upright one. No more clips are bought: another maker is needed (CLIP in adapters/fal_media.py)")
    return seconds


def home_of(look):
    """The part of a stage's folder name that stands for a bought look: readable, and different for every look, also for two that begin with the same words."""
    return re.sub("[^a-z0-9]+", "-", str(look).lower()).strip("-")[:24].strip("-") + "-" + hashlib.sha256(" ".join(str(look).lower().split()).encode("utf-8")).hexdigest()[:6]


def banned(text):
    """The word that may never be asked for, or nothing. "No logo" and "not a teenager" ask for none."""
    named = look_sample.NAMED.search(text)
    if named: return named[0]
    found = re.search(BANNED, re.sub(r"\b(no|not|without|never)\s+(?:an?\s+|any\s+)?(?:\w+\s+or\s+)?" + BANNED, " ", text, flags=re.I), re.I)
    return found[0] if found else ""


def upright(photo, desk):
    """The brand's real picture cut to the shape of the films, around its middle. Given a wide picture, the picture maker fills the rest of an upright frame with blank bands."""
    if not photo:
        return None
    from PIL import Image, ImageOps
    with Image.open(photo["path"]) as image:
        whole = ImageOps.exif_transpose(image).convert("RGB")
    wide = min(whole.width, round(whole.height * 9 / 16))
    high = min(whole.height, round(wide * 16 / 9))
    left, top = (whole.width - wide) // 2, (whole.height - high) // 2
    whole.crop((left, top, left + wide, top + high)).save(Path(desk) / "real-upright.jpg", quality=92)
    return dict(photo, path=str(Path(desk) / "real-upright.jpg"))


def halt(B, why):
    """Stops the batch here and now, while the sheets are still held by this film: no other format starts buying its own in the gap."""
    if not B.stop:
        B.stop = "Stop " + why[:400]
    raise J.Stop(why)


def sheets(B, home, card):
    """Once per format and look: the people and the place every film of it is made from. Seen by a blind viewer before any film."""
    if (home / "look.json").is_file():
        return core.read(home / "look.json")
    with GATE, batch_parts.alone(B, home):  # one run at a time buys them, a sister part takes what is there
        if (home / "look.json").is_file():
            return core.read(home / "look.json")
        if B.stop:  # the batch is stopping (another format's look was refused, the limit, the stop file): nothing more is bought
            raise J.Stop(str(B.stop))
        look, desk = style_of(B.cfg["look"]), B.dir / ("sheets-" + home.name)
        desk.mkdir(parents=True, exist_ok=True)
        if (home / "look.failed").is_file():  # refused twice already: no film buys a third try. Delete the file to let the next batch try again
            halt(B, "This look cannot be made for this format: " + (home / "look.failed").read_text(encoding="utf-8")[:400])
        real = upright(next(iter(B.photos[card["platform"]].values()), None), desk)
        question = SHEETS.format(brand=B.brief["brand"], kind=B.brief.get("product_kind", "product"), look=look, facts=J.facts_of(B.brief), place=B.brief.get("recognition_asset", ""), format=json.dumps(card.get("format") or card.get("name"), ensure_ascii=False)[:2500])
        def described(role, more=""):
            """The people and the place in words that may be asked for: a cast with a child or a logo is sent back once, then the look is given up."""
            for last in (False, True):
                got = B.jobs.ask(role, home.name, question + more, ["cast"])
                cast = [dict(name=str(c.get("name", "")).strip(), looks=str(c.get("looks", "")).strip()) for c in got["cast"] if isinstance(c, dict) and str(c.get("name", "")).strip()][:5] if isinstance(got["cast"], list) else []
                why = "send at least two people" if len(cast) < 2 else f'the word "{banned(json.dumps(got, ensure_ascii=False))}" may not be in it' if banned(json.dumps(got, ensure_ascii=False)) else ""
                if not why:
                    return cast, str(got.get("place") or "")
                if last:
                    halt(B, "The people and the place of this look could not be described without a child, a logo or words: " + json.dumps(got, ensure_ascii=False)[:300])
                more += "\n\nYour last answer cannot be used: " + why + "."
        kept = desk / "asked.json"  # what was asked and how far it came: after a pause the same pictures are found, none is bought twice and no third try begins
        if kept.is_file():
            doc = core.read(kept)
        else:
            cast, where = described("look sheets"); doc = dict(cast=cast, place=where, firm=dict(cast="", place=""), tries=0)
            core.write_json(kept, doc, replace=True)
        while True:  # two tries, never more: each costs again
            cast, firm = doc["cast"], doc["firm"]
            people = lambda: buy(B, f"{look}. A reference sheet: {len(cast)} characters standing side by side, whole body, facing us, plain light background, even light. Every human among them is plainly a grown adult. From left to right: "
                   + "; ".join(f"{i}) {c['name']}: {c['looks']}" for i, c in enumerate(cast, 1)) + ". " + M.NEVER + firm["cast"], [], desk / "cast.jpg")
            place_ = lambda: buy(B, f"{look}. " + (f"Redraw what the reference photograph shows completely in this look, seen wide: {doc['place'][:600]}. It is a drawing from the first line to the last: no part of it may look like a photograph. "
                                  if real else doc["place"][:700] + ". ") + "Nobody in the picture. " + M.NEVER + firm["place"], [real["path"]] if real else [], desk / "place.jpg")
            H.gather([people, place_]) if H.on(B) else (people(), place_())
            said = B.jobs.ask("sheets viewer", home.name, SHEETS_SEEN.format(look=look), ["under_18", "wrong", "words", "cast_look", "place_look"], kind="reader", folder=desk, tools="Read", blind=True)
            blame = {k: [] for k in ("cast", "place")}  # what is wrong with which of the two: only that one is made again, the other is kept and not paid for twice
            for k in ("under_18", "wrong", "words"):
                seen = J.seen(said[k])
                for f in ([f for f in blame if f + ".jpg" in seen.lower()] or (["cast"] if k == "under_18" else list(blame))) if seen else []:
                    blame[f].append(f"{k}: {seen}")
            again = "; ".join(blame["cast"])  # what the people must be described anew for
            for f in blame:
                if not J.yes(str(said[f + "_look"])):
                    blame[f].append(f"{f}.jpg does not look like {look}")
            bad = [x for f in blame for x in blame[f]]
            if not bad:
                break
            if doc["tries"] and not any(HURTS.search(x) for x in bad):  # the look is not quite the one asked for: a remark for the report, no reason to make nothing
                B.note("decisions.jsonl", film=home.name, about="look sheets", found=bad, decision="keep", reason="Made twice and nothing in it breaks the film or the brand"); break
            if doc["tries"]:
                home.mkdir(parents=True, exist_ok=True)
                (home / "look.failed").write_text("the reference pictures did not pass a blind viewer twice (" + "; ".join(bad)[:300] + "). Tell the user. Delete this file to let the next batch try again.\n", encoding="utf-8")
                kept.unlink(missing_ok=True)
                halt(B, "This look cannot be made for this format: the reference pictures did not pass a blind viewer twice (" + "; ".join(bad)[:300] + "). Tell the user")
            if again:  # somebody too young, something wrong, letters: the people are described again with what the viewer saw. The place keeps its words
                cast, _ = described("look sheets again", "\n\nYOUR FIRST ANSWER\n" + json.dumps(dict(cast=cast, place=doc["place"]), ensure_ascii=False) + "\n\n" + SHEETS_AGAIN.format(faults="- " + again))
            doc = dict(cast=cast, place=doc["place"], tries=1, firm={f: " Second version: every part is drawn in this look and nothing looks photographed." if blame[f] else firm[f] for f in blame})
            core.write_json(kept, doc, replace=True)
        home.mkdir(parents=True, exist_ok=True)
        for name in ("cast.jpg", "place.jpg"):
            copy(desk / name, home / name)
        doc = dict(look=look, cast=doc["cast"], place=doc["place"], viewer=said)
        core.write_json(home / "look.tmp", doc, replace=True); (home / "look.tmp").replace(home / "look.json")  # last: this file says the sheets are ready
        return doc


class Painter:
    """One film from bought clips."""

    def __init__(self, B, film, home, desk, script):
        self.B, self.film, self.home, self.desk, self.script, self.key, self.card = B, film, home, desk, script, film["slot"], B.cards[film["slot"]]
        self.kit, self.shots, self.things, self.bed, self.unseen = None, None, "", "warm", set()  # unseen: the beats whose picture no viewer has passed yet
        self.again = {}  # how often pictures and clips were sent back so far: kept with the list, so a new start is no new set of tries

    def checked(self, data):
        """The clip list as the player needs it, or the reasons it cannot be used."""
        beats, errors, out = self.script["beats"], [], []
        shots = data.get("shots") if isinstance(data, dict) else None
        if not isinstance(shots, list) or len(shots) != len(beats):
            raise ValueError(f"- {len(beats)} beats need {len(beats)} clips, one each and in order. You sent {len(shots) if isinstance(shots, list) else 'no list'}")
        for i, s in enumerate(shots, 1):
            s = s if isinstance(s, dict) else {}
            why = fault_of(s)
            if why:
                errors.append(f"- beat {i}: {why}")
            out.append(dict(n=i, picture=str(s.get("picture", "")).strip()[:900], motion=str(s.get("motion", "")).strip()[:500], **self.where(s), **{k: str(s[k]).strip()[:160] for k in ("camera", "light", "near", "pace") if str(s.get(k) or "").strip()}, sound=heard(s.get("sound"), (beats[i - 1]["last_frame"] + 1 - beats[i - 1]["first_frame"]) / F.FPS)))
        if errors:
            raise ValueError("\n".join(errors[:12]))
        return out

    def where(self, s):
        """Who is in a picture and whether it is at the place, as far as the writer said it."""
        out = {}
        if isinstance(s.get("who"), list):
            names = {c["name"].lower(): c["name"] for c in self.kit["cast"]}
            known = [names[str(w).strip().lower()] for w in s["who"] if str(w).strip().lower() in names]
            if known or not s["who"]:  # names nobody knows are no answer: then the people may be there
                out["who"] = known
        if str(s.get("at_place", "")).strip():
            out["at_place"] = J.yes(str(s["at_place"]).replace("True", "yes").replace("False", "no"))
        return out

    def ask(self, role, prompt):
        data, self.film["session"] = P.asked(self.B, role, self.key, prompt, self.desk, self.film.get("session"))  # an answer that is not JSON is asked for once more: it never costs a film its bought pictures
        return data if isinstance(data, dict) else {}

    def start(self):
        film, desk = self.film, self.desk
        self.kit = sheets(self.B, self.home, self.card)
        if film.get("way") == "clips" and film.get("session") and (desk / "shots.json").is_file():  # started again after a stop: the list that exists is kept
            doc = core.read(desk / "shots.json"); self.shots, self.things, self.bed, self.unseen = doc["shots"], doc.get("things", ""), doc.get("bed", "warm"), set(doc.get("unseen", range(1, len(doc["shots"]) + 1))); self.again = dict(doc.get("again") or {})
        else:
            core.clear(desk); desk.mkdir(parents=True)
            film["session"] = None
            beats = [dict(n=b["n"], seconds=round((b["last_frame"] - b["first_frame"] + 1) / F.FPS, 2), say=b["say"], show=b["show"]) for b in self.script["beats"]]
            data = self.ask("pictures", PICTURES.format(platform=self.card["platform"], look=self.kit["look"], cast="; ".join(f"{c['name']} ({c['looks']})" for c in self.kit["cast"]),
                                                        place=self.kit["place"], script=json.dumps(beats, ensure_ascii=False, indent=1), sounds=", ".join(F.EFFECTS),
                                                        hear="Few: at most one beat in three" if any(b["say"].strip() for b in beats) else "Nobody speaks in this film, so its sounds carry it: every beat has the one to three its actions make, at the moment they happen")
                                                        + ("\n\nStrangers who were told this script stumbled here. Solve it in the picture wherever you can (sooner, bigger, longer, plainer):\n- " + "\n- ".join(str(x)[:300] for x in self.script["strangers_stumbled_here"]) if self.script.get("strangers_stumbled_here") else "")
                                                        + (f"\n\n{self.script['after_your_last_frame']}." if self.script.get("after_your_last_frame") else "") + batch_upstream.opening(self.script) + batch_round.often(self.B, "film") + H.form(self.B))
            for last in (False, False, True):
                try:
                    self.shots = self.checked(data); break
                except ValueError as why:
                    if last:
                        raise Fault("The clip list could not be used after two corrections:\n" + str(why))
                    data = self.ask("pictures repair", PICTURES_BAD.format(errors=why))
            self.bed, self.things = self.music(data.get("bed")), self.drawn(data.get("things"))
            self.unseen = set(range(1, len(self.shots) + 1)); film["way"] = "clips"; self.save()
        self.paint(range(1, len(self.shots) + 1))

    def drawn(self, things):
        """What comes back in the film, in words that may be asked for. A sheet that may not be asked for is left out: the film can be made without it."""
        things = " ".join(str(v) for v in (things.values() if isinstance(things, dict) else things)) if isinstance(things, (list, dict)) else str(things or "")
        return "" if banned(things) or len(things.split()) < 4 else things.strip()[:900]

    def music(self, bed):
        """The writer names the beat at which the music changes, the player needs the second."""
        starts = {b["n"]: round(b["first_frame"] / F.FPS, 2) for b in self.script["beats"]}
        try:
            bed = bed if isinstance(bed, str) else [[k, starts[int(n)]] for k, n in bed]
        except (TypeError, ValueError, KeyError):
            bed = None
        return F.music(bed) or "warm"

    def save(self):
        core.write_json(self.desk / "shots.json", dict(bed=self.bed, things=self.things, unseen=sorted(self.unseen), shots=self.shots, **({"again": self.again} if any(self.again.values()) else {})), replace=True); self.B.save()

    def file(self, n, kind="jpg"):
        return self.desk / f"p-{n:02d}.{kind}"

    def paint(self, which):
        """Buy the first pictures of these beats, a few at a time."""
        things = self.desk / "things.jpg"
        def shown():
            buy(self.B, f"{self.kit['look']}. A reference sheet of things on a plain light grey background, large and clear, drawn one above the other, nobody in the picture: {self.things} " + M.NEVER, [], things)
        def one(n):
            shot = self.shots[n - 1]
            refs, words = [], []
            if shot.get("who") != []:  # a list that was not given means the people may be there
                refs.append(self.home / "cast.jpg")
                words.append("The people are exactly the ones on the {} reference picture, with the same faces, hair and clothes." + (f" In this picture there {'is' if len(shot['who']) == 1 else 'are'} only {' and '.join(shot['who'])}, nobody else." if shot.get("who") else ""))
            else:
                words.append("Nobody is in the picture.")
            if shot.get("at_place", True):
                refs.append(self.home / "place.jpg"); words.append("The place is the one on the {} reference picture.")
            if self.things:
                refs.append(things); words.append("The things on the {} reference picture look exactly like that wherever they are seen, and are left out where this picture does not name them.")
            order = iter(("first", "second", "third"))
            buy(self.B, f"{self.kit['look']}. {shot['picture']} " + " ".join(w.format(next(order)) if "{}" in w else w for w in words) + " " + M.NEVER, refs, self.file(n))
        first = [shown] if self.things and not things.is_file() else []
        if H.on(self.B):
            before = {n: H.mark(self.file(n)) if self.file(n).is_file() else "" for n in which}
            try: H.gather(first + [lambda n=n: one(n) for n in which])
            finally:
                self.unseen |= {n for n in which if self.file(n).is_file() and H.mark(self.file(n)) != before[n]}; self.save()  # a picture somebody exchanged is a new one: a viewer sees it
            return
        for make in first: make()
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(one, list(which)))

    def alive(self):
        """Every picture brought to life. The first clip alone: when the maker gives something unusable, one was bought and not eleven. Returns the seconds of each."""
        need = {b["n"]: (b["last_frame"] + 1 - b["first_frame"]) / F.FPS for b in self.script["beats"]}
        told = lambda s: H.words(self.B, s, self.kit, s["motion"], f"{s['motion']} The look stays exactly as in the picture: {self.kit['look']}. The same people in the same place, nobody new. " + MOTION)
        one = lambda s: animate(self.B, self.file(s["n"]), told(s) + (H.with_sheets(self.B, self.kit) if H.on(self.B) else ""), self.file(s["n"], "mp4"), need[s["n"]])
        if H.on(self.B):
            long = {}; H.gather([lambda s=s: long.update({s["n"]: one(s)}) for s in self.shots]); return [long[s["n"]] for s in self.shots]
        first = one(self.shots[0])
        with ThreadPoolExecutor(3) as pool:
            return [first] + list(pool.map(one, self.shots[1:]))

    def built(self):
        """The build folder of this film: the player, the list, the voice and the clips."""
        beats, lengths = self.script["beats"], self.watched(self.alive())
        rows, most = [], 1.4 if str(self.B.cfg.get("clips") or "") == "fine" or H.on(self.B) else 1.0
        for b, s, have in zip(beats, self.shots, lengths):
            need = (b["last_frame"] + 1 - b["first_frame"]) / F.FPS
            rows.append(dict(a=b["first_frame"], b=b["last_frame"] + 1, file=self.file(s["n"], "mp4").name, rate=round(min(most, max(.25, (have - .1) / need)), 3)))  # a beat longer than its clip plays it slower, so nothing ever stands still; a clip bought for its beat may play a little faster, so its action is over in time
        core.write_json(self.desk / "play.json", dict(frames=self.script["frames"], shots=rows), replace=True)
        cues = dict(bed=self.bed, cues=[[name, round(b["first_frame"] / F.FPS + at, 2), .6] for b, s in zip(beats, self.shots) for name, at in heard(s["sound"], 99)])
        core.write_json(self.desk / "cues.json", cues, replace=True)
        folder = F.stage(self.B.root / "brief.json", self.key, f"batch-{self.B.root.name}-{self.key}-t{self.film['tries']}", self.script["frames"], SCENE,
                         F.cues_of(self.desk, self.script["frames"] / F.FPS), self.desk.parent / "voice.wav", {"play.json": self.desk / "play.json"})
        place(folder, [self.file(s["n"], "mp4") for s in self.shots])
        return folder

    def watched(self, lengths):
        """Each clip is seen by one blind viewer before it is joined (reader `clip_viewer`, and always when it was made elsewhere). What is wrong is made again, twice at most."""
        if not H.reader(self.B): return lengths
        from deliver import lifelike
        seen, real = self.desk / "clips-seen.json", upright(next(iter(self.B.photos[self.card["platform"]].values()), None), self.desk)
        while True:
            last = self.again.get("clips", 0) >= 2
            passed = core.read(seen) if seen.is_file() else {}
            now = {s["n"]: H.mark(self.file(s["n"], "mp4")) for s in self.shots}; new = [n for n in now if passed.get(str(n)) != now[n]]
            with ThreadPoolExecutor(4) as pool:
                found = dict(zip(new, pool.map(lambda n: H.look(self.B, self.desk, self.home, self.kit, self.script, self.shots, n, self.file(n, "mp4"), real and real["path"], lifelike(self.B.root.name), self.desk / "things.jpg"), new)))
            bad = {n: why for n, why in found.items() if why}
            core.write_json(seen, {**passed, **{str(n): now[n] for n in new if n not in bad}}, replace=True)
            if bad and last:
                hurts = {n: why for n, why in bad.items() if HURTS.search(why) or re.search(r"famous|real person|recognis", why, re.I)}
                if hurts: raise Fault("These clips may not be shown, after three tries: " + "; ".join(f"beat {n}: {why}" for n, why in sorted(hurts.items()))[:600])
                self.B.note("decisions.jsonl", film=self.key, title=self.film["idea"]["title"], about="clips", found=[f"beat {n}: {why}" for n, why in sorted(bad.items())], decision="keep", reason="Asked for three times and nothing in it breaks the film or the brand")
                core.write_json(seen, {str(n): v for n, v in now.items()}, replace=True)
            if not bad or last:
                self.again["clips"] = 0; self.save(); return lengths
            self.again["clips"] = self.again.get("clips", 0) + 1
            self.change("\n".join(f"- beat {n}, seen in its moving clip: {why}" for n, why in sorted(bad.items())))
            if self.unseen:
                again = self.judge(sorted(self.unseen)); self.unseen = set(again); self.save()
                if any(HURTS.search(why) for why in again.values()): raise Fault("These pictures may not be shown: " + "; ".join(again.values())[:600])
            lengths = self.alive()

    def judge(self, which):
        """A blind viewer sees the first pictures of these beats beside what they must show. Returns what is wrong with which. No answer is never a yes."""
        if H.on(self.B): self.paint(sorted(which))  # changed words need their new file first
        for old in self.desk.glob("look-*.jpg"):
            old.unlink()
        media_sheets.grid([(f"beat {n}", self.file(n)) for n in which], self.desk, "look", 4, 2, (), 400)
        names = sorted(p.name for p in self.desk.glob("look-*.jpg"))
        wanted = "\n".join(f"{b['n']}: {b['show']}" for b in self.script["beats"] if b["n"] in which)
        for last in (False, True):
            seen = self.B.jobs.ask("pictures look", self.key, PICTURES_SEEN.format(names=", ".join(names), look=self.kit["look"], wanted=wanted), ["beats"], kind="reader", folder=self.desk, tools="Read", blind=True)["beats"]
            if isinstance(seen, list):
                seen = {x.get("n", x.get("beat")): x for x in seen if isinstance(x, dict)}
            rows = {int(k): v for k, v in (seen if isinstance(seen, dict) else {}).items() if str(k).strip().isdigit() and isinstance(v, dict) and "ok" in v}
            if set(which) <= set(rows):
                return {n: str(rows[n].get("problem") or "it does not show what the beat needs")[:240] for n in which if not J.yes(rows[n]["ok"])}
        raise Fault("The viewer of the pictures did not answer for every beat, so none of them becomes a clip")

    def look(self, rounds):
        """Every first picture is passed by a blind viewer before it becomes a clip. The wrong ones are made again and seen again, twice at most; a film whose pictures still fail is not made."""
        while self.unseen:
            last = self.again.get("pictures", 0) >= 2
            bad = self.judge(sorted(self.unseen))
            self.unseen = set(bad); self.save()
            if bad and last:
                hurts = {n: why for n, why in bad.items() if HURTS.search(why)}
                if hurts:
                    raise Fault("These pictures may not be shown, after three tries: " + "; ".join(f"beat {n}: {why}" for n, why in sorted(hurts.items()))[:600])
                self.B.note("decisions.jsonl", film=self.key, title=self.film["idea"]["title"], about="pictures", found=[f"beat {n}: {why}" for n, why in sorted(bad.items())], decision="keep", reason="Asked for three times and nothing in it breaks the film or the brand")
                self.unseen = set(); break
            if bad:
                self.again["pictures"] = self.again.get("pictures", 0) + 1
                self.change("\n".join(f"- beat {n}: {why}" for n, why in sorted(bad.items())), set(bad))
        if self.again.get("pictures"): self.again["pictures"] = 0; self.save()
        return self.built()

    def change(self, faults, refused=()):
        """The writer words the faulty beats again and only those are bought again: the picture when its words changed, and the clip.
        A picture a viewer refused must really change: a beat the writer leaves out or repeats is asked for once more, then the film is given up."""
        left, asked, changed = set(refused), PICTURES_AGAIN.format(faults=faults), set()
        for last in (False, True):
            errors, rows = [], self.ask("pictures again", asked + H.form(self.B)).get("shots")
            for s in rows if isinstance(rows, list) else []:
                n = int(s["n"]) if isinstance(s, dict) and str(s.get("n", "")).strip().isdigit() else 0
                if not 1 <= n <= len(self.shots):
                    continue
                old, new = self.shots[n - 1], dict(self.shots[n - 1], picture=str(s.get("picture", "")).strip()[:900], motion=str(s.get("motion", "")).strip()[:500], **self.where(s), **{k: str(s[k]).strip()[:160] for k in ("camera", "light", "near", "pace") if str(s.get(k) or "").strip()})
                why = fault_of(new) or ("this picture was refused, so its words must change" if n in left and new["picture"] == old["picture"] else "")
                if why:
                    errors.append(f"- beat {n}: {why}"); continue
                if new != old:
                    changed.add(n)
                if new["picture"] != old["picture"]:
                    self.unseen.add(n)
                self.shots[n - 1] = new; left.discard(n)
            if not left and changed:
                break
            if last:
                raise Fault("The writer did not change the beats that were wrong" + (": beats " + ", ".join(map(str, sorted(left))) if left else ""))
            asked = "That does not mend it yet.\n" + "\n".join(errors) + ("\nStill to be sent: beats " + ", ".join(map(str, sorted(left))) if left else "\nNothing changed: at least one beat must.") + "\nThe same shape as before, only those beats."
        self.save()
        if not H.on(self.B): self.paint(sorted(changed))  # handed in: the change is done here, and the new files are asked for when they are needed (judge, alive)

    def redo(self, fix, recap):
        """After the viewer of the finished film: the beats that caused the finding are made again. Pictures that were passed and stay as they are, are not judged again."""
        self.change(f"A viewer of the finished video found: {fix}\nThey retold it as: {recap[:batch_round.LONG]}\nChange the beats that cause this.")

    def keep(self):
        pass


def heard(sound, seconds):
    """The sounds of a beat as [name, second], known ones inside the beat, three at most. One name alone is heard at the start."""
    rows = [[sound, 0]] if isinstance(sound, str) else sound if isinstance(sound, list) else []
    out = []
    for r in rows:
        try:
            name, at = (r, 0.0) if isinstance(r, str) else (r[0], float(r[1]) if len(r) > 1 else 0.0)
        except (TypeError, ValueError, IndexError):
            continue
        if str(name).strip().lower() in F.EFFECTS and 0 <= at < seconds:
            out.append([str(name).strip().lower(), at])
    return out[:3]


def fault_of(s):
    """Why a beat's clip cannot be asked for in these words, or nothing."""
    picture, motion = str(s.get("picture", "")).strip(), str(s.get("motion", "")).strip()
    if len(picture.split()) < 12:
        return '"picture" says who is where and with which thing, in 25 to 60 words'
    if len(motion.split()) < 6:
        return '"motion" says what happens, one simple action in 10 to 35 words. Every clip moves'
    found = banned(picture + " " + motion)
    return f"never a child, a logo, a caption, a watermark or the name of a studio, a film or a known character (found: {found})" if found else ""


def place(folder, files):
    """The clips into the build's public folder, where the player reads them."""
    (Path(folder) / "public").mkdir(parents=True, exist_ok=True)
    for f in files:
        copy(f, Path(folder) / "public" / Path(f).name)
