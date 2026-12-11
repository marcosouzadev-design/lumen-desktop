#!/usr/bin/env python3
"""Disposable installed QA session only. Restart only the user's Plasma Shell."""
import os,pathlib,shutil,subprocess,time
assert os.getuid()!=0 and os.environ.get("USER")=="lumenqa"
assert pathlib.Path("/etc/lumen-qa/session-fixture-ready").is_file()
assert "rd.live.image" not in pathlib.Path("/proc/cmdline").read_text().split()
unit="plasma-plasmashell.service"
def require(args,timeout=30):
    p=subprocess.run(args,text=True,capture_output=True,timeout=timeout,check=True)
    return p.stdout.strip()
def mainpid():
    return int(require(["systemctl","--user","show",unit,"-p","MainPID","--value"]))
old=mainpid()
kwin=require(["pgrep","-u",str(os.getuid()),"-x","kwin_wayland"])
assert old>0 and kwin.isdigit()
require(["systemctl","--user","restart",unit],timeout=60)
new=mainpid()
assert new>0 and new!=old,(old,new)
assert require(["pgrep","-u",str(os.getuid()),"-x","kwin_wayland"])==kwin
print("QA_LAYOUT_SHELL_RESTART_PIDS",old,new,flush=True)
qdbus=shutil.which("qdbus6") or shutil.which("qdbus-qt6") or "/usr/lib64/qt6/bin/qdbus"
# Read persisted layout only; never reapply it or replace user configuration.
query="""
(function(){
 const ps=panels();
 const top=ps.filter(p=>p.location==="top");
 const bottom=ps.filter(p=>p.location==="bottom");
 const types=p=>p.widgetIds.map(id=>p.widgetById(id).type);
 if(ps.length!==2||top.length!==1||bottom.length!==1) throw Error("unexpected panels");
 if(top[0].lengthMode!=="fill"||bottom[0].lengthMode!=="fit"||bottom[0].alignment!=="center") throw Error("unexpected geometry");
 for(const n of ["kickoff","appmenu","panelspacer","systemtray","digitalclock"]) if(!types(top[0]).includes("org.kde.plasma."+n)) throw Error("missing top "+n);
 for(const n of ["icontasks","trash"]) if(!types(bottom[0]).includes("org.kde.plasma."+n)) throw Error("missing dock "+n);
 print("QA_LAYOUT_RESTART_READBACK=pass");
})();
"""
for _ in range(20):
    try:
        out=require([qdbus,"org.kde.plasmashell","/PlasmaShell","org.kde.PlasmaShell.evaluateScript",query],timeout=5)
        if "QA_LAYOUT_RESTART_READBACK=pass" in out:
            print(out,flush=True)
            break
    except (subprocess.CalledProcessError,subprocess.TimeoutExpired):
        pass
    time.sleep(2)
else:
    raise AssertionError("Persisted Signature layout was not restored after shell restart")
assert mainpid()==new
assert require(["pgrep","-u",str(os.getuid()),"-x","kwin_wayland"])==kwin
print("QA_LAYOUT_SHELL_RESTART=pass",flush=True)
