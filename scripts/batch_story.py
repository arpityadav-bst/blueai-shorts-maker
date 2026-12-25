"""What makes a film worth sending, asked before anything is drawn: the story form every idea fills in, the choice of the few out of many, and the
reader who gets the pictures without the words. The answers are plain, and what follows from them is a rule and not another opinion."""
import json, math, re
import core, batch_jobs as J

# What every idea needs, whatever kind it is.
BASE = dict(annoyance="what everybody knows from their own life, in a few words: a problem, a wish, a fear, a habit or a love", send_to="the one kind of person this gets sent to", saying="what the sender types with it",
            comment="what a stranger writes under it: a side they take, their own story, a tag. Empty when nobody would",
            want="who wants what, so clear that second 3 shows it",
            known="for each main figure or thing: what tells somebody who knows NOTHING who or what it is, at one look: everybody knows it by sight, its name is written on it or over the picture, or a voice names it", sign="the one small thing in the picture that shows how it is going",
            ending="the last picture: did they get it, or how do the roles flip", brand_job="what the brand or place does in this story: prize, goal, source of strength, helper, secret, proof, or the place where it turns")
# What only some kinds need. One kind is one way to be worth watching: a kindness has no defeat, a choice has no villain. Never ask one kind for the parts of another.
MORE = dict(danger="what stops them", worse="how each try makes it bigger or worse, two or three steps", loses="the moment they have really lost", strength="what gives them strength again",
            sides="the two or three things to pick from, each with its own pull and its own price")
KINDS = dict(rise=("somebody is beaten, remembers or is given something, and rises", ("danger", "worse", "loses", "strength")),
             choice=("a choice the viewer argues about: what will they do, which one would you take", ("sides",)),
             kindness=("a small kindness or a tiny wish that comes true, one cause and one effect, short", ()),
             war=("an everyday annoyance told as a war", ("danger", "worse")),
             human=("a warm or funny human story with one turn", ("danger",)),
             other=("the way the format itself holds people, when it is none of these", ()))
FORM = {**BASE, **{k: MORE[k] for k in ("danger", "worse", "loses", "strength")}}  # a whole rise: the longest form
KEEP = 4  # one idea in four is made, no more


def kind(idea):
    """The kind an idea says it is. One that says nothing is held to the longest form."""
    word = str(idea.get("kind") or "rise").strip().lower()
    return word if word in KINDS else "other"


def ideas(card, brief, taste, count, avoid, world="", drawn=True, lessons="", up=None, home=None, won=""):
    parts = up.form({**BASE, **MORE}) if up else {**BASE, **MORE}  # up: the switch "upstream" (batch_upstream.py)
    return f"""Write {count} ideas for short vertical videos for {card['platform']}, in a way of telling that was watched and works right now.

THE BRAND
{json.dumps(J.about(brief), ensure_ascii=False, indent=1)}
{('WHAT PEOPLE SHOULD KNOW AFTERWARDS: ' + str(brief['takeaway'])) if brief.get('takeaway') else ''}

TRUE THINGS ABOUT IT (use only these)
{json.dumps(J.facts_of(brief), ensure_ascii=False, indent=1)}

THE WAY OF TELLING (rebuild how it works and how it ends, never its characters, words or plot)
{json.dumps(card['format'], ensure_ascii=False, indent=1)}
{J.world_of(world)}
WHAT THE OWNER WANTS
{taste}

ALREADY MADE OR TAKEN, do not come near these
{json.dumps(avoid, ensure_ascii=False, indent=1)}
{(chr(10) + "WHY THE LAST ROUND WAS NOT GOOD ENOUGH, in the words of the one who picks. Do not write those again, learn what was missing:" + chr(10) + lessons + chr(10)) if lessons else ""}{up.ideas(card["platform"], home) if up else ""}{won}
Surprise us. The way of telling shows what makes people stop right now: take its engine, then go somewhere nobody expects. An idea that breaks a habit below and makes you laugh, hurt or argue is worth more than ten that obey.

What usually helps (habits, not rules):
- "kind" is one of: {'; '.join(f"{k} = {v[0]}" for k, v in KINDS.items())}. The way of telling above has a kind of its own: say which as "format_kind". Most ideas keep it, because that is what works right now. The others go wherever the same way of telling can carry them.
- Each idea is about one exact thing that people of this audience really send each other or argue about, not just "a family at dinner".
- Fill in the parts every idea has, and those of its own kind that the story really uses: {'; '.join(f"{k}: {', '.join(v[1])}" for k, v in KINDS.items() if v[1])}. Leave the others empty.
- A choice shows its sides, each with its price, and leaves the viewer wanting to take one.
- "brand_job": what the brand really does in the story, in a way that fits any product: the thing they want, the place where it turns, what helps, the proof. It may arrive in the middle, when the story turns. A test: afterwards, would a stranger remember this brand and one reason to want it?
- The ideas differ from each other in what is wanted, how it turns and how it ends.
{'- Nobody speaks in any of these films: "words" is none for every idea.' + chr(10) if str(brief.get('language', '')).lower().startswith('no words') else ''}- "known": people see it once, half looking. In the watched videos something made every figure clear at one look ("why_a_child_follows" above says what): your story needs its own match for that, with the same force. Take figures and dangers everybody knows by sight: a person, an animal, a storm, an empty plate. An invented creature that stands for a feeling, a habit or a sentence is the hard way: of about 100 such videos looked at, hardly one was watched. If the story is worth it, its name is written on it and somebody says it. Your own idea of what a thing means is worth nothing: only what the stranger sees and hears counts.
- "words": none, few (a handful of short lines) or told (a narrator). The STORY decides, not the videos it comes from. Told is the easy way in: a voice makes any story easier to follow at the first look, and it adds what a picture cannot, a thought, a dry joke, a wait before the surprise, warmth. None only when somebody who knows nothing would get every step from the pictures and the silence makes it stronger.

The only hard lines:
- The story closes, or ends on a question the viewer can answer at once.
- The brand's job rests on one of the true things.
- No human children (also not in a memory; a young animal or creature is fine), no robot or mascot standing for an AI, no other brand, no famous character, no price, offer or earning of the brand and no money amount (only when the product itself is about money may a made-up everyday sum stand in the story), no web address.
{(chr(10) + "What comes out badly here: " + J.CANNOT + chr(10)) if drawn else ""}
Shape: {{"format_kind":"the kind of the way of telling above","ideas":[{{"id":"short-slug","title":"working title","subject":"who or what it is about","kind":"one of the kinds","fact":"id of the true thing the brand's job rests on",{','.join(f'"{k}":"{v}"' for k, v in parts.items())},"turn":"what changes, and why only here","ending_device":"two or three words for the kind of ending","words":"none, few or told"{up.NAMES if up else ""}}}]}}"""


def missing(idea):
    """What no story can do without: somebody wants something, it ends, and the brand does something in it. Every other empty part is the writer's choice."""
    return [k for k in ("want", "ending", "brand_job") if len(str(idea.get(k) or "").split()) < 2]


def pick(card, rows, taste, count, up=None):
    most = max(count, math.ceil(len(rows) / KEEP))
    return f"""You are hard to please: you scroll past nearly everything. {len(rows)} video ideas are below, and at most {most} of them get made for {card['platform']}. Most of them are not good enough. That is normal.

WHAT THE OWNER WANTS
{taste}

THE IDEAS, each with the nearest things that were already made ("near")
{json.dumps(rows, ensure_ascii=False, indent=1)}

For every idea:
- "send": 0 to 10. Picture the exact person it would be sent to and what the message says. 5 is an ordinary video, forgotten by tonight. 8 means you would really send it today.
- "comment": 0 to 10. Would a stranger stop to write under it: take a side, tell their own story, tag somebody? 5 is an emoji. 8 means people argue.
- "brand": 0 to 10. An hour later, would they remember what place or product it was and one reason to want it? It may come in the middle of the film. 0 when it is only a name in the background.
- "clear": 0 to 10. You see it once, knowing nothing but what is shown and said. Do you know at one look who or what each main figure is, what it wants and why things get worse? 10 is a cat and a mouse. 3 or less is a creature whose meaning only this text explains to you: do not count what you learned by reading here.
- "story": yes or no. Does something begin and does the end answer it (or leave you wanting to take a side)? Whatever its shape: a shape you have never seen before is no fault.
- "repeat": "new", "series" (the same people on purpose, a new want: fine) or "repeat" (the same want, turn and end as something in near or as a better idea in this list).
- "reason": one plain sentence, the weakest point first.
{up.picker() if up else ""}Then rank at most {most} ideas, best first, by what you would really want to see. The numbers are notes, they do not decide: an odd idea that got under your skin goes before a neat one with better numbers. Leave out every one with story no, every repeat, those you would scroll past, those you would have to watch twice to understand, and those where the brand is only a sign in the background. A shorter list, or an empty one, is a good answer.

Shape: {{"verdicts":{{"idea id":{{"send":0,"comment":0,"brand":0,"clear":0,"story":"yes or no","repeat":"new, series or repeat","reason":""{up.PICKED if up else ""}}}}},"ranking":["idea ids, best first"]}}"""


def number(value):
    try:
        return float(str(value).split("/")[0])
    except ValueError:
        return 0.0


def pull(v):
    """What makes people act on it: sending it or writing under it. One of the two is enough."""
    return max(number(v.get("send")), number(v.get("comment")))


def chosen(verdict, ideas, want, own=""):
    """The ideas that get made, best first, as the picker ranked them. Only a story without an end and a film that was made before are held back, one in four is the
    most, and another kind goes before the third of the same, so a set is never the same film again and again. The numbers are notes for the report. `own` is the kind of the watched format: its best idea goes first,
    or a format that lives from a choice would be used for a film without one."""
    good = []
    for key in verdict.get("ranking") or []:
        v = verdict["verdicts"].get(str(key)) or {}
        if str(key) in ideas and J.yes(v.get("story")) and not str(v.get("repeat", "new")).lower().startswith("repeat"):
            good.append(ideas[str(key)])
    mine = next((i for i in good if own in KINDS and kind(i) == own), None)
    if mine:
        good.remove(mine); good.insert(0, mine)
    most = max(want, math.ceil(len(ideas) / KEEP)); half, first, later, count = max(1, math.ceil(most / 2)), [], [], {}
    for idea in good:
        k = kind(idea); count[k] = count.get(k, 0) + 1
        (first if count[k] <= half else later).append(idea)
    return (first + later)[:most]  # another kind goes first; the same kind again only when nothing else is good enough


def people(root, platform, picks):
    """Why people act on this format and what a brand can be in it, as the scout wrote it down: the writer must know what it is for, not only how it moves."""
    out = {}
    for source, code in picks:
        path = root / f"{source}.json"
        data = core.read(path) if source and code and path.is_file() else {}
        row = ((data.get("formats") or {}).get(platform) or {}).get(code) or {}
        move, links = row.get("transfer") or {}, {str(e.get("url")) for e in row.get("examples") or []}
        seen = ((data.get("coverage") or {}).get(platform) or {}).get("breakout") or {}
        said = [str(x.get("why"))[:300] for x in seen.get("seen") or [] if isinstance(x, dict) and str(x.get("url")) in links]
        for name, value in (("why_people_act_on_it", move.get("driver")), ("what_the_brand_can_be_in_it", move.get("job")), ("what_they_write_under_it", " / ".join(said))):
            if value:
                out[name] = " / ".join(x for x in (out.get(name), str(value)[:500]) if x)
    return out


def together(groups, taste, sisters=(), up=None):
    """The formats wrote and picked side by side and could not see each other. One look at all of them: two films of one order must never be the same film."""
    keep = ("id", "title", "kind", "words", "subject", "want", "turn", "ending", "brand_job", "fact") + (("first_picture", "comment", "lands_on", "only_here") if up else ())
    rows = {g: dict(films=want, how_it_works=card["format"].get("structure_basis") or card["format"].get("payoff"), voice=card["format"].get("voice"),
                    ideas=[{k: i.get(k) for k in keep} for i in pool]) for g, (card, want, pool) in groups.items()}
    others = "\nALREADY CHOSEN IN OTHER PARTS OF THIS ORDER, each with its kind. These stay: an idea that is the same film as one of them has to go\n" + "\n".join("- " + x[:400] for x in sisters) + "\n" if sisters else ""
    return f"""Several short videos of one order will be posted next to each other. The ideas below were chosen format by format, and nobody has looked at them together yet.

WHAT THE OWNER WANTS
{taste}

THE FORMATS, each with its ideas, best first, and how many films it makes
{json.dumps(rows, ensure_ascii=False, indent=1)}
{others}
A person who sees them on one evening must not say "they made that one already". Two ideas are the same film when the everyday problem and the way it is solved are alike, also with other animals or another title, or when the same part of the brand solves both in the same way. Then keep the one that is stronger or fits its format better, and name the other one.
- "same": every idea that has to go, with the id of the one it repeats and why. Empty when all of them differ.
- "order": for each format its remaining ideas, best first. First comes the one that shows best what this format is good at and that makes the whole set the most varied: other feelings, other parts of the brand, other places and light. No kind should make more than half of the whole order while another good idea is left.
{up.TOGETHER if up else ""}
Shape: {{"same":{{"idea id":"same as idea id: why"}},"order":{{"format":["idea ids, best first"]}}}}"""


def sorted_out(answer, pools):
    """The pools as the look at the whole set left them: what repeats is taken out, the rest in its order. An answer that names nothing known changes nothing."""
    same = {str(k) for k in (answer.get("same") or {})}; left = {}
    for g, pool in pools.items():
        order = [str(k) for k in (answer.get("order") or {}).get(g) or []]; stay = [i for i in pool if str(i["id"]) not in same]
        left[g] = sorted(stay, key=lambda i: order.index(str(i["id"])) if str(i["id"]) in order else len(order))
    return left


def spare(verdict, ideas):
    """What is left when the picker ranked nothing: every whole, new story, best first. The report names it. Its low marks are notes, no reason to leave a film unmade."""
    rows = [(pull(v), str(k)) for k, v in verdict["verdicts"].items() if isinstance(v, dict) and str(k) in ideas and J.yes(v.get("story"))
            and not str(v.get("repeat", "new")).lower().startswith("repeat")]
    return [ideas[k] for _, k in sorted(rows, key=lambda r: -r[0])]


def untold(answer):
    text = str(answer or "").strip().lower()
    return not text or text.startswith(("cannot tell", "can't tell", "not sure", "i don't know", "unclear", "no idea"))


def nobody(answer):
    text = str(answer or "").strip().lower().strip('."\'')  # only a "nobody" that is the answer counts: "my mum, because nobody ever thanks her" names somebody
    return bool(not text or re.fullmatch(r"no|n/?a|-+|nope|nil|null", text) or re.match(r"(\w+,? )?(nobody|no one|no-one)\b", text) or re.search(r"\bsend (it|this|that) to (nobody|no one|no-one)\b|\b(not|wouldn.t|never) (really )?send\b", text) or text.startswith(("none", "cannot tell")))


def acts(r):
    """Would this person do anything with it: send it to somebody, or write more than an emoji under it."""
    said = str(r.get("comment") or "").strip()
    silent = re.match(r"\W*(nothing|none\b|cannot tell|n/a|(i )?(would not|wouldn.t|don.t))", said.lower())
    return not nobody(r.get("send")) or (not silent and len(re.findall(r"\w+", said)) >= 3)
