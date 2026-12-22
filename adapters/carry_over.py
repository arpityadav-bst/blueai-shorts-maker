"""Let a live run go on after the scripts changed, with its finished reviews. Makes no judgment and changes no reply.

  python -B -X utf8 adapters/carry_over.py RUN --reason "what changed in the rules"

A review is found again only if its role, material and worker are byte for byte the same. Changed material still needs its own review."""
import argparse, json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import core
from ledger import now, transaction


def carry(name, reason):
    core.check(core.text(reason), "Say what changed in the rules")
    run = core.Run(name, snapshot=True)
    work = run.root / ".work"
    uid = core.read(work / "identity.json")["id"]
    slots = [core.read(run.root / key / "slot.json") for key in run.slots]
    source = {s["policy"] for s in slots}
    core.check(len(source) == 1, "Slots were bound under different rules")
    pins = {}
    with transaction() as state:
        jobs = {k: j for k, j in state["jobs"].items() if j["uid"] == uid}
        core.check(not any(j["state"] == "pending" for j in jobs.values()), "Settle the open tickets first")
        for token, job in jobs.items():
            if job["state"] == "returned":
                core.check(core.digest(core.read(work / "receipts" / (token + ".json"))) == job["receipt"], "Original receipt changed")
                pins.setdefault(core.read(work / "packets" / (token + ".json"))["task"]["policy"], {})[token] = job["receipt"]
        if set(pins) <= {run.methods}:
            return dict(carried=0, note="Nothing to do. The rules did not change for this run")
        first, *rest = [dict(methods=m, receipts=r) for m, r in pins.items()]
        entry = dict(first, kind="review-routing", source=source.pop(), target=run.methods, continued=rest,
                     binding=core.digest(core.read(run.root / "binding.json")), reason=reason, at=now())
        old = state.setdefault("migrations", {}).get(uid)
        if old: state.setdefault("migration_history", []).append(dict(old, uid=uid))
        state["migrations"][uid] = entry
    return dict(carried=sum(map(len, pins.values())), reason=reason)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("run"); p.add_argument("--reason", required=True)
    a = p.parse_args()
    try:
        print(json.dumps(carry(a.run, a.reason)))
    except (ValueError, KeyError, OSError) as error:
        sys.exit(f"HOLD {type(error).__name__} {error}")
