"""What code joins on after a film's last drawn picture: the real clip it lands on (`land`, and `shot`, which keeps it to one shot), or an end card.

An end card, only when the order asks for one: two seconds after the story, made by code and never by a writer.

The card is the film's own last picture, blurred and darkened, with the brand's name and what it is (both from the brief, so both are true).
When the brief holds a real picture of the brand (saved by adapters/brand_photos.py and cleared there), the card shows it like a postcard: a
white border, a slight tilt, a soft shadow. For a place that is the place itself, for any other brand its product. Without such a picture the card is
the name alone. No web address, no sales line. The story is not touched: the card is joined on after the last frame.

  python -B -X utf8 scripts/endcard.py FILM.mp4 "Brand name" ["what it is"] [PHOTO]      tries it on one film, writes FILM.card.mp4 beside it"""
import json, re, subprocess, sys, tempfile
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
FONT = HOME / "studio-kit/public/baloo-latin-800.woff2"
SECONDS, BLEND = 2.0, 0.35
LEAD = .8  # with the join "lead" the clip's chord and air begin this long before its picture


def facts(video):
    got = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate:format=duration", "-of", "json", str(video)],
                                    capture_output=True, text=True, check=True).stdout)
    a, b = got["streams"][0]["r_frame_rate"].split("/")
    return got["streams"][0]["width"], got["streams"][0]["height"], round(int(a) / int(b)), float(got["format"]["duration"])


def photo_of(root, brief):
    """The brand's own picture for the card: the first real photo in the brief that is cleared and still on disk, or nothing."""
    for row in (brief.get("assets") or {}).values():
        file = Path(root) / str(row.get("file") or "")
        if row.get("type") == "photo" and row.get("cleared") and file.is_file():
            return file
    return None


def picture(last, out, brand, kind="", photo=None, wide=.84):
    """The card as one picture: the last frame behind, a postcard of the brand's own photo when there is one, the name in the caption font, the kind under it."""
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
    back = Image.open(last).convert("RGB")
    w, h = back.size
    back = ImageEnhance.Brightness(back.filter(ImageFilter.GaussianBlur(w // 36))).enhance(.42)
    middle = h * .47
    if photo:
        shot = Image.open(photo).convert("RGB")
        wide = int(w * .74); shot = shot.resize((wide, max(1, round(wide * shot.height / shot.width))))
        if shot.height > h * .34:  # a tall picture is cut to a postcard's shape around its middle
            top = (shot.height - int(h * .34)) // 2; shot = shot.crop((0, top, wide, top + int(h * .34)))
        edge = w // 46
        card = Image.new("RGBA", (shot.width + 2 * edge, shot.height + 2 * edge), "white"); card.paste(shot, (edge, edge))
        card = card.rotate(3, expand=True, resample=Image.BICUBIC)
        shade = Image.new("RGBA", card.size, (0, 0, 0, 0)); shade.paste((0, 0, 0, 150), mask=card.getchannel("A")); shade = shade.filter(ImageFilter.GaussianBlur(w // 60))
        x, y = (w - card.width) // 2, int(h * .36 - card.height / 2)
        back.paste(shade, (x + w // 90, y + w // 60), shade); back.paste(card, (x, y), card)
        middle = y + card.height + h * .07
    draw = ImageDraw.Draw(back)
    size = w // 8 if not photo else w // 10
    while size > 24 and ImageFont.truetype(str(FONT), size).getlength(brand) > w * wide:
        size -= 4
    name = ImageFont.truetype(str(FONT), size)
    draw.text((w / 2, middle), brand, font=name, fill="white", anchor="mm")
    if kind:
        small = ImageFont.truetype(str(FONT), max(22, size * 2 // 5))
        while small.size > 20 and small.getlength(kind) > w * wide:
            small = ImageFont.truetype(str(FONT), small.size - 2)
        draw.text((w / 2, middle + size * .95), kind, font=small, fill=(255, 255, 255, 215), anchor="mm")
    back.save(out)
    return out


def ring(seconds, shows=""):
    """What the real shot sounds like: three slow harp chords that come home on the last picture, over the air of the place itself (crickets when the clip shows
    an evening outside, soft wind by day, neither for a thing on a table). Never silence: measured on 24 December, three films in a row went dead for their last two seconds."""
    import numpy
    sys.path.insert(0, str(HOME / "studio-kit")); import sound
    n = int(seconds * sound.SR); out = numpy.zeros(n)
    for start, loud, strings in ((0, 1, (-12, 0, 4, 7, 12)), (seconds * .33, .8, (-5, 5, 9, 12)), (seconds * .62, 1, (0, 7, 12, 16))):  # a real harp, one string after the other
        for i, half in enumerate(strings):
            at = int((start + i * .11) * sound.SR); string = sound.note("harp", half, seconds)[:max(0, n - at)]; out[at:at + len(string)] += string * loud
    out *= .5 / numpy.abs(out).max(); low = shows.lower()
    if re.search(r"\b(night|evening|dusk|dark|garden|lawn|forest|trees?|hills?|fields?|river|lake|beach|sea|mountains?|park|balcony|outdoors?)\b", low):
        out += (sound.night if re.search(r"\b(night|evening|dusk)\b", low) else sound.air)(seconds)[:n] * 1.1
    return out * numpy.minimum((seconds - numpy.arange(n) / sound.SR) * 2, 1)


def shot(clip, start=0.0, length=None):
    """(start, length) of the longest stretch of this clip that is ONE shot, inside the stretch asked for. A cut from a reel often holds a picture or two of the
    shot before or after it: shown for a blink at the join, or held as the last picture, that is another place or somebody's face."""
    try: whole = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(clip)], capture_output=True, text=True).stdout.strip() or 0)
    except ValueError: return start, length  # no length to be read: taken as it is
    end = min(whole, start + length) if length else whole
    if Path(clip).suffix.lower() not in (".mp4", ".mov", ".webm", ".mkv") or end - start <= 0:
        return start, length
    said = subprocess.run(["ffmpeg", "-nostdin", "-v", "info", "-i", str(clip), "-vf", "select='gt(scene,0.3)',showinfo", "-an", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
    marks = sorted(t for t in (float(x) for x in re.findall(r"pts_time:([0-9.]+)", said)) if start < t < end)
    parts = sorted(zip([start, *marks], [*marks, end]), key=lambda p: p[0] - p[1])  # the longest first
    a, z = parts[0]
    if z - a < .4: return start, length  # marks that leave almost nothing are more likely fast movement than cuts: shown as asked
    return (round(a, 3), round(z - a - (.04 if z < end else 0), 3)) if marks else (start, length)  # a little before the next shot begins


def land(video, clip, brand, kind="", start=0.0, seconds=3.0, speed=1.0, out=None, shows="", name_at=.625, named=True, lead=False, said=0):
    """The drawn story lands on the real place or thing: a real clip of the brand (cleared, no stranger's face) right after the last picture, with the name and what it is
    small at the bottom. Its sound is ring() above, never the clip's own (it can hold somebody's song). Returns the new length.
    named: False when the name can be read in the clip itself. lead: its sound begins under the last drawn picture, after the last spoken word (`said`, in seconds), and the name comes half way through the clip.
    Real footage plays at its own speed, and its last picture is held when it is shorter than the landing: a short cut slowed to a quarter with invented
    pictures between the real ones warped everything that moved (the owner, 26 Dec 2026: "we don't need that warp effect"). `speed` no longer slows anything: it only says
    how much of the clip was ever shown and looked at, and no later picture of the file is used (a cut can end on the next shot of its reel, with somebody's face in it)."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    import numpy, wave
    video = Path(video); w, h, fps, length = facts(video)
    sys.path.insert(0, str(HOME / "studio-kit")); import sound
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        plate = Image.new("RGBA", (w, h), (0, 0, 0, 0)); draw = ImageDraw.Draw(plate); size = w // 11
        while size > 24 and ImageFont.truetype(str(FONT), size).getlength(brand) > w * .62:  # clear of the app's buttons, which cover the right side at this height
            size -= 2
        name, half = ImageFont.truetype(str(FONT), size), max(24, size // 2)
        while half > 18 and ImageFont.truetype(str(FONT), half).getlength(kind) > w * .62:
            half -= 1
        small = ImageFont.truetype(str(FONT), half)
        def write(d, fill, second):
            d.text((w / 2, h * name_at), brand, font=name, fill=fill, anchor="mm"); d.text((w / 2, h * name_at + size * .95), kind, font=small, fill=second, anchor="mm")
        at = length - BLEND; early = max(0, min(LEAD, at - said - .1)) if lead else 0; name_in = BLEND + seconds / 2 if lead else .55
        if named: write(draw, (0, 0, 0, 230), (0, 0, 0, 230)); plate = plate.filter(ImageFilter.GaussianBlur(w // 80)); write(ImageDraw.Draw(plate), (255, 255, 255, 255), (255, 255, 255, 235))
        plate.save(temp / "name.png")
        chord = ring(seconds + BLEND + early, shows)
        if early: k = int(min(early, .5) * sound.SR); chord[:k] *= numpy.linspace(0, 1, k)
        with wave.open(str(temp / "chord.wav"), "wb") as f:
            f.setnchannels(1); f.setsampwidth(2); f.setframerate(sound.SR); f.writeframes((numpy.clip(chord, -.95, .95) * 32767).astype("<i2").tobytes())
        if Path(clip).suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):  # no real clip: a real photo, and the camera moves slowly into it
            whole = seconds + BLEND + .2
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(clip), "-vf", f"scale={w * 2}:{h * 2}:force_original_aspect_ratio=increase,crop={w * 2}:{h * 2},zoompan=z='1+0.1*on/{round(whole * fps)}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={round(whole * fps)}:s={w}x{h}:fps={fps},format=yuv420p",
                            "-frames:v", str(round(whole * fps)), "-c:v", "libx264", "-crf", "14", "-preset", "fast", str(temp / "photo.mp4")], check=True)
            clip, start, speed = temp / "photo.mp4", 0.0, 1.0
        made = temp / "landed.mp4"
        start, used = shot(clip, start, (seconds + BLEND) * min(1, speed))  # only what was ever shown, and of that only one shot
        rate = int(max(5000, min(8500, 520_000 / (length + seconds))))  # about a minute stays under 70 MB, as in studio.encode
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(video), "-ss", str(start), "-t", f"{used:.3f}", "-i", str(clip), "-loop", "1", "-framerate", str(fps), "-t", str(seconds + BLEND), "-i", str(temp / "name.png"), "-i", str(temp / "chord.wav"),
                        "-filter_complex", f"[1:v]setpts=PTS-STARTPTS,scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}," + f"fps={fps}" +
                        f",tpad=stop_mode=clone:stop_duration={seconds + BLEND + 1:.2f},trim=duration={seconds + BLEND},setpts=PTS-STARTPTS,format=yuv420p,setsar=1[r];[2:v]format=rgba,fade=in:st={name_in:g}:d=0.35:alpha=1[n];[r][n]overlay=0:0:shortest=1,format=yuv420p,settb=AVTB[c];"
                        f"[0:v]fps={fps},format=yuv420p,setsar=1,settb=AVTB[f];[f][c]xfade=transition=fade:duration={BLEND}:offset={at:.3f},format=yuv420p[v];"
                        f"[3:a]adelay={int((at - early) * 1000)}:all=1,aresample=48000[k];[0:a]aresample=48000,apad[s];[s][k]amix=inputs=2:duration=first:normalize=0,alimiter=limit=.89:level=false,atrim=duration={length + seconds:.3f}[a]",
                        "-map", "[v]", "-map", "[a]", "-r", str(fps), "-t", f"{length + seconds:.3f}", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-c:v", "libx264", "-crf", "17", "-maxrate", f"{rate}k", "-bufsize", f"{rate * 2}k", "-preset", "fast", "-profile:v", "high", "-level:v", "4.0", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(made)], check=True)
        target = Path(out) if out else video
        target.write_bytes(made.read_bytes())
    return round(length + seconds, 3)


def add(video, brand, kind="", out=None, photo=None, wide=.84):
    """The film with the card joined on. Writes over the film unless out is given. Returns the new length in seconds."""
    video = Path(video)
    w, h, fps, length = facts(video)
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-sseof", "-0.2", "-i", str(video), "-update", "1", "-q:v", "2", str(temp / "last.png")], check=True)
        picture(temp / "last.png", temp / "card.png", brand, kind, photo, wide)
        made = temp / "with-card.mp4"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(video), "-loop", "1", "-framerate", str(fps), "-t", str(SECONDS + BLEND), "-i", str(temp / "card.png"),
                        "-filter_complex", f"[1:v]scale={w}:{h},fps={fps},format=yuv420p,setsar=1,settb=AVTB[c];[0:v]fps={fps},format=yuv420p,setsar=1,settb=AVTB[f];[f][c]xfade=transition=fade:duration={BLEND}:offset={length - BLEND:.3f},format=yuv420p[v];[0:a]apad=pad_dur={SECONDS}[a]",
                        "-map", "[v]", "-map", "[a]", "-r", str(fps), "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-c:v", "libx264", "-crf", "17", "-preset", "fast", "-profile:v", "high", "-level:v", "4.0", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(made)], check=True)
        target = Path(out) if out else video
        target.unlink(missing_ok=True)
        made.replace(target) if made.drive == target.drive else target.write_bytes(made.read_bytes())
    return round(length + SECONDS, 3)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(2)
    film = Path(sys.argv[1])
    print(json.dumps(dict(card=str(film.with_suffix(".card.mp4")), seconds=add(film, sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "", film.with_suffix(".card.mp4"), sys.argv[4] if len(sys.argv) > 4 else None))))
