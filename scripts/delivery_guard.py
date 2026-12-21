"""Pure reconciliation of supplied snapshots. No client or action authorization."""
from core import check, digest, require, unique


def inspect(manifest, confirmation, destination, registry, attempts, remote):
    """A clean comparison is only a prerequisite. It must never submit or retry an upload."""
    check(manifest.get("mode")=="live", "Private attempts cannot be promoted")
    require(manifest, "campaign account owner", "Manifest")
    check(confirmation.get("fingerprint")==digest(manifest) and confirmation.get("approved") is True,
          "Missing confirmation or changed manifest")
    target=(manifest["campaign"],manifest["account"])
    check((destination.get("campaign"),destination.get("account"))==target, "Wrong account or campaign")
    items=manifest["items"]
    unique([x["claim"] for x in items],1,"Claim IDs")
    unique([x["request"] for x in items],1,"Request IDs")
    unique([x["file_hash"] for x in items],1,"File hashes")
    check(set(attempts)<=set(x["request"] for x in items),"Unmatched prior attempt")
    pending,verified,unattempted=[],{},[]
    for item in items:
        require(item,"platform premise claim request file_hash copy_hash disclosure","Delivery row")
        check(item["platform"] in ("youtube","instagram"),"Unsupported destination")
        uid=item["request"]
        claims=[x for x in registry if x["id"]==item["claim"] or
                (x["campaign"],x["platform"],x["premise"])==(target[0],item["platform"],item["premise"])]
        check(len(claims)==1,"Missing or duplicate claim")
        claim=claims[0]
        check(claim["id"]==item["claim"] and claim["owner"]==manifest["owner"] and
              claim["campaign"]==target[0] and claim["platform"]==item["platform"] and
              claim["premise"]==item["premise"] and claim["state"] in ("claimed","shared"),
              "Changed claim or wrong owner")
        matches=[x for x in remote if x["request"]==uid or x["file_hash"]==item["file_hash"]]
        check(len(matches)<=1,"Ambiguous remote result")
        if not matches:
            if uid in attempts or claim["state"]=="shared" or claim.get("asset"):
                pending.append(uid)
            else:
                unattempted.append(uid)
            continue
        hit=matches[0]
        check((hit["campaign"],hit["account"])==target and
              all(hit[k]==v for k,v in item.items()),"Remote result does not match the exact destination and content")
        require(hit,"asset","Remote readback")
        check(uid in attempts and hit["asset"] not in verified.values() and
              (not attempts[uid].get("asset") or attempts[uid]["asset"]==hit["asset"]) and
              (not claim.get("asset") or claim["asset"]==hit["asset"]),"Unmatched asset or request")
        verified[uid]=hit["asset"]
    return dict(status="HOLD" if pending else ("UNSENT" if unattempted else "VERIFIED"),
                pending=pending,verified=verified,unattempted=unattempted,retry=False,authorized=False)
