"""Moving clips bought on fal.ai, for films in a look this skill does not draw itself (anime, real footage, painted and the like).

  python -B -X utf8 adapters/fal_media.py RUN     what this run's films would cost in such a look. Buys nothing. --fine: with the better clip maker.

Every film moves, in every look: that is the owner's rule, and a slideshow of still pictures is never made or offered. A film in a bought look is
one short moving clip for every beat of its script. Each clip starts from a picture made first, with the same people and the same place in every
one (from two reference sheets made once for the format), because a picture is cheap to check and to make again and a clip is not.

The cost is always told before anything is bought: this command prints it for the whole order, the user's own words agreeing go into batch.json
as "cost_yes", and "spend_limit_usd" there is the most the run may spend. The batch stops before it would pass that limit.

Prices are fal's own, in US dollars, read from its pages on 24 Dec 2026. Read them again before quoting an order months later.
It needs a fal.ai key: FAL_KEY in the environment, or "fal_env" in settings.json naming a file that holds FAL_KEY=...
"""
import base64, hashlib, json, math, socket, sys, time, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(1, str(ROOT / "adapters"))
import makers
_T = makers.load()
_picture = lambda what: (makers.buys(what, _T)["model"], makers.buys(what, _T)["usd_picture"])
_clip = lambda what: (makers.buys(what, _T)["model"], makers.dollars(makers.buys(what, _T)))
# Names and prices stand in references/makers.json, one table for the whole skill (adapters/makers.py reads the prices on fal's pages again)
FIRST = _picture("cheap first")              # a picture from words alone: the two reference sheets
STILL = _picture("cheap still")         # a picture from words and reference pictures, so the people and the place stay the same
CLIP = (*_clip("cheap"), 6)  # a clip from a still: dollars a second at 512P, six seconds each
FINE = (*_clip("good"), 3)  # the better maker, 1080 by 1920, paid by the second from 3 to 15: "clips": "fine" in batch.json. Half price until 14 Jan 2027
# chosen by the owner on 24 Dec 2026 for quality, from the same shot by Kling 4.5 (0.246 a second), HappyWan Prime (0.14) and HappyWan (0.10). Try again when a newer maker comes out: one shot each, seen side by side by the user
FINE_FIRST, FINE_STILL = _picture("good first"), _picture("good still")  # the pictures that go with it: the clip is never better than the picture it starts from
SHEETS, BEATS, AGAIN = 2, 11, 1.25                  # sheets a format, beats in a film of about 25 seconds, and one picture and one clip in four made a second time
NEVER = ("Every person is a grown adult of adult height, nobody under 18. Natural relaxed hands with five fingers. No text, no letters, no captions, no logos, "
         "no watermark, no brand names anywhere in the picture. Vertical picture, 9:16, filled from edge to edge with no border, band or blank strip, the main action in the middle, "
         "the top fifth calm (words are laid over it later).")


def seconds_of(maker, need):
    """How long a clip is bought for a beat of this length."""
    return max(FINE[2], min(15, math.ceil(need - .15))) if maker is FINE else maker[2]


def cost(films, formats, beats=BEATS, maker=CLIP):
    """What an order costs in a bought look, in US dollars, and how that is made up. One picture and one clip in four are counted twice, for the ones a viewer refuses."""
    sheets = formats * SHEETS * FIRST[1] * AGAIN
    a_film = beats * ((FINE_STILL if maker is FINE else STILL)[1] + maker[2] * maker[1]) * AGAIN
    total = sheets + films * a_film
    return dict(usd=round(total, 2), a_film_usd=round(a_film, 2), films=films, formats=formats,
                words=f"{films} film{'s' * (films != 1)} in a bought look: about {total:.2f} US dollars on fal.ai ({a_film:.2f} a film: about {beats} moving clips of {maker[2]} seconds at {maker[1] * 100:.1f} US cents a second, "
                      f"each from a picture at {(FINE_STILL if maker is FINE else STILL)[1] * 100:.1f} cents, one in four made twice; plus {SHEETS} reference sheets for each of the {formats} format{'s' * (formats != 1)}). The narrator's voice is counted separately.")


def key():
    import look_sample
    return look_sample.key()


def as_data(path):
    path = Path(path)
    kind = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{kind};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


class Refused(ValueError):
    """fal's final no to a job: asking for its answer again would not help."""


class Shut(ValueError):
    """The account or the line, never the job: no money left, a wrong key, fal not reachable. Another idea cures none of it, and a job that was taken stays ours."""


def call(model, args, secret, wait=600, ticket=None, accepted=None):
    """One job on fal's queue: asked, waited for, answered. From the moment fal takes the job it costs money, so that is when `accepted` is called and
    when the job's own addresses are kept in the `ticket` file. Whatever breaks after that (the line, the wait, this computer), the next try picks the same job up."""
    head = {"Authorization": "Key " + secret, "Content-Type": "application/json"}
    def send(url, body=None):
        ask = urllib.request.Request(url, data=json.dumps(body).encode("utf-8") if body is not None else None, headers=head, method="POST" if body is not None else "GET")
        try:
            with urllib.request.urlopen(ask, timeout=180) as answer:
                return json.loads(answer.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            if error.code in (401, 402, 403):
                raise Shut(f"fal.ai lets nobody in ({error.code}: no money on the account, or the key): " + error.read().decode("utf-8", "replace")[:300])
            if body is not None and accepted and error.code >= 500:
                accepted()  # it broke while it was ordering: it may have been taken, so it is counted
            final = 400 <= error.code < 500 and error.code not in (408, 425, 429)
            raise (Refused if final else ValueError)(f"fal.ai refused ({error.code}): " + error.read().decode("utf-8", "replace")[:300])
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:  # no line, no answer, an answer that is not JSON
            if body is not None and accepted and not isinstance(getattr(error, "reason", None), (ConnectionRefusedError, socket.gaierror)):
                accepted()  # it was sent and may have been taken: counted, so the limit holds even if it has to be asked for again
            raise (Shut if body is not None and isinstance(getattr(error, "reason", None), (ConnectionRefusedError, socket.gaierror)) else ValueError)(f"fal.ai could not be reached: {type(error).__name__} {str(error)[:160]}")
    job = json.loads(Path(ticket).read_text(encoding="utf-8")) if ticket and Path(ticket).is_file() else None
    if not job:
        job = send("https://queue.fal.run/" + model, args)
        if accepted:
            accepted()
        if ticket:
            Path(ticket).write_text(json.dumps({k: job.get(k) for k in ("request_id", "status_url", "response_url")}), encoding="utf-8")
    end, trouble = time.time() + wait, "still in the queue"
    while time.time() < end:
        try:
            state = send(job["status_url"])
            if state.get("status") == "COMPLETED":
                return send(job["response_url"])
            if state.get("status") not in ("IN_QUEUE", "IN_PROGRESS"):
                raise Refused("fal.ai could not make it: " + json.dumps(state)[:300])
        except (Refused, Shut):
            raise
        except ValueError as error:  # one lost question is not a lost job
            trouble = str(error)
        time.sleep(2)
    raise ValueError(f"fal.ai did not answer within {wait} seconds ({trouble}). The job is kept and asked for again, not bought again")


def fetch(url, out):
    for last in (False, False, True):  # it is bought now: a download that fails is tried again, never the purchase
        try:
            with urllib.request.urlopen(url, timeout=180) as data:
                Path(out).write_bytes(data.read())
            return Path(out)
        except Exception as error:
            if last:
                raise ValueError(f"It was made but could not be fetched: {type(error).__name__} {str(error)[:120]}")
            time.sleep(3)


def still(prompt, refs, out, ticket=None, accepted=None, model=None):
    """One picture. With reference pictures the people and the place are taken from them."""
    args = dict(prompt=prompt, num_images=1, output_format="jpeg", aspect_ratio="9:16", **({"image_urls": [as_data(r) for r in refs]} if refs else {}))
    got = call(model or (STILL if refs else FIRST)[0], args, key(), ticket=ticket, accepted=accepted)
    if any(got.get("has_nsfw_concepts") or []):
        raise Refused("the maker's own safety check refused this picture")
    return fetch(got["images"][0]["url"], out)


def clip(image, prompt, out, ticket=None, accepted=None, maker=CLIP, seconds=None):
    """One short moving clip that starts from a picture."""
    if maker is FINE:
        args = dict(prompt=prompt[:2400], start_image_url=as_data(image), duration=int(seconds or FINE[2]), resolution="1080p", audio=False)
    else:
        args = dict(prompt=prompt, image_url=as_data(image), duration=str(maker[2]), resolution="512P")
    got = call(maker[0], args, key(), wait=900, ticket=ticket, accepted=accepted)
    return fetch(got["video"]["url"], out)


def shape(video):
    """Width, height and seconds of a clip that was bought."""
    import subprocess
    got = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration", "-of", "json", str(video)],
                                    capture_output=True, text=True, check=True).stdout)
    return got["streams"][0]["width"], got["streams"][0]["height"], float(got["format"]["duration"])


def name_of(prompt, refs, model):
    """A picture or clip is known by what was asked, from which pictures and of which maker, so the same one is never bought twice and another maker is really asked."""
    mark = hashlib.sha256(model.encode("utf-8"))
    mark.update(prompt.encode("utf-8"))
    for r in refs:
        mark.update(hashlib.sha256(Path(r).read_bytes()).digest())
    return mark.hexdigest()[:24]


def main(args):
    names = [a for a in args if not a.startswith("--")]
    if len(names) != 1:
        print(__doc__)
        return 2
    sys.path.insert(0, str(ROOT / "scripts"))
    folder = ROOT / "runs" / names[0]
    request = json.loads((folder / "request.json").read_text(encoding="utf-8")) if (folder / "request.json").is_file() else {}
    films = sum(len(rows) for rows in request.get("platforms", {}).values())
    choices = json.loads((folder / "choices.json").read_text(encoding="utf-8")) if (folder / "choices.json").is_file() else {}
    formats = len({next((str(v[s]) for s in ("fresh", "saved", "reference", "campaign") if v.get(s)), k) for k, v in choices.get("slots", {}).items()}) or max(1, min(films, 3))
    if not films:
        print(json.dumps(dict(status="HOLD", reason=f"runs/{names[0]} has no order yet: the cost depends on how many films it asks for"), ensure_ascii=False))
        return 1
    fine = json.loads((folder / "batch.json").read_text(encoding="utf-8")).get("clips") == "fine" if (folder / "batch.json").is_file() else False
    print(json.dumps(dict(status="PRICE", **cost(films, formats, maker=FINE if fine or "--fine" in args else CLIP),
                          next='Tell the user this cost before anything is bought. On their yes: their words into batch.json as "cost_yes", this amount as "spend_limit_usd", '
                               'and "way": "clips", "look": "the look" (references/bought-looks.md). Say both prices, with --fine and without. '
                               'For the good maker also write "clips": "fine": without it the cheap one is bought, whatever they agreed to. No film in a bought look has left a batch yet: say that too'), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
