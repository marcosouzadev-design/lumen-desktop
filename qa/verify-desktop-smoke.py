#!/usr/bin/env python3
"""Disposable installed KDE session: search, overview and local compatibility infrastructure.
No third-party downloads, no Windows program execution, no privileged operations.
"""
import os,pathlib,subprocess,time,re,shutil
assert os.getuid()!=0 and os.environ.get("USER")=="lumenqa"
assert pathlib.Path("/etc/lumen-qa/session-fixture-ready").is_file()
assert "rd.live.image" not in pathlib.Path("/proc/cmdline").read_text().split()
def require(args,timeout=25):
    p=subprocess.run(args,text=True,capture_output=True,timeout=timeout)
    print("QA_DESKTOP_COMMAND",args,"RC",p.returncode,p.stdout[-4000:],p.stderr[-2000:],flush=True)
    assert p.returncode==0,args
    return p.stdout.strip()
def bus(*args):
    return require(["busctl","--user",*args])
def effect_active():
    return bool(re.search(r'"overview"',bus("get-property","org.kde.KWin","/Effects","org.kde.kwin.Effects","activeEffects")))
def wait_effect(expected):
    for _ in range(20):
        if effect_active()==expected:return
        time.sleep(0.5)
    raise AssertionError("Overview did not reach expected state: "+str(expected))
# Query only; never select or execute a search result.
bus("call","org.kde.krunner","/App","org.kde.krunner.App","query","s","Lumen Center")
time.sleep(2)
print("QA_DESKTOP_CAPTURE=search",flush=True)
time.sleep(15)
bus("call","org.kde.krunner","/App","org.kde.krunner.App","toggleDisplay")
print("QA_KRUNNER_QUERY_API=pass",flush=True)
time.sleep(2)
# Test the existing KWin shortcut, not force-enable an effect.
assert '"overview"' in bus("get-property","org.kde.KWin","/Effects","org.kde.kwin.Effects","loadedEffects")
assert not effect_active()
try:
    bus("call","org.kde.kglobalaccel","/component/kwin","org.kde.kglobalaccel.Component","invokeShortcut","s","Overview")
    wait_effect(True)
    print("QA_DESKTOP_CAPTURE=overview",flush=True)
    time.sleep(15)
finally:
    if effect_active():
        bus("call","org.kde.kglobalaccel","/component/kwin","org.kde.kglobalaccel.Component","invokeShortcut","s","Overview")
        wait_effect(False)
print("QA_KWIN_OVERVIEW=pass",flush=True)
# Local inventory and actual read-only libvirt session connection. This is NOT
# evidence of Windows boot, Wine/Proton execution or third-party AV compatibility.
for tool in ("flatpak","virt-manager","virsh","swtpm","lumen-apps","lumen-compat","lumen-scan"):
    assert shutil.which(tool),tool
require(["flatpak","--version"])
require(["flatpak","list","--app","--columns=application"])
# The previous test ran directly under the root collector's runuser child.
# Compare contexts and execute the same unprivileged query from the actual
# logged-in user's systemd manager. Do not create/chmod/chown runtime dirs,
# change SELinux, or fall back to qemu:///system.
runtime=pathlib.Path(os.environ["XDG_RUNTIME_DIR"])
assert runtime==pathlib.Path("/run/user")/str(os.getuid())
def diagnostic(args,timeout=15):
    try:
        p=subprocess.run(args,text=True,capture_output=True,timeout=timeout)
        print("QA_LIBVIRT_DIAGNOSTIC",args,"RC",p.returncode,p.stdout[-3000:],p.stderr[-3000:],flush=True)
        return p.returncode
    except (OSError,subprocess.TimeoutExpired) as exc:
        print("QA_LIBVIRT_DIAGNOSTIC_UNAVAILABLE",args,str(exc),flush=True)
        return -1
user_unit=["systemd-run","--user","--wait","--pipe","--collect","--quiet","--"]
diagnostic(["id","-Z"])
diagnostic(["ls","-ldZ",str(runtime),str(runtime/"libvirt")])
diagnostic(["systemctl","--user","show","virtqemud.socket","-p","LoadState","-p","ActiveState"])
assert require(user_unit+["/usr/bin/id","-u"]).splitlines()[-1]==str(os.getuid())
diagnostic(user_unit+["/usr/bin/id","-Z"])
diagnostic(user_unit+["/usr/bin/ls","-ldZ",str(runtime),str(runtime/"libvirt")])
try:
    require(user_unit+["/usr/bin/virsh","--connect","qemu:///session","list","--all"],timeout=60)
except Exception:
    diagnostic(["systemctl","--user","status","virtqemud.socket","virtqemud.service","--no-pager"])
    diagnostic(["journalctl","--user","-b","-u","virtqemud.service","--no-pager","-n","60"])
    diagnostic(user_unit+["/usr/bin/ls","-ldZ",str(runtime),str(runtime/"libvirt")])
    raise
print("QA_LIBVIRT_USER_SESSION=pass",flush=True)
print("QA_COMPAT_LOCAL_INFRASTRUCTURE=pass",flush=True)
print("QA_DESKTOP_SMOKE=pass",flush=True)
