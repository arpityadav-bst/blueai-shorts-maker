"""Lean checks ("build": {"lean_checks": true}): fewer rounds of the writers, with every guard kept. Off for every run that does not say so.

Why (27 Dec 2026, an audit of sixteen stored films): a film's readers are many but quick (about 72 of its 86 jobs, about 13 of its 42 minutes). The
minutes are the writer rounds they set off, and those always ran to their cap: every script was rewritten twice (19 of 19) and every film mended twice
(16 of 16), because a remark that earns one more round was left after every single viewing (54 of 54). The owner, the same day: quality is what a
person meets who watches the whole film once, at its own speed, on a phone. A hunt through single frames is advice at most. Nothing is dropped only
because it is small, and what breaks the film or the brand always counts.

  a. A further round needs a remark a viewer would feel. A remark that earns a script or a film one more mending today (said by two, a fault at a
     named second, a question the story lives from) earns it only when it is also FELT. Who says so is whoever makes that round's list of remarks
     anyway, with one more plain field and "when in doubt, yes": the reader of the one list when several read or watched, the marker for what one
     stranger alone said. What one viewer's slow second look found has nobody behind it who sorts it: it counts as felt, and the answerer, who is
     asked about it as ever, weighs it by the same sentence. No job is added. What breaks the film or the brand never goes through this. A remark
     that is not felt is not lost: it goes on as advice, and the report says so.
  b. The third reading of a script has no stranger (the single stranger of that reading changed nothing in 19 of 19 scripts). The truth check, the
     cast reader and the heart check run as ever. A script whose reading before found something that breaks it keeps its stranger.
  c. Side by side, where nothing needs the answer before: a viewer's marker works while that viewer looks again slowly (it needs only what was told
     and answered), and questions that were dropped because a line changed are written while the film is rendered, not before its viewers.

Not proven on a film. Whether lean films are as good is for one film made both ways and seen blind. Nothing here knows any brand, format or film."""
import json, re

import batch_clear as C, batch_jobs as J, batch_remarks as M

ADVICE = "Advice, and no reason for one more mending: a person who watches the whole film once, at its own speed, would not notice it and mind"
ALWAYS = ("Always yes, also when it was only for a moment: anybody who could be under 18, anything that can be taken as somebody hurt or dead, a body part or somebody undressed, "
          "another brand, a famous character, a robot standing for an AI, money or a web address, something untrue about the product or the place.")
STRICT = re.compile(r"\.com\b|\b(child|children|kids?|boys?|girls?|teen\w*|toddler\w*|bab(?:y|ies)|minors?|under ?(?:age|18)|school(?:boy|girl)\w*|years? old|very young|drown\w*|dead|lifeless|passed away|accident\w*|dies|died|dying|death|kill\w*|murder\w*|suicid\w*|corpse\w*|"
                    r"injur\w*|hurts?|wound\w*|blood\w*|bleed\w*|breath(?:es|ing)|naked|no clothes|private parts?|penis\w*|breasts?|buttocks|bare bottom|nude|undress\w*|topless|rude|obscene|sexual\w*|logos?|robots?|mascots?|mickey|rs\.? ?\d+|www|false|rupees?|dollars?|prices?|money|website|web address|untrue|not true|mislead\w*|"
                    r"(?:another|other|different|rival|famous)(?:\s+\w+){0,2}\s+(?:brands?|compan(?:y|ies)|products?|resorts?|hotels?))\b", re.I)  # words that may stand for what is always strict: a remark that holds one counts as felt, whoever said no. A false hit only means one more round, as without the switch
ONCE = "would a person who watches the whole video once, at its own speed, on a phone, notice this and mind?"
FELT = ('- "felt": yes or no. ' + ONCE[0].upper() + ONCE[1:] + " Yes for whatever such a viewer meets, however small it is: something they do not follow, a picture that is empty, broken or looks rude, "
        "a figure who looks undressed, a line nobody understands, a moment that is dull or over too fast. No only when it takes a stopped picture or a slow second look to find it (a hand that does not quite grip, "
        "a thing that floats for half a second). That two people said it weighs for yes. " + ALWAYS + " When in doubt, yes.\n")
SAID = (' and "felt": "no" only when it is so small an aside that somebody else who watches the whole video once, at its own speed, on a phone, would not notice it and mind; "yes" for everything else, and when in doubt. ' + ALWAYS)
UNREAL = "The drawn place or thing is not the real one"  # said by a viewer who was shown the real one: something untrue about it, always strict
SLOW = "Picture fault"  # what a slow second look found: not told of anybody's own accord
OLD_RULES = ('- A remark that starts with "Said again by another viewer" was made by two strangers who know nothing of each other. That is no matter of taste any more: it is mended, unless mending it would spoil something that matters more. Then name what.\n'
             '- "Picture fault at" a second is something that looks wrong on the screen: it is mended.')
RULES = ("- The one question for every remark: " + ONCE.replace("video", "film") + " If yes, it is mended, however small it is, and also when one stranger alone said it. " + ALWAYS + " When in doubt, yes.\n"
         "- If only somebody who stops the film and looks through its pictures would find it, it is advice: it stays, and its reason says that a viewer of the whole film would not notice it.\n"
         '- A remark that starts with "Said again by another viewer" was made by two strangers who know nothing of each other. That weighs for yes: it is mended, unless the answer to the question above is a plain no, or mending it would spoil something that matters more. Then name what.\n'
         '- "Picture fault at" a second was found in a slow second look. It is mended when it would be seen at the film\'s own speed: a picture that is empty or broken, a shape that looks rude or like a body part, a figure who looks undressed, a face that is covered, '
         "a thing that is suddenly another, anything that can be taken as somebody hurt at the brand's own place. It is advice when it takes a stopped picture to find: a hand that does not quite grip, a thing that floats for half a second.")


def on(batch):
    return bool((getattr(batch, "build", None) or {}).get("lean_checks"))


# ---- a. a further round needs a remark a viewer would feel
def said_no(value):
    """Only the bare word no. No answer, an empty one, a doubt or "no idea" counts as felt."""
    return value is not None and J.exactly(value, "no")


def felt(x):
    """Whether a remark counts as felt: every remark does until whoever sorted it said no. What breaks the film or the brand always does, and so does a
    remark that says such a thing in a viewer's own words ("for a second I thought he had drowned"). What was advised ("Do: ...") is not what was seen."""
    import batch_judge as V
    return not (isinstance(x, dict) and x.get("felt") is False) or bool(V.broken([x])) or bool(STRICT.search(M.text(x).split(". Do: ")[0]))


def weighty(batch, told):
    """batch_judge.weighty, read the same way wherever one more round is decided: with the switch, only remarks that are felt can earn it."""
    import batch_judge as V
    return V.weighty([x for x in told if felt(x)] if on(batch) else told)


def listing(batch, form):
    """The prompt of the one list (batch_round.LIST), with one more plain field for each cause."""
    if not on(batch): return form
    return form.replace('- "habit":', FELT + '- "habit":', 1).replace('"habit":""}}]}}', '"habit":"","felt":"yes or no"}}]}}')


def cause(batch, c, mine, line):
    """One cause of the one list as it goes to the maker: marked as not felt when its reader said a plain no. Never for a question the story lives from (that
    mark goes with it: the list gives it new words), and never for what two people told of their own accord after one watch: it was noticed, and who
    makes the list never saw the film. What only slow second looks found is nobody's telling. And never when what the viewers themselves said holds something that is always strict: the list
    says it in new words, and "for a moment I thought he had drowned" became "the empty pool stays too long"."""
    if not on(batch): return line
    if any(str(x).startswith(C.VITAL) for _, x in mine): return dict(text=line, vital=True)
    if any(STRICT.search(str(x)) or str(x).startswith(UNREAL) for _, x in mine): return line
    told = {n for n, x in mine if not str(x).startswith(SLOW)}
    return dict(text=line, felt=False) if isinstance(c, dict) and said_no(c.get("felt")) and len(told) < 2 else line


def marker(batch, form):
    """The marker's prompt (batch_clear.mark), with one more plain field for each remark. One stranger's remarks never reach a one list, so the marker says it."""
    if not on(batch): return form
    return lambda rows: (' was about the same thing,' + SAID).join(form(rows).rsplit(' was about the same thing.', 1)).replace('"again":"yes or no"}', '"again":"yes or no","felt":"yes or no"}')


def alone(batch, given, g, told):
    """What one stranger alone said, as batch_clear.findings made it into lines, with those marked that their marker called not felt.
    When several read or watched, the one list decides for each cause and nothing is marked here."""
    rows = [r for r in (g.get("marks") or {}).get("remarks") or [] if isinstance(r, dict) and str(r.get("about") or "").strip()] if on(batch) and len(given) == 1 else []  # the remarks findings turns into lines, in its order: they are its last lines
    if not rows or len(rows) > len(told): return told
    return told[:len(told) - len(rows)] + [dict(text=x, felt=False) if said_no(r.get("felt")) else x for r, x in zip(rows, told[len(told) - len(rows):])]


def weighed(batch, form):
    """The answerer's prompt (batch_judge.WEIGH), with the owner's question in the place of "said by two is mended" and "a fault at a second is mended"."""
    if not on(batch): return form
    return form.replace(OLD_RULES, RULES) if OLD_RULES in form else form.replace("\n\nShape:", "\n" + RULES + "\n\nShape:")


def advice(batch, film, told, more):
    """After the answerer: a remark that would have earned one more mending and stays because it is not felt says so where the report reads it."""
    if on(batch):
        import batch_judge as V
        back, why = M.texts(more), film.setdefault("why_left", {})
        for x in told:
            if not felt(x) and V.weighty([x]) and M.text(x) not in back:
                had = str(why.get(M.text(x)) or ""); why[M.text(x)] = ADVICE + ("" if not had or had.startswith(("No reason was given", ADVICE)) else ". " + had)
    return more


# ---- b. the third reading of a script has no stranger
def read(batch, film, found, bare=False):
    """After every reading: whether it was really read, found nothing that breaks the story or the brand, and every question the story lives from arrived.
    The next reading goes by this. `untold`: this reading had no stranger."""
    if on(batch):
        import batch_judge as V
        film["read_whole"] = not V.broken(found) and not M.has(found, V.UNREAD) and not any(M.starts(x, C.VITAL) or isinstance(x, dict) and x.get("vital") for x in found); film["untold"] = bool(bare)
    else: film.pop("read_whole", None); film.pop("untold", None)  # the switch was taken out between two sittings: nothing old stays


def stumbled(batch, film, rows):
    """What strangers still stumbled over, for whoever draws the film. A reading without a stranger adds to what the stranger of the reading before said and
    never wipes it: nobody told the last version back, so nobody knows that its rewrite cured it."""
    return rows + [x for x in film.get("stumbled") or [] if not M.has(rows, M.text(x))] if on(batch) and film.get("untold") else rows


def unread(batch, films):
    """The slots of the scripts that no stranger tells back at this reading: mended twice already, and the reading before found nothing that breaks them.
    A script that was written again because nobody could follow it, because something in it was untrue, or because a question the story lives from did not
    arrive whole, is told back as ever."""
    return {f["slot"] for f in films if on(batch) and f.get("fixes", 0) >= 2 and f.get("read_whole") and not f.get("broken")}


# ---- c. side by side
def early(batch, film, told, said, marked, into):
    """The marker of one viewer, begun while that viewer looks again slowly: it needs only what was told and answered. into: {what the viewer told and answered: its marks}.
    Returns what to wait for, or nothing. A marker that fails here says nothing: the usual one after the look marks that viewer."""
    if not on(batch) or into is None: return None
    import batch_fast
    def work():
        try:
            mine = f"{film['slot']}#1"; got = marked(batch, [(film, mine, told, said)]).get(mine)  # named after its film: the report shares a job of nobody among all of them
            if got: into[who(told, said)] = got
        except (J.Limit, J.Stop):
            raise
        except Exception:
            pass
    return batch_fast.Beside(work)


def who(told, said):
    """One viewer, by everything they said: two who tell the same in the same words and answer otherwise keep their own marks."""
    return told + "\n" + json.dumps(said, sort_keys=True, ensure_ascii=False, default=str)


def marks(batch, rows, into, marked):
    """The marks of a viewing: those made beside the second look, and the usual marker for every viewer who has none. rows: (film, id, told, answers)."""
    have = {i: into[who(told, said)] for _, i, told, said in rows if who(told, said) in into}; rest = [r for r in rows if r[1] not in have]
    return {**have, **marked(batch, rest)} if have else marked(batch, rows)


def keyed(batch, film, work):
    """`work` renders the film. When its questions were dropped because a line changed, they are written beside the render and not before its viewers:
    they need only the script. Questions that cannot be written here are asked for again at the viewing, as ever."""
    if not on(batch) or C.questions(film.get("key")): return work()
    import batch_fast, batch_view
    def write():
        try:
            batch_view.keys(batch, [film])
        except (J.Limit, J.Stop):
            raise
        except Exception:
            pass
    side = batch_fast.Beside(write); out = batch_fast.guarded(side, work); side.result(); return out
