"""Private offline studio adapter. Execute only on explicit production commands."""
import os
import subprocess
import shutil
import tempfile
from contextlib import contextmanager
from core import *
from production import package

RUNTIME = RENDERER


class Busy(ValueError):
    """The machine is taken. Nothing was started, so the same step can simply run again."""


def drop(folder):
    """Takes a film's build folder away again. Only a folder inside the renderer's own room for builds, never that room itself: whatever else it is handed stays as it is. Says whether it was such a folder."""
    spot, room = Path(folder).resolve(), (RUNTIME / "v3-local").resolve()
    if room not in spot.parents: return False
    shutil.rmtree(folder, ignore_errors=True); return True


@contextmanager
def shared_lock(who):
    """This computer's own heavy-job lock, when settings.json names one. Every session on it uses the same tool."""
    if not HEAVY_LOCK.is_file():
        raise Busy("settings.json names a heavy_lock tool that is not there. Nothing started")
    tool=[sys.executable,"-B",str(HEAVY_LOCK)]
    # One try. A waiting child could outlive this command and hold the lock for nobody.
    got=subprocess.run([*tool,"take",who,"--wait","0"],capture_output=True,encoding="utf-8",errors="replace")
    if got.returncode:
        raise Busy("Renderer busy, nothing started. Run the same command later. "+((got.stdout or "")+(got.stderr or "")).strip()[-300:])
    try:
        yield
    finally:
        subprocess.run([*tool,"free",who],capture_output=True)


@contextmanager
def heavy(who="blueai-shorts"):
    if HEAVY_LOCK:
        with shared_lock(who):
            yield
        return
    with (Path(tempfile.gettempdir())/"blueai-private-render.lock").open("a+b") as lock:
        if not lock.tell():
            lock.write(b"1")
            lock.flush()
        lock.seek(0)
        try:
            if os.name=="nt":
                import msvcrt
                msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError as exc:
            raise Busy("Renderer busy, nothing started. Run the same command later") from exc
        yield


def browser_path(modules):
    return modules/".remotion/chrome-headless-shell/win64/chrome-headless-shell-win64/chrome-headless-shell.exe"


def missing_inputs(run):
    """Read-only production dependencies. Never install or launch a service."""
    from production import ui_profile
    missing=[]
    for platform in run.req["platforms"]:
        try:
            ui_profile(run,platform)
        except FileNotFoundError:
            missing.append("Missing portrait layout for "+platform)
        except (KeyError,ValueError,TypeError,OSError) as exc:
            missing.append(f"Recheck {platform} portrait controls. {exc}")
    modules=RUNTIME/"node_modules"
    for tool in ("node","ffmpeg","ffprobe"):
        if not shutil.which(tool):
            missing.append(tool)
    for artifact in ("typescript/bin/tsc","three/package.json","remotion/package.json",
                     "@remotion/renderer/package.json","@remotion/bundler/package.json"):
        if not (modules/artifact).is_file():
            missing.append(artifact)
    if not browser_path(modules).is_file():
        missing.append("Local headless browser for this renderer")
    return missing


def local_launcher(source,modules):
    browser=browser_path(modules)
    check(browser.is_file(),"Missing local headless browser. Automatic downloads are disabled")
    marker="const opts = { serveUrl,"
    check(source.count(marker)==1,"Unknown renderer options. Verify the local browser binding")
    return source.replace(marker,marker+" browserExecutable: "+json.dumps(str(browser))+",")


def stage(run,key,info,payload):
    files,src,cues,assets,voice=payload
    folder=RUNTIME/"v3-local"/info["build"]
    modules=RUNTIME/"node_modules"
    compiler=modules/"typescript/bin/tsc"
    check(compiler.is_file(),"Local renderer dependencies missing. Do not fetch anything")
    for sub in ("src","public","out"):
        (folder/sub).mkdir(exist_ok=True,parents=True)
    base=KIT/"studio-kit"
    # Remotion takes the nearest package.json as the project, and looks for public/ beside it.
    write_json(folder/"package.json",dict(name="local-build",private=True),replace=True)
    for name in ("render.mjs","stills.mjs","sound.py","sounds.zip","public/baloo-latin-800.woff2"):
        if name.endswith(".mjs"):
            (folder/name).write_text(local_launcher((base/name).read_text(encoding="utf-8"),modules),encoding="utf-8")
        else:
            shutil.copyfile(base/name,folder/name)
    for name,path in files.items():
        shutil.copyfile(path,folder/"src"/name)
    for asset,row in assets.items():
        src_asset=local(run.brief.parent,row["file"])
        shutil.copyfile(src_asset,folder/"public"/(identifier(asset)+src_asset.suffix))
    if voice:
        shutil.copyfile(voice,folder/"out"/(key+"_vo.wav"))
        shutil.copyfile(voice.with_name("voice.json"),folder/"src/voice.json")
    stable(folder/"cues.json",cues)
    (folder/"src"/(key+".tsx")).write_text(src,encoding="utf-8")
    index=(base/"src/index.tsx").read_text(encoding="utf-8-sig")
    index=(index[:index.index("/** Starter")]+f'import Scene from "./{key}"\n'+
           f'const LIST: [string, React.FC, number][] = [["{key}",Scene,{info["frames"]}]]\n'+index[index.index("const Root:"):])
    (folder/"src/index.tsx").write_text(index,encoding="utf-8")
    return folder,compiler


def call(folder,*args):
    subprocess.run(list(map(str,args)),cwd=folder,env=dict(os.environ,npm_config_offline="true"),
                   stdout=subprocess.DEVNULL,check=True)


def stills_id(folder,info):
    names=[folder/"out"/"inspect"/f"f{x:04d}.jpg" for x in info["samples"]]
    return digest([{k:v for k,v in info.items() if k!="ui"},[file_id(path) for path in names],file_id(folder/"out"/(info["id"]+".wav"))])


def probe(video,frames):
    data=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(video)]))
    v=next((s for s in data["streams"] if s["codec_type"]=="video"),{})
    a=next((s for s in data["streams"] if s["codec_type"]=="audio"),{})
    check((v.get("width"),v.get("height"),v.get("codec_name"),v.get("pix_fmt"))==(1080,1920,"h264","yuv420p"),
          "Check vertical H.264 export")
    check(a.get("codec_name")=="aac" and int(v["nb_frames"])==frames and
          abs(float(a["duration"])-frames/30)<.12 and abs(float(v["duration"])-frames/30)<.05,
          "Check duration, frame count and audio")


def encode(picture,mix,video,frames):
    """Join picture and sound. Browser frames are full range, phones expect limited range bt709. Nothing unchecked lands on the export path."""
    rate=int(max(5000,min(8500,520_000/(frames/30))))  # one good file: about a minute stays under 70 MB (the owner's limit), and nobody needs a second, smaller copy
    draft=video.with_name(video.stem+".part.mp4")
    draft.unlink(missing_ok=True)
    call(video.parent,"ffmpeg","-nostdin","-v","error","-i",picture,"-i",mix,
         "-vf","scale=in_range=full:out_range=limited:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p",
         "-color_range","tv","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",
         "-c:v","libx264","-crf","17","-maxrate",f"{rate}k","-bufsize",f"{rate*2}k","-preset","fast","-profile:v","high","-level:v","4.0",
         "-af","loudnorm=I=-14:TP=-1.5:LRA=10","-ar",48000,"-c:a","aac","-b:a","192k","-movflags","+faststart",draft)
    try:
        probe(draft,frames)
    except ValueError:
        draft.unlink()
        raise
    check(not video.exists(),"Existing export. Preserve it and use a new revision")
    draft.replace(video)


def produce(run,key,action):
    info,payload=package(run,key)
    if action=="preflight":
        return info
    check(run.allow_media, "Local media creation was not requested")
    slot=run.folder(key)
    video=slot/"video.mp4"
    check(action=="sample" or not video.exists(), "Existing export. Preserve it and use a new revision")
    with heavy(f"blueai-shorts/{run.root.name}/{os.getpid()}, {key} {action}"):
        folder,compiler=stage(run,key,info,payload)
        mix=folder/"out"/(key+".wav")
        if action=="sample":
            call(folder,"node",compiler,"--noEmit","--jsx","react-jsx","--skipLibCheck","--esModuleInterop",
                 "--resolveJsonModule","--module","esnext","--moduleResolution","bundler","--target","es2022","src/index.tsx")
            call(folder,sys.executable,"-B","sound.py",key,info["frames"]/30,"cues.json")
            call(folder,"node","stills.mjs",key,",".join(map(str,info["samples"])),"out/inspect",.5)
            return dict(info,review_id=stills_id(folder,info),stills=str(folder/"out/inspect"),audio=str(mix))
        check(action=="render","Unknown local operation")
        rough=run.load(key+"/rough.json")
        check(rough["review_id"]==stills_id(folder,info) and rough["isolated"] is True, "Need independent rough review")
        require(rough,"session evidence", "Rough review")
        for k in ("action","consequence","contacts","safe_area","identity","truth","copy","timing","sound"):
            check(rough[k]=="PASS",f"Unresolved rough {k}")
        if payload[-1]:
            check(rough.get("pronunciation")=="PASS","Check voice and pronunciation first")
        call(folder,"node","render.mjs",key,"angle","4")
        encode(folder/"out"/key/"video.mp4",mix,video,info["frames"])
        record=dict(media=file_id(video),build=info["build"],rough=digest(rough))
        stable(slot/"render.json",record)
        return dict(record,path=str(video))
