"""Read only past text records. No provider, external process, UI or media access."""
import sys,json,re
from pathlib import Path
from collections import Counter
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import core,concerns


def replay(path):
    counts=Counter()
    costs=Counter()
    def read(p):
        return p.read_text(encoding="utf-8-sig")
    for line in read(path/"ask-log.jsonl").splitlines():
        if not line.strip():
            continue
        entry=json.loads(line)
        n=entry["name"]
        role="ballot" if re.search(r"-[BC]-",n) else next(
            (k for k in ("jury","repeat","open","script","rough","viewer","marketing") if k in n),"other")
        counts[role]+=1
        costs[role]+=entry["fresh_tokens"]
    rounds=[]
    for file in sorted(path.rglob("rounds.json")):
        for row in json.loads(read(file)):
            a,b=row["champion"],row["challenger"]
            judges=row["judges"]
            votes=sorted(file.parent.glob("*-"+b+"-*-vote.md"))
            if len(votes)!=3 or len(judges)!=3:
                continue
            tags=[]
            order=[]
            picks=[]
            for f,j in zip(votes,judges):
                reason=read(f)
                first=j["read_first"]
                pair=[first,b if a==first else a]
                match=re.match(r"\s*PICK\s+([12])\b",reason,re.I)
                if not match or pair[int(match[1])-1]!=j["pick"]:
                    raise ValueError(f"Cannot reconcile {f}")
                tags.append(concerns.signals(reason))
                order.append(first)
                picks.append(j["pick"])
            reverse=next(i for i in (1,2) if order[i]!=order[0])
            third=3-reverse
            agreement=picks[0]==picks[reverse]
            margin=[bool(re.search(r"\b(?:narrow|whisker|hair|nose|close call)\b",read(votes[i]),re.I)) for i in (0,reverse)]
            rounds.append(dict(source=file.parent.relative_to(path).as_posix(),challenger=b,
                 same=agreement,unanimous=len(set(picks))==1,
                 third_only=sorted(tags[third]-tags[0]-tags[reverse]),
                 specificity=sum("specificity" in t for t in tags),close=any(margin),
                 could_skip=agreement and not any(margin) and not tags[0] and not tags[reverse]
                        and all(bool(re.search(r"\bclear margin\b",read(votes[i]),re.I)) for i in (0,reverse))))
    return dict(entries=dict(counts),fresh_tokens=dict(costs),rounds=rounds,
                unanimous=sum(r["unanimous"] for r in rounds),
                split=sum(not r["same"] for r in rounds),
                would_skip=sum(bool(r["could_skip"]) for r in rounds),
                final_specificity=sum(r["specificity"] for r in rounds if r["source"] in ("yt-01","ig-01")))


if __name__=="__main__":
    print(json.dumps(replay(core.HOME/"work/fixtures/neu-01-split-1220"),indent=2))
