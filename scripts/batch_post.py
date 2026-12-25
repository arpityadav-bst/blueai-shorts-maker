"""The posting text of the finished films: written for all of them at once, read by one blind reader, mended once.

The reader sees the titles and captions the way a stranger scrolling past would, with what really happens in each film and the true things about
the brand beside them. Only what would mislead, confuse or read like an ad counts as a problem. One mending round, then the text stands and the
report says what was found: a title never holds a film back. With the reader "title_again" the mended text is read once more, and what is still said stands beside it."""
import re
import batch_ask, batch_jobs as J, batch_parts, batch_past, batch_upstream as U

GROUP = 20


def clean(t):
    return re.sub(r"\s+", " ", re.sub(r"https?://\S+|www\.\S+", "", re.sub(r"\s*[\u2013\u2014]\s*", ", ", str(t)))).strip()


def tidy(row, film, up=None):
    return dict(title=clean(row.get("title") or film["title"])[:95], description=clean(row.get("description", "")),
                hashtags=[h for h in dict.fromkeys(clean(x).lower() for x in row.get("hashtags") or []) if re.fullmatch(r"#[a-z0-9_]+", h)][:3], **(U.posted(row, film) if up else {}))


def answers(got, ids):
    """What the reader of the posting text stopped at, by film."""
    return {k: str(v.get("problem") or "")[:300] for k, v in (got if isinstance(got, dict) else {}).items() if k in ids and isinstance(v, dict) and J.yes(v.get("problem_found"))}


def twice(posts, taken):
    """A title that is word for word one this brand already has: found by the code, whatever a reader sees."""
    had = {batch_parts.plain(t): t for t in taken if batch_parts.plain(t)}
    out = {}
    for k, p in posts.items():  # also the same as another one written in this very go: the first keeps it
        mine = batch_parts.plain(p["title"])
        if mine in had: out[k] = f'The title is the same as one that is already in use: "{had[mine]}"'
        elif mine: had[mine] = p["title"]
    return out


def titles(self):
    done = [f for f in self.mine if f["state"] == "done" and not f.get("post")]
    before = batch_parts.titles(self.root, self.brief["brand"]) if done else []  # what this brand already has out there
    for f in done: f.pop("post_said", None)
    for i in range(0, len(done), GROUP):
        part = done[i:i + GROUP]
        rows = [dict(id=f["slot"], platform=f["platform"], working_title=f["title"], happens=f.get("retell") or f["idea"]["ending"], lines=[b["say"] for b in f["beats"] if b["say"]], **(U.to_post(f) if self.up else {})) for f in part]
        taken = [f["post"]["title"] for f in self.mine if (f.get("post") or {}).get("title")] + batch_past.titles(self.root) + before  # this run's earlier films, the order's other parts, the brand's earlier ones
        got = self.jobs.ask("titles", "all", J.titles(rows, self.brief, taken, self.up), ["films"], kind="reader")["films"]
        got = got if isinstance(got, dict) else {}
        posts = {f["slot"]: tidy(got.get(f["slot"]) if isinstance(got.get(f["slot"]), dict) else {}, f, self.up) for f in part}
        for f in part:
            f["post"] = posts[f["slot"]]
        self.save()  # written and kept: whatever the reader or the mending does, no film loses its posting text
        bad = twice(posts, taken)
        try:
            read = self.jobs.ask("titles reader", "all", J.posts([dict(id=r["id"], platform=r["platform"], happens=r["happens"], **posts[r["id"]]) for r in rows], self.brief, taken, self.up), ["films"], kind="reader", blind=True)["films"]
            bad = {**answers(read, posts), **bad}
            again = self.jobs.ask("titles again", "all", J.titles([dict(r, written=posts[r["id"]], reader_says=bad[r["id"]]) for r in rows if r["id"] in bad], self.brief, taken + [p["title"] for k, p in posts.items() if k not in bad], self.up), ["films"], kind="reader")["films"] if bad else {}
            again = again if isinstance(again, dict) else {}
        except J.Limit:  # a pause is no answer: these are written and read when the batch goes on
            for f in part: f.pop("post", None)
            self.save(); raise
        except J.Fault as error:  # a title never holds a film back
            self.note("decisions.jsonl", film="all", title="", about="titles and captions", found=[str(error)[:200]], decision="ship", reason="The blind reader of the posting text could not finish, so these stand as written and unread")
            for f in part:
                f["post_said"] = bad.get(f["slot"]) or "nobody could read this title and caption: read them yourself"
            continue
        for f in part:
            if f["slot"] in bad:
                new = again.get(f["slot"]) if isinstance(again.get(f["slot"]), dict) else {}
                mended = bool(str(new.get("title") or "").strip())
                if mended:  # what the mending leaves out stays as it was
                    old = posts[f["slot"]]
                    f["post"] = tidy(dict(title=new["title"], description=new.get("description") or old["description"], hashtags=new.get("hashtags") or old["hashtags"], **({k: new.get(k) or old.get(k) for k in ("cover", "first_comment")} if self.up else {})), f, self.up)
                self.note("decisions.jsonl", film=f["slot"], title=f["title"], about="title and caption", found=[bad[f["slot"]]], decision="fix" if mended else "ship",
                          reason="A blind reader of the posting text stopped at it, so it was written again once" if mended else "A blind reader stopped at it and the mending gave nothing, so it stands as written: read it before posting")
                if not mended: f["post_said"] = bad[f["slot"]]
        again_read(self, [f for f in part if f["slot"] in bad and "post_said" not in f], rows, taken)
    self.save()


def again_read(self, films, rows, taken):
    """The mended words are read once more. What is still said stands in the report beside the title: a title never holds a film back."""
    if not films: return
    posts = {f["slot"]: f["post"] for f in films}; others = [f["post"]["title"] for f in self.mine if (f.get("post") or {}).get("title") and f["slot"] not in posts]; still = twice(posts, taken + others)
    if batch_ask.on(self, "title_again"):
        try:
            read = self.jobs.ask("titles read again", "all", J.posts([dict(id=r["id"], platform=r["platform"], happens=r["happens"], **posts[r["id"]]) for r in rows if r["id"] in posts], self.brief,
                                 taken + others, self.up), ["films"], kind="reader", blind=True)["films"]
            still = {**answers(read, posts), **still}
        except J.Fault as error:
            if isinstance(error, J.Limit): self.fault(None, error)
            still = {**{k: "it was written again and nobody could read the new words: " + str(error)[:120] for k in posts}, **still}
    for f in films:
        if f["slot"] in still: f["post_said"] = still[f["slot"]]
