"""The posting text of the finished films: written for all of them at once, read by one blind reader, mended once.

The reader sees the titles and captions the way a stranger scrolling past would, with what really happens in each film and the true things about
the brand beside them. Only what would mislead, confuse or read like an ad counts as a problem. One mending round, then the text stands and the
report says what was found: a title never holds a film back."""
import re
import batch_jobs as J, batch_past

GROUP = 20


def clean(t):
    return re.sub(r"\s+", " ", re.sub(r"https?://\S+|www\.\S+", "", re.sub(r"\s*[\u2013\u2014]\s*", ", ", str(t)))).strip()


def tidy(row, film):
    return dict(title=clean(row.get("title") or film["title"])[:95], description=clean(row.get("description", "")),
                hashtags=[h for h in dict.fromkeys(clean(x).lower() for x in row.get("hashtags") or []) if re.fullmatch(r"#[a-z0-9_]+", h)][:3])


def titles(self):
    done = [f for f in self.mine if f["state"] == "done" and not f.get("post")]
    for i in range(0, len(done), GROUP):
        part = done[i:i + GROUP]
        rows = [dict(id=f["slot"], platform=f["platform"], working_title=f["title"], happens=f.get("retell") or f["idea"]["ending"], lines=[b["say"] for b in f["beats"] if b["say"]]) for f in part]
        taken = [f["post"]["title"] for f in self.mine if (f.get("post") or {}).get("title")] + batch_past.titles(self.root)  # this run's earlier films and the order's other parts
        got = self.jobs.ask("titles", "all", J.titles(rows, self.brief, taken), ["films"], kind="reader")["films"]
        got = got if isinstance(got, dict) else {}
        posts = {f["slot"]: tidy(got.get(f["slot"]) if isinstance(got.get(f["slot"]), dict) else {}, f) for f in part}
        for f in part:
            f["post"] = posts[f["slot"]]
        self.save()  # written and kept: whatever the reader or the mending does, no film loses its posting text
        try:
            read = self.jobs.ask("titles reader", "all", J.posts([dict(id=r["id"], platform=r["platform"], happens=r["happens"], **posts[r["id"]]) for r in rows], self.brief, taken), ["films"], kind="reader", blind=True)["films"]
            read = read if isinstance(read, dict) else {}
            bad = {k: str(v.get("problem") or "")[:300] for k, v in read.items() if k in posts and isinstance(v, dict) and J.yes(v.get("problem_found"))}
            again = self.jobs.ask("titles again", "all", J.titles([dict(r, written=posts[r["id"]], reader_says=bad[r["id"]]) for r in rows if r["id"] in bad], self.brief, taken + [p["title"] for k, p in posts.items() if k not in bad]), ["films"], kind="reader")["films"] if bad else {}
            again = again if isinstance(again, dict) else {}
        except J.Fault as error:  # a title never holds a film back
            self.note("decisions.jsonl", film="all", title="", about="titles and captions", found=[str(error)[:200]], decision="ship", reason="The blind reader of the posting text could not finish, so these stand as written and unread")
            continue
        for f in part:
            if f["slot"] in bad:
                new = again.get(f["slot"]) if isinstance(again.get(f["slot"]), dict) else {}
                mended = bool(str(new.get("title") or "").strip())
                if mended:  # what the mending leaves out stays as it was
                    old = posts[f["slot"]]
                    f["post"] = tidy(dict(title=new["title"], description=new.get("description") or old["description"], hashtags=new.get("hashtags") or old["hashtags"]), f)
                self.note("decisions.jsonl", film=f["slot"], title=f["title"], about="title and caption", found=[bad[f["slot"]]], decision="fix" if mended else "ship",
                          reason="A blind reader of the posting text stopped at it, so it was written again once" if mended else "A blind reader stopped at it and the mending gave nothing, so it stands as written: read it before posting")
    self.save()
