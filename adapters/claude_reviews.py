"""Run every ready independent review of a run with clean Claude Code readers, then advance. No creative work, no media.

  python -B -X utf8 adapters/claude_reviews.py RUN [--once] [--at-most 6]

Each review is its own `claude -p` in safe mode: no CLAUDE.md, memory, connectors or project files, in a temp folder that holds
only that ticket's material. The original reply is filed word for word, a negative one too. A reader that never answered is
settled as not started. Needs limits.json with host_reviews: provider "claude-code", the reader's model and the user's approval.
Tokens, seconds and the CLI's own cost estimate go to RUN/reader-log.jsonl."""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
CLAUDE = shutil.which("claude") or "claude"
SYSTEM = ("You are a reader brought in for one job. Everything you need is in this message and in any files it names in the "
          "current folder. Ignore anything you were told about the user, their account, email or company. Use Read only on files "
          "in the current folder. Judge honestly: nobody told you what answer is wanted. No em dashes.")
ITEM = '{"verdict":"PASS or HOLD","reason":"..."}'
LENS = '{"verdict":"PASS or HOLD","reason":"...","scope":"items or shared","items":[%s,%s,%s]}' % (ITEM, ITEM, ITEM)
RANK = ('{"ranking":[3 positions, best first],"margin":"clear or close","objection":false,"reasons":{"1":"","2":"","3":""},'
        '"risks":{"1":[],"2":[],"3":[]},"curiosity":{"1":"PASS or HOLD","2":"","3":""}} and, only when objection is true, '
        '"blocker":{"scope":"script, premise or shared","code":"claim, clarity, safety or meaning","script":position,"evidence":""}')
VOTE = ('{"pick":1,"reason":"","objection":false,"margin":"clear or close","risks":{"1":[],"2":[]},'
        '"curiosity":{"1":"PASS or HOLD","2":"PASS or HOLD"}}')
CHECKS = "action consequence contacts safe_area identity truth copy timing sound".split()
SHAPES = {
    "concepts": '{"smart":%s,"clever":%s,"crazy":%s}' % (LENS, LENS, LENS),
    "jury": '{"ranking":["letters, best first, every pitch"],"last_tied":false,"eligible":["letters worth making"],"reasons":{"every letter":"..."}}',
    "repeat": '{"diversity_reason":"...","results":{"slot":{"verdict":"NEW, CLOSE or REPEAT","reason":"...","ambiguous":false,"expanded":true}},'
              '"alternatives":{"backup ID, only if given":{"slot":{"verdict":"","reason":"","ambiguous":false,"expanded":true}}}}',
    "opening": '{"score":1-10,"strong_claim_or_question":true,"swipe_points":["short quote with its second and why"]}',
    "opening-text": '{"scores":[one per option, in order],"swipe_points":["short plain quote with its second"]}',
    "opening-memory": '{"pick":1,"reason":"..."} (pick may be "TIE")',
    "opening-stills-1": '{"scores":[2 numbers],"swipe_points":["short plain quote with its second"]}', "opening-stills-2": '{"scores":[2 numbers],"swipe_points":["short plain quote with its second"]}',
    "script": '{"hook":"PASS or HOLD","progression":"","retell":"","curiosity":"","child":"","like":"","child_retell":"...","perceived_promise":"...","interest_reason":"..."}',
    "rough": "{" + ",".join(f'"{k}":"PASS or HOLD"' for k in CHECKS) + ',"pronunciation":"PASS or HOLD, only if there is a voice","evidence":"what you saw, with frame numbers"}',
    "marketing": '{"answers":{"76":"...","every number to 100":"..."},"interest_reason":"...","category":"PASS, UNCERTAIN or HOLD","conflicts":[],'
                 '"findings":{"recall":{"verdict":"PASS or HOLD","evidence":""},"natural":{},"interpretation":{},"payoff":{},"claims":{},"repost":{},"ui":{},"identity":{},"rights":{},"disclosure":{}}}'}
for role in ("rank1", "rank2", "rank3"): SHAPES[role] = RANK
for role in ("B1", "B2", "B3", "C1", "C2", "C3"): SHAPES[role] = VOTE
for lens in ("smart", "clever", "crazy"):
    SHAPES[lens + "-critique"] = SHAPES[lens + "-recheck"] = LENS
    SHAPES["opening-" + lens + "-critique"] = ITEM
VISUAL = {"rough", "viewer", "marketing", "opening-stills-1", "opening-stills-2"}


def step(run, action, *more):
    got = subprocess.run([sys.executable, "-B", "-X", "utf8", "scripts/shorts.py", action, run, *more], cwd=HOME,
                         capture_output=True, text=True, encoding="utf-8")
    try:
        data = json.loads(got.stdout)
    except json.JSONDecodeError:
        sys.exit(f"{action}: {(got.stdout + got.stderr)[-900:]}")
    if data.__class__ is dict and data.get("status") == "HOLD":
        sys.exit(f"{action}: {data.get('reason')}")
    return data


def ask(folder, model, prompt, resume=None, look=False):
    cmd = [CLAUDE, "-p", "--safe-mode", "--strict-mcp-config", "--disable-slash-commands", "--model", model,
           "--tools", "Read" if look else "", "--system-prompt", SYSTEM, "--output-format", "json"]
    if look: cmd += ["--allowedTools", "Read"]
    if resume: cmd += ["--resume", resume]
    got = subprocess.run(cmd, input=prompt, cwd=folder, capture_output=True, text=True, encoding="utf-8", timeout=1200)
    data = json.loads(got.stdout)
    if data.get("is_error"): raise RuntimeError(str(data.get("result"))[:300])
    return data


def parse(reply):
    found = re.search(r"\{.*\}", reply, re.S)
    data = json.loads(found.group(0)) if found else None
    if not isinstance(data, dict): raise ValueError("no JSON object")
    return data


def structured(folder, model, turns, look):
    """A malformed reply is reformatted in the same session. The judgment itself is never asked again."""
    for _ in range(2):
        try:
            return parse(turns[-1]["result"])
        except ValueError as error:
            turns.append(ask(folder, model, f"Your answer was not valid JSON ({error}). Send the same answer again, unchanged in "
                             "meaning, as one valid JSON object and nothing else.", turns[-1]["session_id"], look))
    return parse(turns[-1]["result"])


def pictures(run_dir, slot, role, folder, material):
    """Neutral names only. Sheets and strips are prepared by media_sheets.py beside the slot's media."""
    if role.startswith("opening-stills"):
        out = []
        for i, option in enumerate(material["options"], 1):
            source = run_dir / slot / option["image"]
            shutil.copy(source, folder / f"opening{i}{source.suffix}"); out.append(f"opening{i}{source.suffix}")
            option.pop("image"); option.pop("sha256", None)
        return out
    kind = "rough" if role == "rough" else "final"
    source = run_dir / slot / ".sheets" / kind
    wanted = sorted(p for p in source.glob("*") if role != "viewer" or p.name.startswith(("clip", "words")))
    if not wanted: raise FileNotFoundError(f"No sheets in {source}. Run adapters/media_sheets.py")
    for p in wanted: shutil.copy(p, folder / p.name)
    return [p.name for p in wanted]


def alive(pid):
    got = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"] if sys.platform == "win32" else ["ps", "-p", str(pid)], capture_output=True, text=True)
    return "python" in got.stdout.lower()


def said(folder):
    """Every word a reader wrote before it was cut off, from its own transcript."""
    words = []
    for log in (Path.home() / ".claude/projects").glob("*" + re.sub(r"[^A-Za-z0-9]", "-", folder) + "/*.jsonl"):
        for line in log.read_text(encoding="utf-8").splitlines():
            try: row = json.loads(line)
            except json.JSONDecodeError: continue
            parts = row.get("message", {}).get("content") if row.get("type") == "assistant" else None
            words += [x["text"] for x in parts if x.get("type") == "text"] if isinstance(parts, list) else [parts] if parts else []
    return "\n".join(words).strip()


def release(run_dir, pending):
    """After a crash: free a ticket only when its driver is dead and its reader never wrote a word."""
    stuck = []
    for token in pending:
        note, reply = run_dir / ".work/readers" / (token + ".json"), run_dir / ".work/inbox" / (token + ".json")
        if reply.exists() or not note.exists(): continue
        row = json.loads(note.read_text(encoding="utf-8"))
        if alive(row["pid"]): continue
        if said(row["folder"]): stuck.append(token); continue
        reply.write_text(json.dumps(dict(id=token, session="not started " + token[:12], provider="claude-code", model=row["model"], state="not_started",
                         evidence="The computer or the driver stopped. The reader's transcript holds no answer", finished=datetime.now(timezone.utc).isoformat())), encoding="utf-8")
    return stuck


def review(run, run_dir, ticket, model):
    role, token, slot = ticket["role"], ticket["id"], ticket["slot"]
    folder, t0, turns = Path(tempfile.mkdtemp(prefix="reader-")), time.time(), []
    note = run_dir / ".work/readers" / (token + ".json"); note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text(json.dumps(dict(pid=os.getpid(), folder=folder.name, model=model)), encoding="utf-8")
    material, look, names = json.loads(json.dumps(ticket["material"])), role in VISUAL, []
    try:
        if look: names = pictures(run_dir, slot, role, folder, material)
        files = f"Files in this folder, read them all: {', '.join(names)}.\n\n" if names else ""
        if role == "viewer":
            turns.append(ask(folder, model, files + "These are frames of one short vertical video in order, with the second on each frame, "
                             "and the words that are heard or shown. Watch it as if it came up in your feed. Then tell me in your own "
                             "words what happened, what stayed with you and what it was, if you can tell. Do not guess at what I want.", look=True))
            recap = turns[0]["result"].strip()
            note = run_dir / ".work/inbox" / (token + ".recap.json")
            note.write_text(json.dumps(dict(session=turns[0]["session_id"], recap=recap), ensure_ascii=False), encoding="utf-8")
            questions = step(run, "recap", "--ticket", token)
            turns.append(ask(folder, model, "Answer every question about the video you just saw. Start 54, 60 and 68 with a direct Yes or No, then "
                             "explain. Return one JSON object {\"answers\":{\"51\":\"...\", ...}} with every number as a key.\n\n" +
                             json.dumps(questions, ensure_ascii=False, indent=0), turns[0]["session_id"], True))
            output = structured(folder, model, turns, True)
            output = dict(recap=recap, answers=output.get("answers", output))
        else:
            turns.append(ask(folder, model, files + json.dumps(material, ensure_ascii=False, indent=1) +
                             "\n\nReturn one JSON object and nothing else, in this shape: " + SHAPES[role], look=look))
            output = structured(folder, model, turns, look)
        use = [t.get("usage", {}) for t in turns]
        cached = sum(u.get("cache_read_input_tokens", 0) for u in use)
        fresh = sum(u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) for u in use)
        cost = round(sum(t.get("total_cost_usd") or 0 for t in turns), 4)
        reply = dict(id=token, session=turns[0]["session_id"], provider="claude-code", model=model, isolated=True, state="returned", output=output,
                     usage=dict(input=fresh + cached, cached=cached, output=sum(u.get("output_tokens", 0) for u in use), turns=len(turns), cost=cost))
        line = dict(slot=slot, role=role, seconds=round(time.time() - t0), fresh=fresh, cached=cached, cost_usd=cost, turns=len(turns))
    except Exception as error:
        if turns or isinstance(error, subprocess.TimeoutExpired):  # it did answer: keep the reservation open and the evidence on disk
            return dict(slot=slot, role=role, stuck=str(error)[:300], folder=str(folder), said=turns[-1].get("result", "")[:600] if turns else "")
        reply = dict(id=token, session="not started " + token[:12],  # the engine reads "none" as empty
                      provider="claude-code", model=model, state="not_started", evidence="The reader never answered: " + str(error)[:200])
        line = dict(slot=slot, role=role, not_started=str(error)[:200])
    reply["finished"] = datetime.now(timezone.utc).isoformat()
    (run_dir / ".work/inbox" / (token + ".json")).write_text(json.dumps(reply, ensure_ascii=False), encoding="utf-8")
    shutil.rmtree(folder, ignore_errors=True)
    return line


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("run"); p.add_argument("--once", action="store_true"); p.add_argument("--at-most", type=int, default=6)
    a = p.parse_args(); run_dir = HOME / "runs" / a.run
    while True:
        state = step(a.run, "advance")
        if state.get("pending"):
            stuck = release(run_dir, state["pending"]); state = step(a.run, "advance")
            if stuck: sys.exit("A reader was cut off after it began to answer. Its words are in its transcript, settle these by hand: " + ", ".join(stuck))
        queue = json.loads((run_dir / ".work/queue.json").read_text(encoding="utf-8"))
        ready = [t for t in queue.values() if t["provider"] == "claude-code"][:a.at_most]
        if not ready: break
        (run_dir / ".work/inbox").mkdir(exist_ok=True)
        for t in ready:  # pictures first, so a reader is never paid for to look at nothing
            if t["role"] in ("rough", "viewer", "marketing"):
                import media_sheets
                media_sheets.make(a.run, t["slot"], "rough" if t["role"] == "rough" else "final")
        taken = step(a.run, "take", "--ticket", ",".join(t["id"] for t in ready))
        taken = taken if isinstance(taken, list) else taken.get("jobs", [taken])
        jobs = [dict(t, slot=queue[t["id"]]["slot"]) for t in taken]
        with ThreadPoolExecutor(len(jobs)) as pool:
            lines = list(pool.map(lambda t: review(a.run, run_dir, t, queue[t["id"]]["model"]), jobs))
        with (run_dir / "reader-log.jsonl").open("a", encoding="utf-8") as log:
            for line in lines:
                log.write(json.dumps(dict(when=datetime.now().isoformat(timespec="seconds"), **line), ensure_ascii=False) + "\n"); print(json.dumps(line, ensure_ascii=False))
        if a.once or any("stuck" in x or "not_started" in x for x in lines):
            state = step(a.run, "advance"); break
    print(json.dumps({k: state.get(k) for k in ("state", "needs", "ready", "pending")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
