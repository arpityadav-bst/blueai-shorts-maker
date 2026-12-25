"""What already exists for a brand outside this run, so the idea picker never repeats it:
the team's shared list of videos (when settings.json names one) and the other parts of the same large order."""
import hashlib, json, re, subprocess
from pathlib import Path
import core, paths


def mark(brand):
    """How a brand is written at the start of its rows' ids. A name without one Latin letter or digit gets a short fixed code."""
    slug = re.sub(r"[^a-z0-9]+", "-", brand.lower()).strip("-")
    return slug or "brand-" + hashlib.sha256(brand.strip().lower().encode()).hexdigest()[:8]


def team(brand):
    """Rows of the team's video list that belong to this brand, as short lines."""
    return [f"Already made by the team ({r.get('id')}): {str(r.get('hook') or '')[:120]} | {str(r.get('concept') or '')[:330]}" for r in team_rows(brand)]


def team_rows(brand):
    """Rows of the team's video list that belong to this brand. The list is a JSON-lines file with id, concept, hook, status
    (settings.json "registry": its path). Named but unreadable stops the batch: making videos blind to the team's list is how repeats happen."""
    path = getattr(paths, "REGISTRY", None)
    if not path:
        return []
    core.check(Path(path).is_file(), f'settings.json names a team video list that is not there: {path}. Fix the path, or take "registry" out to work without it')
    slug = re.sub(r"[^a-z0-9]+", " ", brand.lower()).strip()
    first = slug.split()[0] if slug else ""
    word = first if len(first) >= 5 and first not in ("the", "blue", "super", "smart", "first") else slug  # "Sunny Stays Goa" is found as sunny; a short or common first word needs the whole name
    rows = []
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        where = ("id",) if len(word) < 5 else ("id", "concept", "title", "notes")  # a very short name is only trusted in the row's id
        if not isinstance(r, dict) or r.get("status") == "dropped":
            continue
        told = " ".join(str(r.get(k, "")) for k in where).lower()
        own = str(r.get("id", "")).lower().startswith(mark(brand) + "-")  # written by this skill
        if own or (re.search(rf"(?<![a-z0-9]){re.escape(word)}(?![a-z])", re.sub(r"[^a-z0-9]+", " ", told)) if word else brand.strip().lower() in " ".join(str(r.get(k, "")) for k in ("concept", "title", "notes")).lower()):
            rows.append(r)
    return rows


def own(brand, home=None):
    """This skill's own films of the brand, as short lines. A film that only tested the skill was never made for anybody."""
    made = (home or core.HOME) / "state/made.jsonl"
    rows = [json.loads(x) for x in made.read_text(encoding="utf-8").splitlines() if x.strip()] if made.is_file() else []
    return [f"{r['title']}: {r['subject']}. {r['turn']} Ends: {r['ending']}" for r in rows if r["brand"] == brand and not r.get("test")]


def parts(root):
    """The ideas of the other parts of the same large order (RUN-f01, RUN-f02, ...), which are made side by side."""
    found = re.fullmatch(r"(.+)-f\d+[a-z]?", root.name)
    rows = []
    for other in sorted(root.parent.glob(found[1] + "-f*")) if found else []:
        state = other / "batch/state.json"
        if other == root or not state.is_file():
            continue
        doc = core.read(state)
        picked = [i for pool in (doc.get("pool") or {}).values() for i in pool]  # picked a moment ago, no film has it yet
        for idea in [f.get("idea") for f in doc["films"].values() if f.get("state") != "short"] + picked:
            if idea:
                rows.append(f"In another part of this order ({idea.get('kind', 'no kind')}): {idea.get('title')}: {idea.get('subject')}. {idea.get('turn')} Ends: {idea.get('ending')}")
    return rows


def titles(root):
    """The titles already written in the other parts of the same large order, so no two films of one order go out under the same one."""
    found = re.fullmatch(r"(.+)-f\d+[a-z]?", root.name)
    rows = []
    for other in sorted(root.parent.glob(found[1] + "-f*")) if found else []:
        state = other / "batch/state.json"
        if other != root and state.is_file():
            rows += [str(f["post"]["title"]) for f in core.read(state)["films"].values() if (f.get("post") or {}).get("title")]
    return rows


def fresh():
    """Brings the team's list up to date before ideas are chosen. Only looking: a list that cannot be brought up to date is read as it lies here. Returns why it could not, or nothing."""
    path = getattr(paths, "REGISTRY", None)
    if path and Path(path).is_file():
        try:
            got = subprocess.run(["git", "-C", str(Path(path).parent), "pull", "--ff-only", "-q"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
            return " ".join((got.stderr or got.stdout or "git pull failed").split())[:160] if got.returncode else ""
        except (OSError, subprocess.SubprocessError) as error:
            return str(error)[:160]
    return ""


def others(root, brand, tell=lambda why: None):
    tell(fresh())
    return team(brand) + parts(root)
