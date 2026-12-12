#!/usr/bin/env python3
"""Read-only native first-appearance gate for a fresh corrective Live candidate."""
import os,pathlib,re,shutil,subprocess,sys

def native_result(stdout):
    # Plasma evaluateScript concatenates print() calls without separators.
    match=re.fullmatch(r"QA_LIVE_NATIVE_RESULT=([1-9][0-9]*):pass",stdout.strip())
    if not match:
        raise AssertionError(f"Unexpected native appearance result: {stdout!r}")
    return ("QA_LIVE_NATIVE_SCREEN_COUNT="+match.group(1),
            "QA_LIVE_NATIVE_FIRST_APPEARANCE=pass")

if sys.argv[1:]==["--self-test"]:
    expected=("QA_LIVE_NATIVE_SCREEN_COUNT=1","QA_LIVE_NATIVE_FIRST_APPEARANCE=pass")
    assert native_result("QA_LIVE_NATIVE_RESULT=1:pass\n")==expected
    assert native_result("QA_LIVE_NATIVE_RESULT=2:pass")[0].endswith("=2")
    for bad in ("","QA_LIVE_NATIVE_RESULT=0:pass","QA_LIVE_NATIVE_RESULT=1:fail",
                "Error: QA_LIVE_NATIVE_RESULT=1:pass",
                "QA_LIVE_NATIVE_RESULT=1:passQA_LIVE_NATIVE_RESULT=2:pass",
                "QA_LIVE_NATIVE_SCREEN_COUNT=1QA_LIVE_NATIVE_FIRST_APPEARANCE=pass"):
        try:
            native_result(bad)
        except AssertionError:
            pass
        else:
            raise AssertionError("Malformed native result accepted: "+bad)
    print("QA_NATIVE_REPORT_REGRESSION=pass")
    sys.exit(0)

assert os.getuid()!=0 and "rd.live.image" in pathlib.Path("/proc/cmdline").read_text().split()
assert os.environ.get("XDG_SESSION_TYPE")=="wayland"
assert pathlib.Path("/usr/share/lumen/branding/aurora-dark.svg").is_file()
# QA command output uses LC_ALL=C; verify the actual desktop process environment.
pid=subprocess.check_output(["pgrep","-u",str(os.getuid()),"-x","plasmashell"],text=True).strip()
assert pid.isdigit(),pid
env=dict(x.split(b"=",1) for x in (pathlib.Path("/proc")/pid/"environ").read_bytes().split(b"\0") if b"=" in x)
lang=env.get(b"LC_ALL") or env.get(b"LC_MESSAGES") or env.get(b"LANG",b"")
assert lang.lower().replace(b"-",b"")==b"pt_br.utf8",lang
print("QA_LIVE_PTBR_SESSION=pass")
assert '"Lumen Desktop"' in next(x for x in pathlib.Path("/etc/os-release").read_text().splitlines() if x.startswith("NAME="))
print("QA_LIVE_BRANDING=pass")
def prop(name):
    return subprocess.check_output(["systemctl","show","ldconfig.service","-p",name,"--value"],text=True).strip()
assert pathlib.Path("/etc/ld.so.cache").stat().st_size>0
assert prop("ConditionResult")=="no" and prop("ExecMainStartTimestampMonotonic")=="0", "ldconfig executed or was not condition-skipped"
print("QA_LIVE_LDCONFIG_CONDITION_SKIP=pass")
qdbus=shutil.which("qdbus6") or shutil.which("qdbus-qt6") or "/usr/lib64/qt6/bin/qdbus"
# No application of layout or wallpaper: read existing shell state only.
source="""
(function(){
    const ps=panels();
    const types=p=>p.widgetIds.map(id=>p.widgetById(id).type);
    const top=ps.filter(p=>p.location==="top");
    const bottom=ps.filter(p=>p.location==="bottom");
    if(screenCount<1||ps.length!==2||top.length!==1||bottom.length!==1) throw Error("unexpected panels/screens");
    if(top[0].screen!==0||bottom[0].screen!==0) throw Error("panels not on screen 0");
    if(top[0].lengthMode!=="fill"||bottom[0].lengthMode!=="fit"||bottom[0].alignment!=="center") throw Error("unexpected geometry");
    for(const name of ["kickoff","appmenu","panelspacer","systemtray","digitalclock"])
        if(!types(top[0]).includes("org.kde.plasma."+name)) throw Error("missing top "+name);
    for(const name of ["icontasks","trash"])
        if(!types(bottom[0]).includes("org.kde.plasma."+name)) throw Error("missing dock "+name);
    for(let i=0;i<screenCount;i++){
        const d=desktopForScreen(i);
        if(!d||d.wallpaperPlugin!=="org.kde.image") throw Error("missing wallpaper plugin");
        d.currentConfigGroup=["Wallpaper","org.kde.image","General"];
        if(String(d.readConfig("Image",""))!=="file:///usr/share/lumen/branding/aurora-dark.svg") throw Error("unexpected wallpaper");
    }
    print("QA_LIVE_NATIVE_RESULT="+screenCount+":pass");
})();
"""
p=subprocess.run([qdbus,"org.kde.plasmashell","/PlasmaShell","org.kde.PlasmaShell.evaluateScript",source],text=True,capture_output=True,timeout=25,check=True)
if p.stderr.strip():
    print(p.stderr,file=sys.stderr,flush=True)
for marker in native_result(p.stdout):
    print(marker,flush=True)
