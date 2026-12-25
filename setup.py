"""One-time setup: finds what this computer is missing and, with the user's yes, downloads and installs it.

  python -B -X utf8 setup.py                    says what is missing and how big it is. Changes nothing
  python -B -X utf8 setup.py --yes "their yes"  installs all of it, checks everything and makes a ten second film and says READY, or what is left and why
  python -B -X utf8 setup.py --film             makes that film again when nothing is missing: it shows that this computer can make one. Downloads nothing

Everything comes from its maker's own address, in a fixed version where there is one. It can be started again at any time: what is there already is left alone."""
import argparse, hashlib, importlib.util, json, os, re, shutil, subprocess, sys, urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))
VOICE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = {"kokoro-v1.0.onnx": "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5", "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"}
WINGET = {"ffmpeg": "Gyan.FFmpeg", "node": "OpenJS.NodeJS.LTS", "git": "Git.Git"}
PIP = {"numpy": "numpy", "PIL": "pillow", "faster_whisper": "faster-whisper", "yt_dlp": "yt-dlp"}
MODELS = ("small.en", "small")
BROWSER = ".remotion/chrome-headless-shell/win64/chrome-headless-shell-win64/chrome-headless-shell.exe"  # the same place as studio.browser_path, which cannot be asked before the companion skill is here

CLAUDE = ("The writers and readers of this skill run through the command `claude`, and this computer has only the app or neither. Tell the user in one sentence: open a terminal, run "
          "`npm install -g @anthropic-ai/claude-code`, then `claude` once and sign in with the same account. It is free with their plan and cannot be done for them, the sign-in is theirs")


def run(args, cwd=None):
    exe = shutil.which(args[0])
    if not exe:
        raise RuntimeError(f"{args[0]} is not installed")
    got = subprocess.run([exe, *map(str, args[1:])], cwd=cwd, stdout=sys.stderr, stderr=sys.stderr)
    if got.returncode:
        raise RuntimeError(f"{' '.join(map(str, args[:3]))} failed (code {got.returncode}), its own words are above")


def program(name):
    if sys.platform != "win32" or not shutil.which("winget"):
        raise RuntimeError(f"install {name} by hand, this computer has no winget")
    run(["winget", "install", "-e", "--id", WINGET[name], "--accept-source-agreements", "--accept-package-agreements", "--disable-interactivity"]); __import__("paths").fresh_path()
    if not shutil.which(name):
        raise RuntimeError(f"{name} is installed, but only a new window sees it: close this session, open it again and start the setup once more")


def voice_file(name, folder):
    folder.mkdir(parents=True, exist_ok=True); part = folder / (name + ".part"); seen = hashlib.sha256()
    with urllib.request.urlopen(VOICE + name, timeout=60) as r, open(part, "wb") as f:
        while block := r.read(1 << 20):
            f.write(block); seen.update(block)
    if seen.hexdigest() != FILES[name]:
        part.unlink(); raise RuntimeError(f"{name} did not arrive as its maker published it. Nothing was kept")
    part.replace(folder / name)


def model_here(name):
    try:
        from faster_whisper.utils import download_model
        download_model(name, local_files_only=True); return True
    except Exception:
        return False


def model(name):  # in a process of its own: the package may have been installed a moment ago
    run([sys.executable, "-c", f"from faster_whisper.utils import download_model; download_model({name!r})"])


def speaks(python):
    return subprocess.run([str(python), "-c", "import kokoro_onnx"], capture_output=True).returncode == 0


def plan(hindi=False):
    """What is missing, in the order it must be installed: (what it is for a person, megabytes, how)."""
    import paths
    todo = [(f"{n} ({why})", mb, lambda n=n: program(n)) for n, why, mb in (("git", "fetches the companion skill", 60), ("ffmpeg", "cuts and joins video", 200), ("node", "runs the 3D renderer", 90)) if not shutil.which(n)]
    if not (paths.BI / "scripts/brand.py").is_file():
        todo.append(("the companion skill brand-integration", 1, lambda: run(["git", "clone", "https://github.com/arpityadav-bst/brand-integration.git", paths.BI])))
    need = [p for m, p in PIP.items() if importlib.util.find_spec(m) is None]
    if not shutil.which("yt-dlp") and "yt-dlp" not in need:
        need.append("yt-dlp")
    if need:
        todo.append(("Python parts: " + ", ".join(need), 250, lambda: run([sys.executable, "-m", "pip", "install", "-U", *need])))
    if not speaks(paths.VOICE_PYTHON):
        todo.append(("the free narrator's program", 60, lambda: run([paths.VOICE_PYTHON, "-m", "pip", "install", "kokoro-onnx"])))
    for name, mb in zip(FILES, (326, 28)):
        if not (paths.VOICE_MODELS / name).is_file():
            todo.append((f"the free narrator's voice, {name}", mb, lambda name=name: voice_file(name, paths.VOICE_MODELS)))
    if hindi and not model_here("medium"):
        todo.append(("the listening model for Hindi", 1500, lambda: model("medium")))
    if not (paths.RENDERER / "node_modules/@remotion/renderer/package.json").is_file():
        todo.append(("the 3D renderer", 700, lambda: run(["npm", "ci", "--no-audit", "--no-fund"], paths.RENDERER)))
    if not (paths.RENDERER / "node_modules" / BROWSER).is_file():
        todo.append(("the renderer's own browser", 250, lambda: run(["npx", "remotion", "browser", "ensure"], paths.RENDERER)))
    todo += [(f"the listening model {m} (checks what a voice really says)", 480, lambda m=m: model(m)) for m in MODELS if not model_here(m)]
    return todo


def left():
    """What the full check still finds, asked in a fresh process so nothing is remembered from before the setup."""
    got = subprocess.run([sys.executable, "-B", "-X", "utf8", str(ROOT / "ready.py"), "--production"], capture_output=True, text=True, encoding="utf-8")
    try:
        return json.loads(got.stdout)["missing"]
    except (ValueError, KeyError):
        return [(got.stderr or got.stdout)[-400:]]


def signed_in():
    """Whether Claude Code really answers. A program that is there but not signed in would fail at the first job of a run."""
    if not shutil.which("claude"):
        return CLAUDE
    try:
        got = subprocess.run([shutil.which("claude"), "-p", "--safe-mode", "--strict-mcp-config", "--model", "haiku", "--tools", "", "--output-format", "json"], input="Answer with the word yes.", capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        data = json.loads(got.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return "Claude Code is installed but gave no answer. Tell the user to open a terminal, type claude and sign in once."
    said = str(data.get("result"))[:160]
    return "" if not data.get("is_error") or re.search(r"limit|overloaded", said, re.I) else f"Claude Code is installed but does not answer ({said}). Tell the user to open a terminal, type claude and sign in once."


def film():
    """The ten second film that proves this computer can make one, in a fresh process: a part may have been installed a moment ago. Returns what it made, and what went wrong."""
    got = subprocess.run([sys.executable, "-B", "-X", "utf8", str(ROOT / "scripts/first_film.py")], capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        made = json.loads(got.stdout.strip().splitlines()[-1])
        if got.returncode == 0 and Path(made["film"]).is_file(): return made, ""
    except (ValueError, KeyError, IndexError):
        pass
    return {}, (got.stderr or got.stdout).strip()[-600:] or "The first film was not made and gave no reason"


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ask.add_argument("--yes", metavar="WORDS", help="the user's own words that allow the downloads")
    ask.add_argument("--hindi", action="store_true", help="the films will be spoken in Hindi or Hinglish: one more listening model")
    ask.add_argument("--film", action="store_true", help="make the ten second test film again. Only when nothing is missing, and nothing is downloaded")
    got = ask.parse_args(); words, todo = got.yes, plan(got.hindi)
    if words is None and got.film:
        still = [t[0] for t in todo] or left()
        made, wrong = ({}, "") if still else film()
        print(json.dumps(dict(status="READY" if made else "LEFT", missing=still, **made, **({"wrong": wrong} if wrong else {})), ensure_ascii=False)); return int(not made)
    if words is None:
        still = [] if todo else left() + [x for x in (signed_in(),) if x and x != CLAUDE]
        print(json.dumps(dict(status="ASK" if todo else "READY" if not still else "LOOK", missing=[t[0] for t in todo], megabytes=sum(t[1] for t in todo), still=still,
                              say=("Offer to set everything up in one sentence, with the size. On their yes: setup.py --yes \"their words\"" if todo else "") + ("" if shutil.which("claude") else (" " if todo else "") + CLAUDE) + ("" if os.name == "nt" else " This is not a Windows computer: scouting and ideas work here, making films does not. Say so before anything is downloaded")), ensure_ascii=False)); return 0
    if not re.search(r"\w", words):
        sys.exit("--yes needs the user's own words")
    failed = []
    for what, mb, how in todo:
        print(f"... {what}", file=sys.stderr, flush=True)
        try:
            how()
        except Exception as error:  # one part that fails does not stop the others; all are named at the end
            failed.append(f"{what}: {error}")
    still = left() + [x for x in (signed_in(),) if x and x != CLAUDE]; made = {}
    if not still and not failed:  # only a film shows that a film can be made
        print("... a ten second film", file=sys.stderr, flush=True); made, wrong = film(); still += [wrong] if wrong else []
    print(json.dumps(dict(status="READY" if not still and not failed else "LEFT", installed=len(todo) - len(failed), failed=failed, still=still, **made), ensure_ascii=False)); return int(bool(still or failed))


if __name__ == "__main__":
    sys.exit(main())
