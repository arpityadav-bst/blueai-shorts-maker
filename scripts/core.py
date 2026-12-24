"""One local caller for the shared Brand Integration V3 component."""
import json
import math
import os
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


YES = r"\b(yes|yep|yeah|yup|ya|sure|ok|okay|go|going|upload|proceed|continue|approved?|do it|do that|fine|good|great|perfect|publish|post|send|ship|start|render|make|create|develop|generate|allow|authori[sz]e|claim|absolutely|definitely|haan|han|haa|ha|hanji|ji|theek|thik|kar ?do|kardo|kijiye|karo|bhejo|bhej do|daal do|dal do|chalo|bana ?o|bana do|sahi)\b|हाँ|हां|ठीक|कर दो|करो|भेज|डाल दो|अपलोड|चलो|बना|सहमत|\U0001F44D|\U0001F44C|\u2705"
NO = (r"\?|\b(no|nope|nah|not|never|none|cannot|cant|wont|dont|isnt|arent|\w+n['\u2019]t|stop|wait|maybe|perhaps|cancel|hold|hang on|later|skip|forget|leave|drop|remove|change|fix|redo|instead|unless|until|before|after|once|if|but|except|without|let me|think|nahi|nahin|nhi|nai|mat|mt|ruko|ruk|rukiye|rukna|rehne|rahne|chhod\w*|chod\w*|baad|pehle|abhi)\b"
      r"|^\W*na\b|(?<![\u0900-\u097F])(मत|नहीं|नही|ना|रुक\w*|रहने|बाद|पहले|अभी|छोड़\w*)(?![\u0900-\u097F])|रुक")
HARMLESS = (r"\b(no|without)( any| more| further)* (problems?|changes?|issues?|worries|objections?)( (needed|required))?\b|\bcan['\u2019]?t wait\b|\bno\.? ?(?=\d)|\bafter all\b|\bno need to (wait|ask|worry)\b|\b(don['\u2019]?t|do not) (wait|worry|change (anything|a thing))\b"
            r"|\babhi (?=kar|bhej|upload|daal|dal)|\bgo ahead\b(?= and|,|$| with)")


def willing(words):
    """Whether somebody's words read as a yes: a word that says yes, and nothing that says no, wait, change something, or asks. For steps that stay on this computer."""
    said = re.sub(r"\s+", " ", str(words).lower())
    return bool(re.search(YES, said)) and not re.search(NO, re.sub(HARMLESS, " ", said))


CONSENT = set("yes yep yeah yup ya sure ok okay go upload proceed approve approved confirm confirmed agreed post publish send ship claim absolutely definitely perfect great good fine haan han haa ha hanji ji theek thik sahi bilkul kar kardo karo kijiye bhejo bhej daal dal daalo chalo "
              "हाँ हां जी ठीक सही बिल्कुल कर करो भेज भेजो डाल डालो चलो अपलोड सहमत \U0001F44D \U0001F44C \u2705".split())
FILLER = set("a an the all both everything every each it its that them these those this i i'm im we you do does is are looks look love like really very so and with of on to in for as now right away please pls just ahead film films video videos reel reels short shorts file files number no. "
             "campaign list team instagram insta youtube only first second third last one two three four five boss bro yaar man thanks thank am good's let's lets us be can will may "
             "do de dena dijiye sab sabhi saare sare dono na hai hain h abhi inko isko yeh ye wo woh main mein ko par pe bhi aur "
             "दो दे देना दीजिए सब सभी सारे दोनों ना है हैं हूँ हूं मैं अभी इनको इसको यह ये को पर भी और".split())


def plain_yes(words, names=""):
    """For what can never be undone: every single word belongs to a plain yes, in English, Hindi or Hinglish (`names`: the brand and the campaign may be named too).
    A list of forbidden words is never complete ("band karo", "post it tomorrow"), so a word this does not know means: ask once more."""
    said = re.sub(r"\s+", " ", str(words).lower())
    if "?" in said:
        return False
    cut = lambda x: [w for w in re.split(r"[\s,.!;:()\"“”|/_+-]+", x.replace("\u2019", "'").replace("\ufe0f", "").replace("।", " ")) if w]
    left = cut(re.sub(HARMLESS, " ", said)); known = CONSENT | FILLER | set(cut(names.lower()))
    return any(w in CONSENT for w in cut(said)) and all(w in known or w.isdigit() for w in left)
