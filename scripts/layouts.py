"""Offline portrait placement from published guidance. No capture needed for Shorts or Reels."""
import argparse
import json
import math
import re
from datetime import date, datetime, timezone, timedelta
from pathlib import Path
import core
from core import check, digest, file_id, identifier, read, require, stable, write_json

GUIDES=Path(__file__).resolve().parents[1]/"platform-ui"/"published.json"
SUPPORTED=("instagram","youtube")


def published(platform,placement):
    data=read(GUIDES)
    check(data["viewport"]==[1080,1920] and date.fromisoformat(data["checked_utc"])<=today(),
          "Check the published layout reference")
    entry=data[platform][placement]
    check(entry["source"].startswith("https://"),"Missing public layout source")
    x,y,r,b=box([v/size for v,size in zip(entry["edges"],(1080,1920,1080,1920),strict=True)])
    blocked=[[0,0,1,y],[0,b,1,1],[0,y,x,b],[r,y,1,b]]
    if "rail" in entry:
        left,top=entry["rail"]
        rail=list(box([left/1080,top/1920,1,b]))
        check(x<rail[0]<r and y<=rail[1]<b,"Action rail outside layout")
        blocked.append(rail)
        r=rail[0]
    for rect in blocked:
        box(rect)
    return dict(platform=platform,viewport=data["viewport"],text_safe=[x,y,r,b],blocked=sorted(blocked))

def box(rect):
    check(isinstance(rect,(list,tuple)) and len(rect)==4 and
          all(type(n) in (int,float) and math.isfinite(n) for n in rect),"Expected four finite coordinates")
    x,y,r,b=rect
    check(0<=x<r<=1 and 0<=y<b<=1,"Offscreen or invalid rectangle")
    return x,y,r,b


def today():
    return datetime.now(timezone.utc).date()


def intersect(rects):
    return list(box([fn(r[i] for r in rects) for i,fn in enumerate((max,max,min,min))]))


def derive(raw):
    """Convert display pixels to source-frame coordinates including cropped edges."""
    check(set(raw)<=set("platform layout device revision captured sha256 confirmed valid_days screen video controls text".split()),
          "Only measurement data belongs in a UI profile")
    require(raw,"platform layout device revision captured sha256","Measurement")
    check(raw["platform"] in core.PLATFORMS and identifier(raw["layout"])==raw["layout"].lower(),
          "Unknown platform or layout")
    check(re.fullmatch("[0-9a-f]{64}",raw["sha256"]) and raw.get("confirmed") is True,"Confirm the visible controls")
    days=raw.get("valid_days",30)
    check(type(days) is int and 1<=days<=90,"Use a review interval of 1 to 90 days")
    start=date.fromisoformat(raw["captured"])
    check(start<=today()<start+timedelta(days=days),"Future or expired capture. Recalibrate from the current interface.")
    w,h=raw["screen"]
    check(all(type(n) is int and n>0 for n in (w,h)),"Invalid screen size")
    x,y,width,height=raw["video"]
    check(all(type(n) in (int,float) and math.isfinite(n) for n in raw["video"]) and
          min(width,height)>0 and abs(16*width-9*height)<=16,"Mark the full 9:16 image, including cropped pixels")
    visible=box([max(0,-x/width),max(0,-y/height),min(1,(w-x)/width),min(1,(h-y)/height)])
    l,t,r,b=visible
    blocked=[a for a,yes in [([0,0,l,1],l>0),([0,0,1,t],t>0),([r,0,1,1],r<1),([0,b,1,1],b<1)] if yes]
    def normalize(rect):
        check(all(type(n) in (int,float) and math.isfinite(n) for n in rect),"Invalid pixel coordinates")
        a,c,d,e=rect
        check(0<=a<d<=w and 0<=c<e<=h,"Rectangle outside screenshot")
        return intersect([visible,[(a-x)/width,(c-y)/height,(d-x)/width,(e-y)/height]])
    check(isinstance(raw["controls"],dict) and all(k in raw["controls"] for k in ("top","rail","bottom")),
          "Mark top controls, action rail and bottom copy")
    blocked.extend(normalize(rect) for rect in raw["controls"].values())
    safe=normalize(raw["text"])
    check(all(safe[2]<=a or safe[0]>=d or safe[3]<=c or safe[1]>=e for a,c,d,e in blocked),
          "Text area overlaps controls")
    return dict(platform=raw["platform"],viewport=[1080,1920],text_safe=safe,blocked=blocked)


def overlay(shape):
    def rect(coords,color):
        a,b,c,d=coords
        return f'<rect x="{1080*a:.3f}" y="{1920*b:.3f}" width="{1080*(c-a):.3f}" height="{1920*(d-b):.3f}" fill="{color}" fill-opacity=".24" stroke="{color}" stroke-width="3"/>'
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1920" width="1080" height="1920">'+
            ''.join(rect(r,"#ec4545") for r in shape["blocked"])+rect(shape["text_safe"],"#00b89a")+'</svg>')


def folder(platform,layout):
    check(platform in core.PLATFORMS,"Unknown platform")
    base=(core.HOME/"platform-ui").resolve()
    path=(base/platform/identifier(layout)).resolve()
    check(path.parent.parent==base,"Invalid profile directory")
    return path


def install(raw,image):
    from PIL import Image
    shape=derive(raw)
    check(file_id(image)==raw["sha256"],"Screenshot fingerprint mismatch")
    with Image.open(image) as im:
        check(im.format in ("PNG","JPEG") and list(im.size)==raw["screen"] and im.getexif().get(274,1)==1,
              "Use a correctly oriented PNG or JPEG of the measured size")
    with Image.open(image) as im:
        im.verify()
    return register(raw,shape)


def register(raw,shape):
    path=folder(raw["platform"],raw["layout"])
    current=path/"current.json"
    if current.exists():
        check(read(current)["captured"]<=raw["captured"],"Refuse to replace a newer calibration")
    version=digest(raw)
    stable(path/version/"measurement.json",raw)
    stable(path/version/"profile.json",shape)
    (path/version/"overlay.svg").write_text(overlay(shape),encoding="utf-8")
    write_json(current,dict(id=version,captured=raw["captured"]),replace=True)
    return dict(installed=str(path/version),mask=digest(shape),source_stored=False)


def load_profile(platform,name):
    if platform in SUPPORTED and name in ("organic","ad","mobile"):
        return published(platform,"organic" if name=="mobile" else name)
    root=folder(platform,name)
    pointer=read(root/"current.json")
    key=pointer["id"]
    check(re.fullmatch("[a-f0-9]{64}",key),"Invalid calibration fingerprint")
    meta=read(root/key/"measurement.json")
    check(digest(meta)==key and meta["platform"]==platform and meta["layout"]==name and
          meta["captured"]==pointer["captured"],"Changed or mismatched UI calibration")
    shape=derive(meta)
    check(read(root/key/"profile.json")==shape,"Changed profile. Restore the measured version")
    return shape


def resolve(run,platform):
    targets=run.req.get("ui_layouts",{}).get(platform,["organic" if platform in SUPPORTED else "mobile"])
    check(isinstance(targets,list) and targets and len(set(targets))==len(targets),"Choose distinct target layouts")
    profiles=[load_profile(platform,key) for key in targets]
    # Only geometric changes affect inspection. Device labels and private paths stay local.
    return dict(platform=platform,viewport=[1080,1920],
                text_safe=intersect([p["text_safe"] for p in profiles]),
                blocked=[list(r) for r in sorted({tuple(r) for p in profiles for r in p["blocked"]})])


def plan(platform):
    check(platform in core.PLATFORMS,"Unknown platform")
    if platform in SUPPORTED:
        return dict(published(platform,"organic"),status="PLANNING_ONLY",clearance=False)
    return dict(status="PLANNING_ONLY",platform=platform,clearance=False,
                source="Legacy shared SHOT-NOTES limits with an inset for drafts",
                keep_key_content=[.12,.15,.79,.65])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=["install","show","plan"])
    parser.add_argument("input",help="Measurement JSON for install, platform otherwise")
    parser.add_argument("target",nargs="?",help="Screenshot for legacy install, organic or ad for show")
    args=parser.parse_args()
    try:
        if args.action=="install":
            result=install(read(Path(args.input)),Path(args.target))
        elif args.action=="plan":
            result=plan(args.input)
        else:
            name=args.target or ("organic" if args.input in SUPPORTED else "mobile")
            result=load_profile(args.input,name)
            if args.input in SUPPORTED and name in ("organic","mobile","ad"):
                data=read(GUIDES)
                result.update(checked_utc=data["checked_utc"],reference=data[args.input]["organic" if name=="mobile" else name])
        print(json.dumps(result))
    except (TypeError,KeyError,ValueError,AttributeError,OSError,ImportError,ArithmeticError) as error:
        parser.error(str(error))
