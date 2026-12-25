"""What a brand's settings have in common, kept for its next setting: the place, the vehicle, the sign (state/library/<brand>/src, private, never in the repository).

The writer of a first setting marks such things in stage.tsx, each between two lines of its own:

  // BRAND THING FoxSign
  /** the board at the gate: <FoxSign at={[x, y, z]} /> */
  export const FoxSign = ...
  // END BRAND THING

The setting keeps drawing them itself, so nothing kept here can change a setting that exists. Once the setting passed, each marked thing is copied into a file of its own, with the setting's
imports, and type checked. A thing that cannot stand alone, or whose name the brand has already, is not kept: one line in faults.jsonl, never a lost film. `production.catalog` reads the folder, so the next setting's
writer finds the things in PARTS.md. Nothing here knows any brand."""
import re, threading
import core, batch_film as F, production, studio
from ledger import exclusive

ONE = threading.Lock()

BLOCK = re.compile(r"^[ \t]*// BRAND THING (\w+)[ \t]*\r?\n(.*?)^[ \t]*// END BRAND THING[ \t]*$", re.M | re.S)
HEAD = re.compile(r"^import\b[^;]*?from\s*[\"'][^\"']+[\"'];?[ \t]*$", re.M)
CHECK = ("--noEmit", "--jsx", "react-jsx", "--skipLibCheck", "--esModuleInterop", "--resolveJsonModule", "--module", "esnext", "--moduleResolution", "bundler", "--target", "es2022")


def short(brand):
    """The brand's short name, the way its things begin: "Fox Tea" gives "Fox". A capital, because a part written into a scene needs one."""
    word = next(iter(re.findall(r"[a-z0-9]+", str(brand).lower())), ""); return word.capitalize() if word[:1].isalpha() else "Brand" + word


def marked(src, brand):
    """The things marked in a stage: {name: text of the file}, and why others are none."""
    head, things, no = "\n".join(HEAD.findall(src)), {}, []
    for name, body in BLOCK.findall(src):
        made = re.findall(r"^export\s+(?:const|function)\s+(\w+)", body, re.M)
        if not re.fullmatch(short(brand) + r"[A-Z]\w*", name): no.append(f"{name}: a brand's thing begins with \"{short(brand)}\" and a capital letter")
        elif made != [name]: no.append(f"{name}: its block must export exactly this one name, it exports {', '.join(made) or 'nothing'}")
        elif name in things: no.append(f"{name}: marked twice")
        else: things[name] = head + "\n\n" + body.strip() + "\n"
    return things, no


def alone(build, name):
    """Whether the thing stands on its own: the type check of its file beside the kit's and the brand's. Empty when it does."""
    code, out = F.run(build, "node", studio.RUNTIME / "node_modules/typescript/bin/tsc", *CHECK, f"src/{name}.tsx")
    return "" if not code else out[:300]


def keep(batch, build, check=alone):
    """After the first film of a setting passed. Returns the names that were kept. Whatever goes wrong here never costs the film."""
    if core.is_test(batch.cfg) or not (build / "src/stage.tsx").is_file(): return []  # a test writes nothing that other runs of the brand would find
    try: return _keep(batch, build, check)
    except Exception as error: batch.note("faults.jsonl", film=None, fault="Nothing was kept for the brand's next setting: " + str(error)[-300:]); return []


TAKEN = "the brand has a thing of this name already, the first one stays"


def taken(brand, name):
    """Looked up on the disk each time: the catalog remembers what it read at the start of the run."""
    production.catalog.cache_clear(); files, pieces, _ = production.catalog(brand); return name in pieces or name + ".tsx" in files


def _keep(batch, build, check):
    brand = batch.brief["brand"]; folder = production.library(brand); kept = []
    things, no = marked((build / "src/stage.tsx").read_text(encoding="utf-8-sig"), brand)
    for name, text in things.items():
        if taken(brand, name): no.append(f"{name}: {TAKEN}"); continue
        trial = build / "src" / (name + ".tsx"); trial.write_text(text, encoding="utf-8", newline="")
        wrong = check(build, name); trial.unlink()
        if wrong: no.append(f"{name}: it cannot stand alone: {wrong}"); continue
        with ONE, exclusive(folder.parent / "keep.lock"):  # another film or another batch may have kept one of this name while this one was checked
            if taken(brand, name): no.append(f"{name}: {TAKEN}"); continue
            folder.mkdir(parents=True, exist_ok=True); new = folder / (name + ".tmp"); new.write_text(text, encoding="utf-8", newline="")
            new.replace(folder / (name + ".tsx")); production.catalog.cache_clear(); kept.append(name)
    for why in no: batch.note("faults.jsonl", film=None, fault="Not kept for the brand's next setting. " + why)
    return kept
