"""One local caller for the shared Brand Integration V3 component."""
import json
import math
import os
import shutil
import tempfile
import re
import sys
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
from paths import BI, HEAVY_LOCK, HOME, RENDERER
KIT = HOME
sys.path.insert(0, str(BI / "scripts"))
import brand
from policy import check, describe, digest, file_id, read, require, text, unique, norm, local, PROFILES

PLATFORMS = {"youtube": "yt", "instagram": "ig", "tiktok": "tt"}
MODES = {"fresh", "saved", "reference", "campaign", "campaign+saved", "campaign+fresh"}
STAGES = ("scout", "ideas", "production")
brand.source_id = lru_cache(maxsize=1)(brand.source_id)


def clear(folder):
    """Takes away a folder that another part of the program handed over: a working folder of one film or of one setting, or one in the computer's own temporary place. Everything else is refused, whatever was handed over:
    the skill, any part of it, a whole run, finished films, the notes and records in state/, the brand part beside the skill, the folder the program runs in, and all that holds one of these.
    On 27 Dec 2026 a clean up was handed "." and emptied the whole skill."""
    spot, skill, bi, here, temp = Path(folder).resolve(), Path(__file__).resolve().parents[1], Path(BI).resolve(), Path.cwd().resolve(), Path(tempfile.gettempdir()).resolve(); runs, stages = (skill / "runs").resolve(), (skill / "state/stages").resolve()  # either may be a link to another drive
    run, setting = (spot.relative_to(x).parts if x in spot.parents else () for x in (runs, stages)); film = len(run) == 3 and (run[1] == "bought" or re.fullmatch("[a-z]{2}-[0-9]+", run[2]))  # every version of a film, or its paid clips
    ours = len(run) > 2 and run[1] != "films" and not film or len(setting) > 2 or len(setting) == 2 and setting[1].endswith(".part") or skill not in spot.parents and temp in spot.parents and bi not in spot.parents
    if not ours or any(spot == x or spot in x.parents for x in (skill, bi, here, temp, runs, stages)): raise ValueError(f"This folder is never removed by a clean up: {spot}")
    shutil.rmtree(folder, ignore_errors=True)


def positive(n):
    return type(n) in (int, float) and math.isfinite(n) and n > 0


def identifier(value):
    check(text(value) and re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", value), "Use simple local IDs")
    return value


def write_json(path, value, *, replace=False):
    """Publish only complete records. Unchanged checkpoints need no extra write."""
    if path.exists() and not replace:
        check(digest(read(path)) == digest(value), f"Changed {path.name}. Preserve this selection and start a new revision.")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    raw=json.dumps(value,ensure_ascii=False,allow_nan=False,sort_keys=False,separators=(",",":")).encode()
    if replace and path.exists() and path.read_bytes()==raw:
        return
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix=".pending-")
    try:
        with os.fdopen(fd,"wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        if replace:
            os.replace(tmp,path)
        elif os.name=="nt":
            # Windows rename is atomic on this volume and refuses an existing target.
            os.rename(tmp,path)
        else:
            os.link(tmp,path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def stable(path,value):
    write_json(path,value)


class Run:
    def __init__(self, name, *, snapshot=False):
        self.root = (HOME / "runs" / identifier(name)).resolve()
        check(self.root.parent==(HOME/"runs").resolve(),"Run outside local workspace")
        for name,how in (("request.json","copy references/examples/request.json"),("brief.json","print a blank one with scripts/brand.py template brief in the brand-integration folder")):
            check((self.root/name).is_file(), f"Write runs/{self.root.name}/{name} first, {how}")
        self.req = r = read(self.root / "request.json")
        require(r, "brand campaign stage mode", "Request")
        check(r["mode"] == "private", "V3 handles private local production only")
        check(r["stage"] in STAGES, "Set the requested endpoint")
        self.endpoint=r["stage"]
        self.allow_media=r.get("allow_local_media") is True
        identity=self.root/".work/identity.json"
        if identity.exists():
            from ledger import load_ledger
            ledger_state=load_ledger()
            uid=read(identity)["id"]
            extension=ledger_state.get("extensions",{}).get(uid)
            if extension:
                check(extension["request"]==digest(r),"Original request changed after extension")
                self.endpoint=extension["to"]
                self.allow_media=extension["allow_media"]
        self.brief = self.root / "brief.json"
        self.b = read(self.brief)
        check(r["brand"] == self.b["brand"] and self.b["category"] in PROFILES, "Incorrect identity or category")
        require(self.b, "market audience language product_kind", "Discovery brief")
        self.slots, self.groups = {}, {}
        for platform, rows in r["platforms"].items():
            check(platform in PLATFORMS and isinstance(rows, list) and rows, "Supply one source per requested slot")
            for i, row in enumerate(rows, 1):
                key = f"{PLATFORMS[platform]}-{i:02}"
                item = {"source": row} if isinstance(row, str) else row
                check(item["source"] in MODES, f"Unknown source for {key}")
                self.slots[key] = dict(item, platform=platform)
                if "pair" in item:
                    self.groups.setdefault(identifier(item["pair"]), []).append(key)
        check(self.slots, "No platforms selected")
        for pair, ids in self.groups.items():
            platforms = {self.slots[k]["platform"] for k in ids}
            check(len(platforms) == len(ids) >= 2, f"Pair {pair} needs distinct platforms")
        self.pilots = [k for k in self.slots if k.endswith("-01")]
        for ids in self.groups.values():
            check(not set(ids).intersection(self.pilots) or set(ids) <= set(self.pilots),
                  "Pair the first examples with each other")
        self.policy = brand.source_id()
        self.script_review=r.get("script_review","ranked")
        self.critique_mode=r.get("critique_mode","combined")
        check(self.critique_mode in ("combined","separate"),"Choose combined or separate idea critiques")
        check(self.script_review in ("ranked","sequential"),"Choose ranked or sequential script review")
        self.engine = digest({p.name:file_id(p) for p in sorted((HOME/"scripts").glob("*.py"))})
        self.methods = digest([self.policy,self.engine,file_id(BI/"references/records.md"),file_id(BI/"references/reviews.md")])
        self.legacy = {}
        self.replay = {}
        if identity.exists():
            saved = ledger_state.get("migrations",{}).get(uid)
            if saved:
                if saved["target"]!=self.methods or saved["binding"]!=digest(read(self.root/"binding.json")):
                    check(snapshot,"Checkpoint migration does not match this skill or binding")
                    self.archived=True
                    return
                self.replay = saved
                if saved.get("kind") not in ("ranked-scope","review-routing"):
                    self.legacy = saved
                self.policy = saved["source"]

    def ranked(self,key):
        return self.script_review=="ranked" and self.slots[key]["source"]!="campaign" and not self.legacy

    def combined(self):
        return self.req["method"]=="local-with-critiques" and self.critique_mode=="combined" and not self.legacy

    def stage(self, name):
        check(STAGES.index(self.endpoint) >= STAGES.index(name), f"Stop at {self.endpoint}")

    def folder(self, key):
        check(key in self.slots, "Unknown slot")
        check((self.root/key).resolve().parent==self.root,"Invalid slot path")
        return self.root / key

    @lru_cache(maxsize=None)
    def bi(self, action, key=None, **args):
        return brand.run(SimpleNamespace(action=action, brief=self.brief, binding_source=self.policy,
                                         slot=self.folder(key) if key else None, **args))

    @lru_cache(maxsize=None)
    def load(self, name):
        return read(local(self.root, name))


# ---- what a run switches on. Everything is off for a run that says nothing, for ever: films made before stay what they were.
# What new runs start with stands in references/build-defaults.json: an order writes it into the run it creates.
SWITCHES = dict(eyes=False, life=0, look3d="", landing="today", upstream=False, route=False, short_check=False, batch_draw=0, eager_read=False, wait_on_limit=False,
                new_line=False, rescue_voice=False, drop_beat=False, voice_once=False, stage_first=False, cast_plan=False, own_pace=False, ideas_wide=False, stage_stock=False, starter=False, one_look=False, heard_once=False, length_advice=False, keep_turns=False, cast_check=False, remark_ledger=False, touched_beats=False, lean_checks=False, view_gate=False, cure_check=False, named_beats=False, pace=False, brisk=False, light=False, readers=[])
READERS = ("sayback", "promise", "seats", "mute_retell", "join_viewer", "board_parade", "pickers3", "digest", "meaning", "clip_viewer", "title_again", "card_viewer", "clip_rank", "cause_label")
LANDINGS = ("today", "lead", "none")
# The looks the skill draws with three.js: the 23 of the catalogue, in its order (references/looks/threejs, DRAWN: id to its row). studio-kit/src/looks.tsx holds how each is made.
# READY: the ones that were seen moving on a finished film and hold. Only those are offered and may be chosen for a new order.
# OLD_LOOKS are from before the catalogue: still drawn, so films made in them stay what they were, never offered. No look3d at all is the setting as it was made.
CATALOGUE = Path(__file__).resolve().parents[1] / "references/looks/threejs/threejs-looks.json"
DRAWN = {r["id"]: r for r in json.loads(CATALOGUE.read_text(encoding="utf-8"))["looks"]}
OLD_LOOKS = dict(clay="like clay figures in a stop motion film: soft, matt, pressed by hand, moved on every second picture", pristine="smooth and glossy like vinyl toys: clean, bright, no outlines")
LOOKS = {**{k: r["seen"] for k, r in DRAWN.items()}, **OLD_LOOKS}
READY = [k for k, r in DRAWN.items() if r.get("ready")]
# OWN_FRAME: the looks that draw the frame themselves (every row of the kit's table with a `plan`; pbr only changes lights and materials). Stills drawn to check the staging leave such a look off,
# so a picture of the finished film and a still of its staging can never be held against each other. HELD: the looks that hold each picture for so many frames.
OWN_FRAME = [k for k in DRAWN if k != "pbr"]
HELD = {k: int(r["held"]) for k, r in DRAWN.items() if r.get("held")}


def look_of(film):
    """The look of the three.js sheet a film is drawn in, as its row, or None for a film drawn as its setting was made (or in a look from before the sheet)."""
    return DRAWN.get(str(((film or {}).get("dress") or {}).get("look3d") or ""))
NEW_RUNS = Path(__file__).resolve().parents[1] / "references/build-defaults.json"  # ships with the skill


def switches(cfg):
    """Every switch of a run with its value, from the block "build" of its batch.json. A name or a value nobody knows is an error, never silently off."""
    said = (cfg or {}).get("build")
    said = {} if said is None else said
    check(isinstance(said, dict), 'batch.json: "build" is a block of switches, {"name": value}')
    unknown = sorted(set(said) - set(SWITCHES))
    check(not unknown, f'batch.json: "build" holds {", ".join(unknown)}, which no part of the skill knows. There are: {", ".join(SWITCHES)}')
    for name, value in said.items():
        usual = SWITCHES[name]
        fits = isinstance(value, bool) if isinstance(usual, bool) else type(value) in (int, float) and math.isfinite(value) and value >= 0 if type(usual) is int else isinstance(value, type(usual))
        check(fits, f'batch.json: "build" says {name}: {value!r}. It takes a value like {usual!r}')
    out = {**SWITCHES, **said, "readers": list(said.get("readers") or [])}
    check(type(out["batch_draw"]) is int, 'batch.json: "build" says batch_draw: it takes a whole number')
    check(out["landing"] in LANDINGS, f'batch.json: "build" says landing: {out["landing"]!r}. There are: {", ".join(LANDINGS)}')
    check(out["look3d"] in ("", *LOOKS), f'batch.json: "build" says look3d: {out["look3d"]!r}. There are: {", ".join(LOOKS)}')
    strange = [str(x) for x in out["readers"] if x not in READERS]
    check(not strange, f'batch.json: "build" names readers nobody knows: {", ".join(strange)}. There are: {", ".join(READERS)}')
    return out


def new_run(folder):
    """The switches a new run starts with, written into its batch.json. What stands there already stays."""
    card = Path(folder) / "batch.json"; have = read(card) if card.is_file() else {}
    said = have.get("build", {})  # a look alone was chosen for this order: the defaults still belong beside it
    if isinstance(said, dict) and set(said) <= {"look3d"} and read(NEW_RUNS):  # nothing switched on: nothing to write
        write_json(card, dict(have, build={**read(NEW_RUNS), **said}), replace=True)


def is_test(cfg):
    """Whether a run only tests the skill ("purpose": "test" in its batch.json; any other purpose is read as one too, so a mark written loosely still holds).
    Its films never go out and never count as made, until "purpose_lifted" holds the owner's own words. "no", "not yet" or "pending" lifts nothing."""
    said = {str(k).strip().lower(): str(v or "").strip().lower() for k, v in (cfg or {}).items()}; lifted = said.get("purpose_lifted", "")
    return (bool(said.get("purpose")) or said.get("test") == "true") and (not plain_yes(lifted, "put up use run out they live online public") or bool(re.search(r"\bfor (now|us|testing)\b", lifted)))  # every word must belong to a plain yes: "waiting to be approved" lifts nothing


YES = r"\b(yes|yep|yeah|yup|ya|sure|ok|okay|go|going|upload|proceed|continue|approved?|do it|do that|fine|good|great|perfect|publish|post|send|ship|start|render|make|create|develop|generate|allow|authori[sz]e|claim|absolutely|definitely|haan|han|haa|ha|hanji|ji|theek|thik|kar ?do|kardo|kijiye|karo|bhejo|bhej do|daal do|dal do|chalo|bana ?o|bana do|sahi)\b|हाँ|हां|ठीक|कर दो|करो|भेज|डाल दो|अपलोड|चलो|बना|सहमत|\U0001F44D|\U0001F44C|\u2705"
NO = (r"\?|\b(no|nope|nah|not|never|none|cannot|cant|wont|dont|isnt|arent|\w+n['\u2019]t|stop|wait|maybe|perhaps|cancel|hold|hang on|later|skip|forget|leave|drop|remove|change|fix|redo|instead|unless|until|before|after|once|if|but|except|without|let me|think|nahi|nahin|nhi|nai|mat|mt|ruko|ruk|rukiye|rukna|rehne|rahne|chhod\w*|chod\w*|baad|pehle|abhi)\b"
      r"|^\W*na\b|(?<![\u0900-\u097F])(मत|नहीं|नही|ना|रुक\w*|रहने|बाद|पहले|अभी|छोड़\w*)(?![\u0900-\u097F])|रुक")
HARMLESS = (r"\b(no|without)( any| more| further)* (problems?|changes?|issues?|worries|objections?)( (needed|required))?\b|\bcan['\u2019]?t wait\b|\bno\.? ?(?=\d)|\bafter all\b|\bno need to (wait|ask|worry)\b|\b(don['\u2019]?t|do not) (wait|worry|change (anything|a thing))\b"
            r"|\babhi (?=kar|bhej|upload|daal|dal)|\bgo ahead\b(?= and|,|$| with)")


def willing(words):
    """Whether somebody's words read as a yes: a word that says yes, and nothing that says no, wait, change something, or asks. For steps that stay on this computer."""
    said = re.sub(r"\s+", " ", str(words).lower())
    return bool(re.search(YES, said)) and not re.search(NO, re.sub(HARMLESS, " ", said))


REFUSES = (r"\b(no|nope|nah|not|never|none|cannot|cant|wont|dont|\w+n['\u2019]t|stop|wait|maybe|perhaps|cancel|hold|hang on|later|skip|forget|what ?ev\w*|unsure|think|guess|idk|who cares|dunno|w/e|up to you|your call|what you (want|like)|as you (like|wish)|if you (must|want|like)|jo bhi|jaisa?e? (chaho|marzi)|expensive|nahi|nahin|nhi|nai|mat|mt|ruko|ruk|rukiye|rehne|rahne|baad|mehnga|mehenga)\b|\bbut\W*$"
           r"|(?<![\u0900-\u097F])(मत|नहीं|नही|रुक\w*|रहने|बाद|महंगा)(?![\u0900-\u097F])")
CHOOSES = r"\b(this one|that one|the one|go with|take|choose|chose|pick|use (it|this|that|them)|put (it|them) up|i like|i love|agreed?|le lo|lelo|wahi|yehi|yahi)\b"


def agrees(words, names=""):
    """Whether the user's words agree to a cost or choose a bought thing. They may quote the question they answer, name a file, a price and a limit.
    A shrug ("ok whatever"), a doubt or a no is no agreement. `names`: the thing itself; saying its name is choosing it ("Jessica please")."""
    said = re.sub(r"\s+", " ", re.sub(r"[\"\u201c][^\"\u201c\u201d]*\?\s*[\"\u201d]", " ", str(words))).lower()
    if "?" in said or re.search(REFUSES, re.sub(r"\b(no|not) (more|higher|over|above)( than)?\b|" + HARMLESS, " ", said)):
        return False
    return bool(re.search(YES, said) or re.search(CHOOSES, said) or any(re.search(rf"\b{re.escape(n)}\b", said) for n in re.findall(r"\w{3,}", str(names).lower())))


def cancels(words):
    """Whether the user's words cancel: they say cancel, drop or stop, and nothing that turns it round ("don't cancel") or asks."""
    said = re.sub(r"\s+", " ", str(words).lower())
    return bool(re.search(r"\b(cancel\w*|drop\w*|stop\w*|band kar\w*)\b|कैंसल|रद्द|बंद कर", said)) and not re.search(r"\?|\b(not|dont|never|\w+n['\u2019]t|mat|mt|nahi|nahin|nhi|wait|maybe|unless|if)\b|(?<![\u0900-\u097F])(मत|नहीं|नही)(?![\u0900-\u097F])", said)


CONSENT = set("yes yep yeah yup ya sure ok okay go upload proceed approve approved confirm confirmed agreed post publish send ship claim absolutely definitely perfect great good fine haan han haa ha hanji ji theek thik sahi bilkul kar kardo karo kijiye bhejo bhej daal dal daalo chalo "
              "हाँ हां जी ठीक सही बिल्कुल कर करो भेज भेजो डाल डालो चलो अपलोड सहमत \U0001F44D \U0001F44C \u2705".split())
FILLER = set("a an the all both everything every each it its that them these those this i i'm im we you do does is are looks look love like really very so and with of on to in for as now right away please pls just ahead film films video videos reel reels short shorts file files number no. "
             "campaign list team instagram insta youtube only first second third last one two three four five boss bro yaar man thanks thank am good's let's lets us be can will "
             "do de dena dijiye sab sabhi saare sare dono hai hain h abhi inko isko yeh ye wo woh main mein ko par pe bhi aur "
             "दो दे देना दीजिए सब सभी सारे दोनों है हैं हूँ हूं मैं अभी इनको इसको यह ये को पर भी और".split())


def plain_yes(words, names=""):
    """For what can never be undone: every single word belongs to a plain yes, in English, Hindi or Hinglish (`names`: the brand and the campaign may be named too).
    A list of forbidden words is never complete ("band karo", "post it tomorrow"), so a word this does not know means: ask once more."""
    said = re.sub(r"\s+", " ", str(words).lower())
    if "?" in said or re.search(r"\b(to|will|should|must) be\b", said):  # "to be approved" is not approved
        return False
    cut = lambda x: [w for w in re.split(r"[\s,.!;:()\"“”|/_+-]+", x.replace("\u2019", "'").replace("\ufe0f", "").replace("।", " ")) if w]
    left = cut(re.sub(HARMLESS, " ", said))
    if len(left) > 1 and left[-1] in ("na", "ना") and left[-2] in ("do", "karo", "kardo", "bhejo", "daalo", "dijiye", "दो", "करो", "भेजो", "डालो", "दीजिए"):
        left.pop()  # "kar do na" is a friendly yes. Anywhere else "na" says no: "na bhejo", "upload na karo"
    known = CONSENT | FILLER | set(cut(names.lower()))
    return any(w in CONSENT for w in cut(said)) and all(w in known or w.isdigit() for w in left)
