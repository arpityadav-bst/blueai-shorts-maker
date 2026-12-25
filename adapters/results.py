"""Write down what became of posted films. It reads; it posts nothing, likes nothing, follows nobody and writes into no list but state/results/ of this skill.

  python -B -X utf8 adapters/results.py BRAND FILE            a file (or - for pasted text) with one film a line, as a person reads it on the account's own pages:
      He Cannot Rest | at 72h | reach 2100 | sends 40 | saves 12 | comments 9 | watch 21.5 | follows 3 | out 2026-12-29T18:00 | others 1 | comment "so cute" | question "Where is this?"
      the first part is the film's title, its id (RUN/SLOT/N) or its id in the team's list. "at" is one of 1h, 24h, 72h, 7d. Leave out what you cannot see: empty is not nought. JSON lines work too.
  python -B -X utf8 adapters/results.py BRAND --account NAME --platform instagram --followers 4100 --usual 900 --posts-a-week 5
      the account before our first film: usual is the middle reach of its last 20 posts. Without it no number can be compared
  python -B -X utf8 adapters/results.py BRAND --youtube CHANNEL_LINK    what the public channel page gives (title, views, days). YouTube shows no sends, saves, watch time or follows there
  python -B -X utf8 adapters/results.py BRAND --map LIST.json           one time, for films uploaded before films had ids: finds run and slot for each row of the team's list. Reads that list as it lies, pulls nothing, guesses nothing
"""
import argparse, json, re, subprocess, sys, unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "adapters")]
import core, posted

FIELDS = {"reach": "reach", "views": "reach", "plays": "reach", "sends": "sends", "shares": "sends", "saves": "saves", "comments": "comments", "follows": "follows", "watch": "average_watch_s"}
def plain(t):
    """A title as bare words, without its hashtags. The vowel signs of Hindi are marks, not letters, and stay."""
    words = re.sub(r"#\S+", " ", str(t or "").lower()); return " ".join("".join(c if unicodedata.category(c)[0] in "LMN" else " " for c in words).split())


def amount(t):
    """2,100 or 2.1k or 2,1k or 1.2M as a number. 2.100 may be two thousand or two: that is asked again, not guessed."""
    m = re.fullmatch(r"([\d.,]+)\s*([kmKM]?)", str(t).strip())
    if not m or re.fullmatch(r"\d{1,3}(\.\d{3})+", m[1]): return None
    body = m[1].replace(",", ".") if m[2] and re.fullmatch(r"\d+,\d{1,2}", m[1]) else m[1].replace(",", "") if m[2] or re.fullmatch(r"\d{1,3}(,\d{2,3})+|\d+(\.\d+)?", m[1]) else None
    try: n = float(body) * {"": 1, "k": 1e3, "m": 1e6}[m[2].lower()]
    except (TypeError, ValueError): return None
    return int(n) if n == int(n) else n


def given(row):
    """A row handed over as JSON, held to the same shape as a pasted line: every number a number, every list a list."""
    out, no = dict(name=row.get("name") or row.get("film") or row.get("title"), at=str(row.get("at") or ""), top_comments=[], questions=[]), []
    for key, value in row.items():
        name = FIELDS.get(key, key)
        if value is None: continue
        if name in posted.NUMBERS:
            n = value if isinstance(value, (int, float)) and not isinstance(value, bool) else amount(value)
            if n is None: no.append(f"{key} {value}"[:80])
            else: out[name] = n
        elif key in ("top_comments", "questions", "comment", "question"): out[{"comment": "top_comments", "question": "questions"}.get(key, key)] += [str(x) for x in (value if isinstance(value, list) else [value])]
        elif key in ("went_out", "out", "account", "posted_id"): out["went_out" if key == "out" else key] = str(value)
        elif key in ("others_that_day", "others") and str(value).isdigit(): out["others_that_day"] = int(value)
        elif key not in ("name", "film", "title", "at", "kind", "platform", "read_on"): no.append(f"{key} {value}"[:80])
    return out, no


def told(line):
    """One pasted line as a row, with what could not be read."""
    if line.lstrip().startswith("{"): return given(json.loads(line))
    parts = [p.strip() for p in line.split("|")]; row, no = dict(name=parts[0], top_comments=[], questions=[]), []
    for p in filter(None, parts[1:]):
        key, _, value = p.partition(" "); key, value = key.lower().rstrip(":"), value.strip()
        if key in FIELDS and amount(value) is not None: row[FIELDS[key]] = amount(value)
        elif key == "at" and value in posted.AT: row["at"] = value
        elif key == "out" and re.match(r"\d{4}-\d\d-\d\d", value): row["went_out"] = value
        elif key == "others" and value.isdigit(): row["others_that_day"] = int(value)
        elif key in ("comment", "question"): row["top_comments" if key == "comment" else "questions"].append(value.strip('"'))
        else: no.append(p)
    return row, no


def which(name, films):
    """The one film this name means, by its id, the id it has in the team's list, or its title. None when none or two fit."""
    if name in films: return films[name]
    hit = [f for f in films.values() if name and (name in (f.get("listed_as"), f.get("posted_id"), *f.get("names", [])) or plain(name) and plain(name) in [plain(t) for t in (f.get("title"), *f.get("titles", []))] or len(plain(name)) > 12 and plain(f.get("listed_title")).startswith(plain(name)))]
    return hit[0] if len(hit) == 1 else None


def add(brand, new, home=None):
    path = posted.place(brand, home); path.parent.mkdir(parents=True, exist_ok=True); same = lambda r: tuple(str(r.get(k)) for k in ("kind", "film", "platform", "account", "at")); last = {same(r): r for r in posted.rows(brand, home)}
    new = [r for r in new if last.get(same(r)) != r]  # the same row twice is one; a number put back to what it was is a new row
    with path.open("a", encoding="utf-8", newline="") as out: out.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in new)
    return len(new)


def readings(brand, lines, platform="", account="", home=None):
    films, new, unknown, unread = posted.films(brand, home), [], [], []
    for line in lines:
        if not line.strip(): continue
        try: row, no = told(line)
        except ValueError: unread.append(line[:80]); continue
        unread += no; film = which(str(row.get("name") or "").strip(), films)
        if not film or row.get("at") not in posted.AT: unknown.append(f"{str(row.get('name'))[:80]}: " + ("no film of ours by this name, or two of them: give its id" if not film else 'no "at": 1h, 24h, 72h or 7d')); continue
        new.append(dict(kind="reading", film=film["id"], posted_id=str(row.get("posted_id") or ""), platform=film.get("platform") or platform, account=str(row.get("account") or account), went_out=row.get("went_out"), others_that_day=row.get("others_that_day"), at=row["at"],
                        read_on=date.today().isoformat(), **{k: row.get(k) for k in posted.NUMBERS}, top_comments=row.get("top_comments") or [], questions=row.get("questions") or []))
    kept = add(brand, new, home); have = posted.rows(brand, home)
    lacks = {r["film"]: [k for k in (*posted.NUMBERS, "went_out") if r.get(k) is None] for r in new}; bare = sorted({f"{r['platform']} {r['account']}".strip() for r in new if posted.usual(have, r["platform"], r["account"]) is None})
    return dict(status="WRITTEN" if new else "NOTHING", written=kept, **({"still_empty": {k: v for k, v in lacks.items() if v}} if any(lacks.values()) else {}), **({"not_placed": unknown} if unknown else {}), **({"not_understood": unread} if unread else {}),
                **({"usual_missing": f"No usual reach fits {', '.join(bare)}: add it with --usual, or say with --account whose readings these are. Until then these numbers are compared with nothing"} if bare else {}))


def youtube(brand, link, home=None):
    import channel_results as R
    from concurrent.futures import ThreadPoolExecutor
    channel = R.channel(link); idents = R.ask(channel + "/shorts", "--flat-playlist", "-I", "1:40", "--print", "id").split()
    with ThreadPoolExecutor(8) as pool: shorts = [r for r in pool.map(R.one, idents) if r]
    return from_youtube(brand, channel, shorts, home)


def from_youtube(brand, channel, shorts, home=None):
    import channel_results as R
    films, new = {k: f for k, f in posted.films(brand, home).items() if f.get("platform") == "youtube"}, []; mine = [(which(s["title"], films), s) for s in shorts]
    others = [s for f, s in mine if not f and s["days"] >= R.SETTLED][:20]  # the account's usual is what it does without our films
    if len(others) >= R.ENOUGH: new.append(dict(kind="account", platform="youtube", account=channel, read_on=date.today().isoformat(), followers=None, usual_reach=R.results(others)["normal_views"], posts_a_week=None))
    for film, s in mine:
        at = "7d" if s["days"] >= 7 else "72h" if s["days"] >= 3 else "24h" if s["days"] >= 1 else None
        if film and at: new.append(dict(kind="reading", film=film["id"], posted_id=s["link"], platform="youtube", account=channel, went_out=(date.today() - timedelta(days=s["days"])).isoformat(), days_out=s["days"], others_that_day=None, at=at, read_on=date.today().isoformat(), **{k: s["views"] if k == "reach" else None for k in posted.NUMBERS}, top_comments=[], questions=[]))
    return dict(status="WRITTEN" if new else "NOTHING", written=add(brand, new, home), ours_found=sum(bool(f) for f, _ in mine), usual="read" if len(others) >= R.ENOUGH else f"not known: only {len(others)} settled Shorts that are not ours",
                still_empty="YouTube's public page gives title, views and length only: watch time, sends, saves, comments and follows stay empty until a person reads them in the channel's own numbers")


def mapped(brand, listed, team, home=None):
    """Rows of the team's list laid to run and slot by the file name the upload list gives, or by run and slot in the id itself. What fits nothing is named, never guessed."""
    root = home or core.HOME; out, no = {}, []; names = [str(r.get("file")) for r in listed]; by_file = {str(r.get("file")): r for r in listed if names.count(str(r.get("file"))) == 1}; formats = {}  # a file name that stands there twice tells nothing
    pre = "|".join(map(re.escape, posted.starts(brand)))
    def fmt(run, slot, row):
        if run not in formats:
            path = root / "runs" / run / "batch/state.json"; formats[run] = core.read(path)["films"] if path.is_file() else {}
        return (formats[run].get(slot) or {})
    for r in team:
        ident = str(r.get("id") or ""); m = re.fullmatch(rf"(?:{pre})-(.+)-((?:ig|yt)-\d+)(?:-.*)?", ident); m = m if m and (root / "runs" / m[1]).is_dir() else None  # run and slot in the id itself are the surest
        hit = None if m else by_file.get(str(r.get("file") or "")); run, slot = (m[1], m[2]) if m else (hit["run"], hit["film"]) if hit else (None, None)
        if not run:
            if str(r.get("concept", "")).startswith("Shorts Maker skill"): no.append(ident)  # ours by its own first words, and nothing says which film
            continue
        film = fmt(run, slot, r); ours = [x for x in (plain((film.get("idea") or {}).get("title")), plain((film.get("post") or {}).get("title"))) if x]; went = [plain((hit or {}).get("title")), plain(r.get("title"))]
        story = any(x and (x == y or len(x) > 12 and y.startswith(x)) for x in ours for y in went); film = film if story else {}  # else the slot holds another story by now, or none that can be proven
        template = str(r.get("template") or "")
        out[ident] = dict(film=f"{run}/{slot}/{posted.number_of(film) if story else 'as-listed'}", run=run, slot=slot, platform="instagram" if slot.startswith("ig") else "youtube", format=template.split(":", 1)[-1] or "unknown", title=(film.get("idea") or {}).get("title") or (hit or {}).get("title") or r.get("title"), listed_title=r.get("title"),
                          **{k: (film.get("idea") or {}).get(k, "") for k in ("subject", "turn", "ending")})
    return out, no


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("brand"); p.add_argument("file", nargs="?"); p.add_argument("--account", default=""); p.add_argument("--platform", choices=("instagram", "youtube"), default="instagram"); p.add_argument("--youtube"); p.add_argument("--map")
    p.add_argument("--followers", type=float); p.add_argument("--usual", type=float); p.add_argument("--posts-a-week", type=float)
    a = p.parse_args(argv)
    if a.map:
        import batch_past
        path = posted.place(a.brand).with_name(posted.slug(a.brand) + "-map.json")
        out, no = mapped(a.brand, json.loads(Path(a.map).read_text(encoding="utf-8-sig")), batch_past.team_rows(a.brand))
        path.parent.mkdir(parents=True, exist_ok=True); path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8", newline=""); return dict(status="MAPPED", mapped=len(out), not_mapped=no)
    if a.youtube: return youtube(a.brand, a.youtube)
    if a.usual is not None or a.followers is not None:
        core.check(a.account, "--account NAME belongs to these numbers"); row = dict(kind="account", platform=a.platform, account=a.account, read_on=date.today().isoformat(), followers=a.followers, usual_reach=a.usual, posts_a_week=a.posts_a_week)
        return dict(status="WRITTEN", written=add(a.brand, [row]), **({} if a.usual else {"usual_missing": "Without --usual (the middle reach of its last 20 posts) nothing can be compared"}))
    core.check(a.file, "Give a file, or - and paste the lines")
    return readings(a.brand, (sys.stdin.read() if a.file == "-" else Path(a.file).read_text(encoding="utf-8-sig")).splitlines(), a.platform, a.account)


if __name__ == "__main__":
    try: print(json.dumps(main(sys.argv[1:]), ensure_ascii=False, indent=1))
    except (ValueError, OSError, subprocess.SubprocessError) as error: sys.exit(f"HOLD {type(error).__name__} {error}")
