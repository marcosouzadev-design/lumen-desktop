#!/usr/bin/env python3
"""QA-only: real Plasma wallpaper application, controlled confirmation dialog."""
import os, pathlib, shutil, subprocess, tempfile, time
assert os.getuid()!=0 and os.environ.get("USER")=="lumenqa"
assert os.environ.get("XDG_SESSION_TYPE")=="wayland"
assert "rd.live.image" not in pathlib.Path("/proc/cmdline").read_text().split()
assert pathlib.Path("/etc/lumen-qa/session-fixture-ready").is_file()
qdbus=shutil.which("qdbus6") or shutil.which("qdbus-qt6") or "/usr/lib64/qt6/bin/qdbus"
assert shutil.which("plasma-apply-wallpaperimage"), "native wallpaper tool missing"
def evaluate(source):
    p=subprocess.run([qdbus,"org.kde.plasmashell","/PlasmaShell","org.kde.PlasmaShell.evaluateScript",source],text=True,capture_output=True,timeout=25)
    print(p.stdout,p.stderr,flush=True)
    assert p.returncode==0
    return p.stdout
# Real shipped launcher; intercept only the decision dialogs, not Plasma.
with tempfile.TemporaryDirectory(prefix="lumen-appearance-qa-") as td:
    stub=pathlib.Path(td)/"kdialog"
    stub.write_text('#!/bin/sh\ncase "$1" in --menu) echo "$QA_WALLPAPER";; --yesno|--msgbox) exit 0;; --error) echo "$*" >&2; exit 1;; *) exit 2;; esac\n')
    stub.chmod(0o755)
    for mode in ("light","dark"):
        image="/usr/share/lumen/branding/aurora-"+mode+".svg"
        assert pathlib.Path(image).is_file()
        env=dict(os.environ,PATH=td+":"+os.environ["PATH"],QA_WALLPAPER=mode)
        subprocess.run(["/usr/bin/lumen-appearance"],env=env,check=True,timeout=40)
        script="""
(function(){
  const ds=desktops();
  if(ds.length<1) throw Error("missing desktops");
  for(const d of ds){
    d.currentConfigGroup=["Wallpaper","org.kde.image","General"];
    print("LUMEN_WALLPAPER_IMAGE="+d.readConfig("Image",""));
  }
})();
"""
        # Give the native service time to persist the setting.
        for _ in range(15):
            out=evaluate(script)
            values=[x.strip().split("=",1)[1] for x in out.splitlines() if x.strip().startswith("LUMEN_WALLPAPER_IMAGE=")]
            if values and all(v in (image,"file://"+image) for v in values):
                print("QA_WALLPAPER_"+mode.upper()+"=pass",flush=True)
                break
            time.sleep(2)
        else:
            raise AssertionError("wallpaper readback mismatch: "+out)
print("QA_APPEARANCE_RUNTIME=pass",flush=True)
