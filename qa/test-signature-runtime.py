#!/usr/bin/env python3
"""Exercise the real Plasma scripting API in a disposable Live session only."""
import os,pathlib,shutil,subprocess,time
assert os.getuid()!=0 and "rd.live.image" in pathlib.Path("/proc/cmdline").read_text().split()
assert os.environ.get("XDG_SESSION_TYPE")=="wayland"
qdbus=shutil.which("qdbus6") or shutil.which("qdbus-qt6") or "/usr/lib64/qt6/bin/qdbus"
def evaluate(source):
    p=subprocess.run([qdbus,"org.kde.plasmashell","/PlasmaShell","org.kde.PlasmaShell.evaluateScript",source],text=True,capture_output=True,timeout=25)
    print(p.stdout,p.stderr,flush=True)
    if p.returncode: raise RuntimeError("Plasma evaluateScript failed")
    return p.stdout
# Apply only the shipped script, not a synthetic reconstruction.
evaluate(pathlib.Path("/usr/share/lumen/layout.js").read_text())
time.sleep(3)
# Independent readback: do not infer success from the apply call exit code alone.
# Verify the actual panel geometry modes and expected widget types.
out=evaluate("""
(function(){
  const ps=panels();
  const types=p=>p.widgetIds.map(id=>p.widgetById(id).type);
  const top=ps.filter(p=>p.location==="top");
  const bottom=ps.filter(p=>p.location==="bottom");
  if(ps.length!==2||top.length!==1||bottom.length!==1) throw Error("unexpected panels");
  if(top[0].lengthMode!=="fill"||bottom[0].lengthMode!=="fit"||bottom[0].alignment!=="center") throw Error("unexpected geometry");
  for(const name of ["kickoff","appmenu","panelspacer","systemtray","digitalclock"])
    if(!types(top[0]).includes("org.kde.plasma."+name)) throw Error("missing top "+name);
  for(const name of ["icontasks","trash"])
    if(!types(bottom[0]).includes("org.kde.plasma."+name)) throw Error("missing dock "+name);
  print("SIGNATURE_REAL_READBACK=pass");
})();
""")
assert "SIGNATURE_REAL_READBACK=pass" in out, "Missing real Plasma readback marker"
print("SIGNATURE_RUNTIME=pass",flush=True)

# Diagnostic only. The GUI authorization blocker must not be bypassed in QA.
# Do not launch the installer or attempt an authenticated operation.
print("QA_INSTALLER_AUTH_DIAGNOSTICS_BEGIN", flush=True)
for args in (["id"], ["sudo", "-n", "-l"],
             ["rpm", "-q", "anaconda", "polkit", "sudo"],
             ["stat", "-c", "%A %U:%G %n", "/usr/bin/lumen-install"]):
    try:
        p = subprocess.run(args, text=True, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, timeout=15)
        print("QA_AUTH_COMMAND=" + " ".join(args), flush=True)
        print(p.stdout[-8000:], flush=True)
        print("QA_AUTH_RC=" + str(p.returncode), flush=True)
    except (OSError, subprocess.TimeoutExpired) as e:
        print("QA_AUTH_DIAGNOSTIC_UNAVAILABLE=" + str(e), flush=True)
print("QA_INSTALLER_AUTH_DIAGNOSTICS_END; not an interactive installer pass", flush=True)
