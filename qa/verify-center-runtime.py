#!/usr/bin/env python3
"""Installed QA user: native Wayland window and real read-only backend dispatch."""
import os,pathlib,stat,subprocess,tempfile
assert os.getuid()!=0 and os.environ.get("USER")=="lumenqa"
assert pathlib.Path("/etc/lumen-qa/session-fixture-ready").is_file()
assert "rd.live.image" not in pathlib.Path("/proc/cmdline").read_text().split()
runtime=pathlib.Path(os.environ["XDG_RUNTIME_DIR"])
sockets=sorted(p.name for p in runtime.glob("wayland-*") if stat.S_ISSOCK(p.stat().st_mode))
assert len(sockets)==1,sockets
env=dict(os.environ,QT_QPA_PLATFORM="wayland",WAYLAND_DISPLAY=sockets[0])
binary="/usr/bin/lumen-center-ui"
assert os.access(binary,os.X_OK)
desktop=pathlib.Path("/usr/share/applications/lumen-center.desktop")
assert "Exec=/usr/bin/lumen-center-ui" in desktop.read_text().splitlines()
p=subprocess.run([binary,"--wayland-test"],env=env,text=True,capture_output=True,timeout=45)
print(p.stdout,p.stderr,flush=True)
assert p.returncode==0 and "LUMEN_CENTER_WAYLAND_WINDOW=pass" in p.stderr+p.stdout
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
