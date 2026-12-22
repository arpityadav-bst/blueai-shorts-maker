"""Raise a run's review allowance for extra required checks, on the record. Never for asking a finished question again.

  python -B -X utf8 adapters/top_up.py RUN --jobs 10 --reviews 7 --reason "which checks" --authority "whose go covers it"

The ledger still refuses any second verdict on the same material. This only adds room for work that has not been judged yet."""
import argparse, json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import core
from ledger import limits, now, profile, transaction, workspace


def top_up(name, jobs, reviews, reason, authority):
    core.check(core.text(reason) and core.text(authority), "Name the extra checks and whose go covers them")
    core.check(type(jobs) is int and type(reviews) is int and 0 <= reviews <= jobs and 0 < jobs <= 20, "Add 1 to 20 jobs, reviews among them")
    run = core.Run(name)
    workspace(run)
    path = run.root / "limits.json"
    raw, before = core.read(path), limits(run)
    with transaction() as state:
        pool = state["pools"][before["pool"]]
        core.check(pool["limits"] == profile(before), "Limits and ledger differ. Reconcile them first")
        core.check(not pool.get("overrun"), "A worker overran its bound. Reconcile that first")
        raw["jobs"] = before["jobs"] + jobs
        for key in ("host_reviews", "codex_reviews"):
            if key in raw: raw[key] = dict(raw[key], jobs=before[key]["jobs"] + reviews)
        raw.setdefault("repair_jobs", before["repair_jobs"])
        core.write_json(path, raw, replace=True)
        run.load.cache_clear()
        pool["limits"] = profile(limits(run))
        state.setdefault("budget_history", []).append(dict(uid=run.uid, pool=before["pool"], jobs=jobs, reviews=reviews, reason=reason, authority=authority, at=now()))
    return dict(jobs=raw["jobs"], added=jobs, reason=reason)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("run"); p.add_argument("--jobs", type=int, required=True); p.add_argument("--reviews", type=int, required=True)
    p.add_argument("--reason", required=True); p.add_argument("--authority", required=True)
    a = p.parse_args()
    try:
        print(json.dumps(top_up(a.run, a.jobs, a.reviews, a.reason, a.authority)))
    except (ValueError, KeyError, OSError) as error:
        sys.exit(f"HOLD {type(error).__name__} {error}")
