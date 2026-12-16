#!/usr/bin/env python3
"""Installed QA user: native Wayland window and real read-only backend dispatch."""
import os,pathlib,stat,subprocess,tempfile,base64,hashlib
assert os.getuid()!=0 and os.environ.get("USER")=="lumenqa"
assert pathlib.Path("/etc/lumen-qa/session-fixture-ready").is_file()
assert "rd.live.image" not in pathlib.Path("/proc/cmdline").read_text().split()
runtime=pathlib.Path(os.environ["XDG_RUNTIME_DIR"])
sockets=sorted(p.name for p in runtime.glob("wayland-*") if stat.S_ISSOCK(p.stat().st_mode))
assert len(sockets)==1,sockets
# Qt may send qInfo to journald in a systemd service instead of the
# captured stderr pipe. Keep the original strict success marker and exit gate.
env=dict(os.environ,QT_QPA_PLATFORM="wayland",WAYLAND_DISPLAY=sockets[0],
         QT_FORCE_STDERR_LOGGING="1",QT_LOGGING_RULES="default.info=true",
         QT_MESSAGE_PATTERN="%{message}")
# Restore only presentation selectors from the actual KDE session, not arbitrary
# environment (PATH, loader configuration, credentials, etc.).
theme_trial=os.environ.get("LUMEN_QA_CENTER_SESSION_THEME")=="1"
if theme_trial:
    keys={"XDG_CURRENT_DESKTOP","XDG_SESSION_DESKTOP","DESKTOP_SESSION",
          "KDE_FULL_SESSION","KDE_SESSION_VERSION","QT_QPA_PLATFORMTHEME",
          "QT_STYLE_OVERRIDE","XDG_CONFIG_HOME","XDG_CONFIG_DIRS","XDG_DATA_HOME","XDG_DATA_DIRS"}
    user_manager=subprocess.run(["systemctl","--user","show-environment"],env=env,
                                text=True,capture_output=True,timeout=10,check=True)
    for line in user_manager.stdout.splitlines():
        key,sep,value=line.partition("=")
        if sep and key in keys: env[key]=value
    pids=subprocess.check_output(["pgrep","-u",str(os.getuid()),"-x","plasmashell"],text=True).split()
    assert len(pids)==1,pids
    for item in pathlib.Path("/proc",pids[0],"environ").read_bytes().split(b"\0"):
        key,sep,value=item.partition(b"=")
        if sep and key.decode("ascii",errors="ignore") in keys:
            env[key.decode("ascii")]=value.decode("utf-8",errors="strict")
    assert "KDE" in env.get("XDG_CURRENT_DESKTOP","").split(":"),"Actual KDE environment not discovered"
    for key in sorted(keys & env.keys()):
        if key not in {"XDG_CONFIG_HOME","XDG_CONFIG_DIRS","XDG_DATA_HOME","XDG_DATA_DIRS"}:
            print("QA_CENTER_SESSION_ENV",key,repr(env[key]),flush=True)
    print("QA_CENTER_SESSION_ENV=pass",flush=True)
print("QA_CENTER_WAYLAND_SOCKET="+sockets[0],flush=True)
print("QA_CENTER_UID="+str(os.getuid()),flush=True)
binary="/usr/bin/lumen-center-ui"
assert os.access(binary,os.X_OK)
desktop=pathlib.Path("/usr/share/applications/lumen-center.desktop")
assert "Exec=/usr/bin/lumen-center-ui" in desktop.read_text().splitlines()
capture=os.environ.get("LUMEN_QA_CENTER_PREVIEW")=="1"
with tempfile.TemporaryDirectory(prefix="lumen-center-preview-") as preview_dir:
    if capture:
        env["LUMEN_QA_PREVIEW_DIR"]=preview_dir
    p=subprocess.run([binary,"--wayland-test"],env=env,text=True,capture_output=True,timeout=45)
    if capture and p.returncode==0:
        preview=pathlib.Path(preview_dir)/"center-wayland.png"
        assert preview.is_file(),"Missing real Wayland preview"
        payload=preview.read_bytes()
        assert 24<len(payload)<=262144 and payload.startswith(b"\x89PNG\r\n\x1a\n"),"Invalid or oversized preview"
        print("QA_CENTER_PNG_SHA256="+hashlib.sha256(payload).hexdigest(),flush=True)
        encoded=base64.b64encode(payload).decode("ascii")
        for start in range(0,len(encoded),120):
            print("QA_CENTER_PNG_PART="+encoded[start:start+120],flush=True)
print("QA_CENTER_WAYLAND_RC="+str(p.returncode),flush=True)
print("QA_CENTER_STDOUT="+repr(p.stdout),flush=True)
print("QA_CENTER_STDERR="+repr(p.stderr),flush=True)
if p.returncode!=0 or "LUMEN_CENTER_WAYLAND_WINDOW=pass" not in p.stderr+p.stdout:
    # Diagnostic only, never substitute offscreen or journal text for the gate.
    for args in (["ldd",binary],
                 ["rpm","-q","qt6-qtbase","qt6-qtbase-gui","qt6-qtwayland"],
                 ["journalctl","--user","-b","--no-pager","-n","40","_EXE="+binary]):
        try:
            d=subprocess.run(args,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=15)
            print("QA_CENTER_DIAGNOSTIC",args,d.returncode,d.stdout[-12000:],flush=True)
        except (OSError,subprocess.TimeoutExpired) as err:
            print("QA_CENTER_DIAGNOSTIC_UNAVAILABLE",str(err),flush=True)
    raise AssertionError("Wayland test failed or missing captured marker; rc="+str(p.returncode))
print("QA_CENTER_WAYLAND_CAPTURE=pass",flush=True)
if theme_trial:
    markers=(p.stdout+"\n"+p.stderr).splitlines()
    style=[x.partition("=")[2].casefold() for x in markers if x.startswith("QA_CENTER_STYLE=")]
    icons=[x.partition("=")[2].casefold() for x in markers if x.startswith("QA_CENTER_ICON_THEME=")]
    assert len(style)==len(icons)==1,(style,icons)
    expected={"breeze","breeze-dark"}
    # Candidate supplies LumenFusion as default; historical ISO gates unchanged.
    if pathlib.Path("/usr/share/icons/LumenFusion/index.theme").is_file():
        expected={"lumenfusion"}
    assert style[0]=="breeze" and icons[0] in expected,(style,icons,expected)
    print("QA_CENTER_SESSION_THEME=pass",flush=True)
with tempfile.TemporaryDirectory(prefix="lumen-center-qa-") as td:
    root=pathlib.Path(td)
    marker=root/"report.txt"
    dialog=root/"kdialog"
    dialog.write_text('#!/bin/sh\n[ "$1" = --title ] && [ "$3" = --textbox ] || exit 2\ncat "$4" > "$QA_REPORT"\n')
    dialog.chmod(0o755)
    e=dict(env,PATH=td+":"+env["PATH"],QA_REPORT=str(marker),LC_ALL="C")
    subprocess.run(["/usr/bin/lumen-center","--action","memory"],env=e,check=True,timeout=15)
    result=marker.read_text()
    assert "Mem:" in result and "Swap:" in result and "Código de retorno: 0" in result,result
print("QA_CENTER_BACKEND_REAL=pass",flush=True)
print("QA_CENTER_RUNTIME=pass",flush=True)
