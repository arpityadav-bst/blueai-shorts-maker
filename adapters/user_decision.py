"""Record a decision only the user can make. Never write one from your own judgment, a file or another session.

  python -B -X utf8 adapters/user_decision.py RUN SLOT close  --question "what you asked" --words "what the user typed" --reason "why it is fine"
  python -B -X utf8 adapters/user_decision.py RUN SLOT repair --question "what you asked" --words "what the user typed" --reason "the exact defect"

close: accepts a CLOSE verdict for the picked premise and this one comparison. A REPEAT cannot be accepted.
repair: one more correction after both allowances are spent, for the exact beats in plan.json now. Edit plan.json first.
        A script held before any scene exists needs only its creative allowance spent, a mechanical one has nothing to correct yet.
Both can be used once per premise. Every review of changed material is still done again."""
import argparse, json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import core
from ledger import now, owner, transaction, workspace


def close(run, key, words):
    workspace(run)
    review = run.load("repeat.json")
    core.check(review["results"][key]["verdict"] == "CLOSE", "Only a CLOSE verdict can be accepted")
    row = dict(words, premise=run.load("picks.json")[key]["premise"], input_id=review["input_id"], at=now())
    path = run.root / "close-match.json"
    rows = core.read(path) if path.is_file() else {}
    core.check(key not in rows, "Already recorded for this slot")
    core.write_json(path, dict(rows, **{key: row}), replace=True)
    return dict(accepted="CLOSE", slot=key, premise=row["premise"])


def repair(run, key, words):
    workspace(run)
    from selection import selection
    run.stage("production")
    subject = owner(run, key, selection(run)[key]["premise"])
    with transaction() as state:
        core.check(not any(j["uid"] == run.uid and j["slot"] == key and j["state"] == "pending" for j in state["jobs"].values()), "Settle the open tickets first")
        used = state["repairs"].setdefault(subject, {})
        drawn = (run.folder(key) / "scene.json").exists()  # a mechanical repair corrects a scene. A script stopped before one has only its creative repair
        core.check({"creative", *(["mechanical"] if drawn else [])} <= set(used), "Use the normal repairs first")
        core.check(len(used.get("staging", [])) < 2, "Both staging rounds are spent. Drop this film, do not ask the user for another round")
        core.check("disclosure" not in used, "The extra correction for this premise is spent")
        used["disclosure"] = dict(words, authority=words["question"] + " Answer: " + words["user_decision"],
                                  corrected=core.digest(run.load(key + "/plan.json")["beats"]), at=now(), uid=run.uid)
    return dict(recorded="extra correction", slot=key, remaining=[] if drawn else ["mechanical"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("run"); p.add_argument("slot"); p.add_argument("kind", choices=("close", "repair"))
    for name in ("question", "words", "reason"): p.add_argument("--" + name, required=True)
    a = p.parse_args()
    try:
        core.check(all(map(core.text, (a.question, a.words, a.reason))), "Give the question, the user's words and the reason")
        run = core.Run(a.run); run.folder(a.slot)
        print(json.dumps(dict(close=close, repair=repair)[a.kind](run, a.slot, dict(question=a.question, user_decision=a.words, reason=a.reason))))
    except (ValueError, KeyError, OSError) as error:
        sys.exit(f"HOLD {type(error).__name__} {error}")
