"""Blue AI Shorts Maker: every command of the skill (order, scout, recommend, advance, batch and the step by step ones)."""
import sys
sys.dont_write_bytecode = True
import argparse
import subprocess
from core import *
from scout import report, recommend
from selection import bind, bound, creative, finalists, slate, selection
from production import adaptation, group, route, catalog, seed, contract_for
from studio import produce
from advance import advance
from ledger import exclusive, estimate, workspace, settle, summary, load_ledger
from work import record_repair


def receive(run,token,item):
    path=run.work/"inbox"/(token+".json")
    if (item["role"] in brand.MINDS and item["provider"]=="local"
            and run.req["method"]=="local-with-critiques" and not run.legacy):
        draft=read(path)
        if draft.get("state")=="returned":
            from creative import exercise, selected_facts
            facts=selected_facts(run.b,bound(run,item["slot"]))
            try:
                exercise(draft["output"],item["role"],facts,run.b["category"]=="game")
            except (KeyError,TypeError,ValueError) as exc:
                raise ValueError(f"Edit the pending {item['slot']} {item['role']} draft in {path.name}. {exc}") from exc
    if item["role"]=="kill" and read(path).get("state")=="returned":
        from creative import cut
        try:
            cut(read(path)["output"],creative(run,"minds",item["slot"])["excluded"])
        except (KeyError,TypeError,ValueError) as exc:
            raise ValueError(f"Edit the pending {item['slot']} kill draft in {path.name}. {exc}") from exc
    if item["role"]=="viewer" and read(path).get("state")=="returned":
        viewer=read(path)
        before=read(run.work/"recaps"/(token+".json"))
        check(viewer["session"]==before["session"] and viewer["output"]["recap"]==before["recap"],
              "Preserve the original recap from this viewer")
    settle(run,token,path)


def run_command(a,run):
    if a.action=="status":
        checkpoint=run.root/".work/checkpoint.json"
        if not checkpoint.exists():
            return dict(state="Not started")
        run.work=run.root/".work"
        run.uid=read(run.work/"identity.json")["id"]
        result=dict(read(checkpoint),snapshot=True,endpoint=run.endpoint,local_media_authorized=run.allow_media,budget=summary(run))
        if (run.root/"parts.json").exists():
            result.update(note="Only the scout of a larger order. Run order "+run.root.name+" to see its films")
        if getattr(run,"archived",False):
            result.update(archived=True,ready={},local_media_authorized=False)
        return result
    check(not getattr(run,"archived",False),"Read-only checkpoint. Reconcile policy changes before resuming.")
    if a.action=="forecast":
        return estimate(run,run.pilots)
    with exclusive(run.root/".work/run.lock"):
        workspace(run)
        if a.action=="extend":
            from ledger import extend
            return extend(run,a.to,a.words,a.allow_local_media)
        if a.action=="take":
            a.tickets=[identifier(t) for t in (a.ticket or "").split(",")]
        if a.action in ("submit","recap","followup"):
            identifier(a.ticket)
        if a.action=="repair":
            if a.kind=="mechanical" and not (run.root/"picks.json").exists():
                from work import redo_cut
                return redo_cut(run,a.slot,a.reason)
            if a.kind=="creative" and getattr(a,"lens",None):
                from work import repair_idea
                return repair_idea(run,a.slot,a.lens,a.reason)
            return record_repair(run,a.slot,a.kind,a.reason)
        if a.action=="drop":
            from work import drop
            return drop(run,a.slot,a.reason)
        if a.action=="reconcile":
            from media_flow import reconcile
            return reconcile(run,a.slot,a.operation,a.reason)
        if a.action in ("recap","followup","submit"):
            token=a.ticket
            item=load_ledger()["jobs"][token]
            check(item["uid"]==run.uid,"Wrong local execution")
            folder=run.work/"inbox"
            if item["role"]=="viewer" and a.action in ("recap","followup"):
                check(item["state"]=="pending","Viewer job is closed")
                source=read(folder/(token+".recap.json"))
                require(source,"recap session","Unprompted viewer")
                stable(run.work/"recaps"/(token+".json"),source)
                return read(run.work/"packets"/(token+".json"))["material"]["follow_up"]
            check(a.action=="submit","Only the blind viewer has a second turn")
            receive(run,token,item)
            return dict(settled=token,budget=summary(run))
        if a.action in ("advance","resume","take","accept"):
            check(not a.media or a.action in ("advance","resume"),"Media only on an explicit advance or resume")
            if a.action in ("advance","resume"):
                for token,item in load_ledger()["jobs"].items():
                    if (item["uid"]==run.uid and item["state"]=="pending" and
                        (run.work/"inbox"/(token+".json")).is_file()):
                        receive(run,token,item)
            return advance(run,a)
        return inspect_step(a,run)


def inspect_step(a,run):
    op=a.action
    key=a.slot
    if op=="scout":
        return report(run)
    if op=="recommend":
        return recommend(run)
    if op=="bind":
        return bind(run)
    if op=="catalog":
        _,parts,templates=catalog(run.b["brand"])
        return dict(pieces=parts,templates={k:v[1] for k,v in templates.items()})
    run.stage("ideas")
    if op=="finalists":
        return finalists(run)
    if op=="slate":
        return slate(run)
    if op=="selected":
        return selection(run)
    if op in ("packet","critiques","minds","kill","jury"):
        return creative(run,op,key,a.lens)
    run.stage("production")
    if op=="bundle":
        from production import bundle
        return dict(bundle(run),files=[str(run.folder(k)/"video.mp4") for k in run.pilots])
    group(run,key)
    if op=="seed":
        return seed(run,key)
    if op=="direction":
        return contract_for(bound(run,key),selection(run)[key])
    if op=="story":
        adaptation(run,key)
        return run.bi("story",key)
    if op in ("plan","script","media","viewer","marketing"):
        adaptation(run,key,True)
        if op in ("plan","script"):
            return run.bi(op,key)
        path=local(run.folder(key),"video.mp4")
        check(run.load(key+"/render.json")["media"]==file_id(path),"Wrong export")
        return run.bi(op,key,video=path)
    if op=="route":
        adaptation(run,key)
        return route(run,key)
    check(op=="preflight","Use advance for gated work")
    return produce(run,key,"preflight")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("batch order trial scout recommend bind catalog packet critiques minds kill jury finalists slate selected "
        "change swap other land again review setting looks pair sheet brand-report concept seed direction story plan script route preflight media viewer marketing bundle accept advance resume take submit recap followup forecast repair drop status reconcile extend").split())
    parser.add_argument("run")
    parser.add_argument("slot",nargs="?")
    parser.add_argument("--lens",choices=brand.MINDS)
    parser.add_argument("--bundle")
    parser.add_argument("--words",help="change: what should be different in this finished film, in the person's own words. swap: what was wrong with the story that is given up")
    parser.add_argument("--script",action="store_true",help="change: write the script of this finished film again too, the same story")
    parser.add_argument("--voice",choices=("told","few","none"),help="change: from now on a narrator tells it, a few lines are spoken, or nobody speaks (writes the script again)")
    parser.add_argument("--speed",type=float,help="change: how fast this one film is told from now on (films/report.md says how fast it is told now: a tenth less is a tenth slower; writes the script again)")
    parser.add_argument("--media",action="store_true")
    parser.add_argument("--to",choices=("ideas","production"))
    parser.add_argument("--allow-local-media",action="store_true")
    parser.add_argument("--ticket")
    parser.add_argument("--kind",choices=("mechanical","creative","staging"))
    parser.add_argument("--reason")
    parser.add_argument("--operation",choices=("sample","render"))
    parser.add_argument("--lanes",type=int,help="batch: films worked on at the same time")
    parser.add_argument("--only",help="batch: only these films, comma separated")
    parser.add_argument("--out", help="again: the file to write, as an absolute path")
    parser.add_argument("--life", type=int, help="again: how alive the player draws it (0 is as before)")
    parser.add_argument("--look3d", help="again: the look of the three.js sheet it is drawn in, by its id (sketch, noir; references/looks.md). looks: some of them, with commas")
    parser.add_argument("--light", type=int, choices=(0, 1), help="again: with (1) or without (0) shade and shine laid over the picture")
    parser.add_argument("--landing", choices=LANDINGS, default="today", help="again: how it lands on the real place or thing")
    parser.add_argument("--captions", choices=("held",), help="again: written words stay as long as they need to be read")
    parser.add_argument("--still", type=int, help="again: this beat is a still photo")
    parser.add_argument("--frames", help="again: only these frames as pictures, for example 0,120,600")
    parser.add_argument("--played", action="store_true", help="review: built again by shot list from its finished script and voice")
    parser.add_argument("--parade", action="store_true", help="setting: draw the test film of its board")
    parser.add_argument("--board", action="store_true", help="setting: make its board")
    parser.add_argument("--mend", action="store_true", help="setting: mend how its people and place are drawn, by its list of remarks")
    parser.add_argument("--look", action="store_true", help="setting: two strangers look at the test film of its board")
    parser.add_argument("--readers", type=int, default=9, help="pair: how many readers look")
    parser.add_argument("--a", help="pair: RUN/SLOT whose words and beats belong to the first file")
    parser.add_argument("--b", help="pair: the same for the second file")
    a=parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8",errors="replace")
    try:
        if a.action=="packet":
            check(a.lens,"Select one creative lens")
        if a.action=="batch":
            from batch import batch
            result=batch(a.run,a.lanes,a.only)
        elif a.action=="change":
            from batch_judge import asked_for
            with exclusive(HOME/"runs"/identifier(a.run)/"batch/batch.lock"):
                result=asked_for(a.run,a.slot,a.words,a.script,a.voice or "",a.speed)
        elif a.action=="land":
            from batch_judge import land
            with exclusive(HOME/"runs"/identifier(a.run)/"batch/batch.lock"):
                result=land(a.run,a.slot,a.words or "")
        elif a.action=="other":
            from batch_guard import take
            with exclusive(HOME/"runs"/identifier(a.run)/"batch/batch.lock"):
                result=take(a.run,a.slot)
        elif a.action=="swap":
            from batch_judge import swap
            with exclusive(HOME/"runs"/identifier(a.run)/"batch/batch.lock"):
                result=swap(a.run,a.slot,a.words or "")
        elif a.action in ("again","review","setting","looks","pair"):
            from batch_tools import TOOLS  # only for its own commands: a batch never loads it
            result=TOOLS[a.action](a)
        elif a.action=="sheet":
            from face import sheet
            result=sheet(a.run)
        elif a.action=="brand-report":  # RUN is the brand's name here
            from brand_report import write
            result=write(a.run)
        elif a.action=="trial":
            from trial import trial
            with exclusive(HOME/"runs"/identifier(a.run)/".work/run.lock"):
                result=trial(Run(a.run))
        elif a.action=="order":
            from order import order
            check((HOME/"runs"/identifier(a.run)/"order.json").is_file(),f"Write runs/{a.run}/order.json first, copy references/examples/order.json and keep only what the user said")
            with exclusive(HOME/"runs"/identifier(a.run)/".work/run.lock"):
                result=order(a.run)
        else:
            result=brand.concept(read(Path(a.run))) if a.action=="concept" else run_command(a,Run(a.run,snapshot=a.action=="status"))
        print(json.dumps(result,ensure_ascii=False,allow_nan=False))
    except Exception as e:
        if type(e).__module__!="batch_jobs" and not isinstance(e,(ValueError,KeyError,IndexError,TypeError,AttributeError,ArithmeticError,OSError,ImportError,subprocess.SubprocessError)):
            raise
        print(json.dumps(dict(status="HOLD",action=a.action,slot=a.slot,reason=f"{type(e).__name__} {e}")))
        return 1
    return 0


if __name__=="__main__":
    sys.exit(main())
