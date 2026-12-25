"""The table of makers of moving pictures: who they are, what they cost, how they want to be told.

  python -B -X utf8 adapters/makers.py            prints every maker with its price and the day it was read
  python -B -X utf8 adapters/makers.py --read     reads the prices on fal's own public pages again and keeps them in state/makers.json

The table ships in references/makers.json. A computer's own state/makers.json wins over it, row by row. Magnific's column cannot be read by a script:
the session asks Magnific's own cost question (free) and writes "credits_10s" and "read" into state/makers.json. Buys nothing, ever."""
import json, re, sys, time, urllib.request
from datetime import datetime
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
SHIPS, OWN = "references/makers.json", "state/makers.json"
FILM, AGAIN = 30, 1.25  # seconds in a film, and one second in four made a second time


def load(root=None):
    """Every row. What this computer read itself wins over what came with the skill."""
    root = Path(root or ROOT); rows = {r["id"]: r for r in json.loads((root / SHIPS).read_text(encoding="utf-8-sig"))["makers"]}
    own = root / OWN
    if own.is_file():
        for r in json.loads(own.read_text(encoding="utf-8-sig")).get("makers", []):
            rows[r["id"]] = {**rows.get(r["id"], {}), **r}
    return list(rows.values())


def find(name, rows=None):
    """A maker by its id or its name (fal's row before Magnific's). None when nobody of that name is in the table."""
    want = re.sub("[^a-z0-9.]+", " ", str(name).lower()).strip(); rows = rows or load()
    same = lambda r: want in (re.sub("[^a-z0-9.]+", " ", r["id"].lower()), r["name"].lower(), f"{r['name']} {r['place']}".lower(), f"{r['name']} on {r['place']}".lower())
    return next((r for r in rows if want and same(r)), None)


def buys(what, rows=None):
    """The maker the batch itself buys from: "cheap" or "good" for the clips, "good still" and the like for the pictures."""
    return next(r for r in (rows or load()) if r.get("batch") == what)


def dollars(row, day=None):
    """US dollars for a second, on this day: an offer that has ended no longer counts."""
    price = row.get("usd_second"); off = row.get("off") or {}
    return None if price is None else round(price * (1 - off["percent"] / 100), 4) if off and (day or time.strftime("%Y-%m-%d")) < off["until"] else price


def film_cost(row, films=1):
    """What films of half a minute cost with this maker, in its own money, one second in four made twice. In words."""
    n, how = films * FILM * AGAIN, f"{films} film{'s' * (films != 1)}"
    if row.get("credits_10s"): return f"about {round(row['credits_10s'] / 10 * n, -2):,.0f} Magnific credits for {how}"
    return f"about {dollars(row) * n:.0f} US dollars for {how} on {row['place']}" if dollars(row) is not None else row.get("price_words") or "price not read"


def price_on(page, row):
    """The price a page of fal shows for the size this row stands for, with its offer. None when it does not show it."""
    part = page.partition("## Pricing")[2].partition("\n## ")[0]
    got = re.search(row["price_at"], part) if row.get("price_at") and part else None
    if not got: return None
    out = dict(usd_second=round(float(got[1].rstrip(".")) / (60 if row.get("a_minute") else 1), 4), off=None)
    offer = re.search(r"(\d+)% off.{0,80}?until \*{0,2}(\w+ \d{1,2}, \d{4})", part, re.S)
    if offer: out["off"] = dict(percent=int(offer[1]), until=datetime.strptime(offer[2], "%B %d, %Y").strftime("%Y-%m-%d"))
    return out


def page_of(model):
    ask = urllib.request.Request(f"https://fal.ai/models/{model}/llms.txt", headers={"User-Agent": "price-reader"})
    with urllib.request.urlopen(ask, timeout=40) as answer:
        return answer.read().decode("utf-8", "replace")


def read(root=None, fetch=page_of):
    """Every fal row whose page shows a price. A page that cannot be read leaves its row with the old price and the old day."""
    root = Path(root or ROOT); own = root / OWN
    kept = {r["id"]: r for r in json.loads(own.read_text(encoding="utf-8-sig")).get("makers", [])} if own.is_file() else {}
    done, left = {}, {}
    for row in load(root):
        if row["place"] != "fal" or not row.get("price_at"): continue
        try: got = price_on(fetch(row["model"]), row)
        except Exception as why: left[row["id"]] = f"{type(why).__name__}: {str(why)[:80]}"; continue
        if not got: left[row["id"]] = "the page shows no price where it stood"; continue
        kept[row["id"]] = {**kept.get(row["id"], {}), "id": row["id"], **got, "read": time.strftime("%Y-%m-%d")}
        done[row["id"]] = got["usd_second"] if got["usd_second"] == row["usd_second"] else f"{row['usd_second']} before, now {got['usd_second']}"
    own.parent.mkdir(parents=True, exist_ok=True)
    own.write_text(json.dumps(dict(makers=list(kept.values())), ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return dict(read=done, **({"left_as_they_were": left} if left else {}))


def line(row):
    money = f"{row['credits_10s']:,} credits for 10 s" if row.get("credits_10s") else f"{dollars(row)} US dollars a second" if dollars(row) is not None else f"{row['usd_picture']} US dollars a picture" if row.get("usd_picture") else row.get("price_words") or "price not read"
    return f"{row['name']} on {row['place']} ({row['kind']}): {money}, read {row['read']}" + (f", {row['size']}" if row.get("size") else "") + (", the batch buys it" if row.get("batch") else "") + ("" if row.get("tried", "no") == "no" else f", tried {row['tried']}")


if __name__ == "__main__":
    print(json.dumps(read(), ensure_ascii=False, indent=1) if "--read" in sys.argv[1:] else "\n".join(map(line, load())))
