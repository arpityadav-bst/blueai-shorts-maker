"""What already exists for a brand outside this run, so the idea picker never repeats it:
the team's shared list of videos (when settings.json names one) and the other parts of the same large order."""
import json, re
from pathlib import Path
import core, paths


def team(brand):
    """Rows of the team's video list that belong to this brand, as short lines. The list is a JSON-lines file with id, concept, hook, status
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
        if r.get("status") != "dropped" and word and re.search(rf"(?<![a-z0-9]){re.escape(word)}(?![a-z])", re.sub(r"[^a-z0-9]+", " ", " ".join(str(r.get(k, "")) for k in where).lower())):
            rows.append(f"Already made by the team ({r.get('id')}): {str(r.get('hook') or '')[:120]} | {str(r.get('concept') or '')[:330]}")
    return rows


def parts(root):
    """The ideas of the other parts of the same large order (RUN-f01, RUN-f02, ...), which are made side by side."""
    found = re.fullmatch(r"(.+)-f\d+[a-z]?", root.name)
    rows = []
    for other in sorted(root.parent.glob(found[1] + "-f*")) if found else []:
        state = other / "batch/state.json"
        if other == root or not state.is_file():
            continue
        for film in core.read(state)["films"].values():
            idea = film.get("idea")
            if idea and film.get("state") != "short":
                rows.append(f"In another part of this order: {idea.get('title')}: {idea.get('subject')}. {idea.get('turn')} Ends: {idea.get('ending')}")
    return rows


def others(root, brand):
    return team(brand) + parts(root)
