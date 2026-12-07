#!/usr/bin/env python3
"""Validate the real installed AV management interface and offline Live behavior."""
import os, pathlib, subprocess, tempfile
def run(args,env=None,timeout=35):
    p=subprocess.run(args,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout)
    print("RC",p.returncode,args,p.stdout[-3000:],flush=True)
    return p
def check(cond,name):
    if not cond: raise AssertionError(name)
    print("PASS",name,flush=True)
check(pathlib.Path("/usr/bin/lumen-av").is_file(),"management CLI installed")
config=pathlib.Path("/etc/freshclam.conf").read_text().splitlines()
for entry in ("DatabaseDirectory /var/lib/clamav","DatabaseMirror database.clamav.net","DatabaseOwner clamupdate","TestDatabases yes","MaxAttempts 1"):
    check(entry in config,"configuration "+entry)
timer=run(["systemctl","cat","lumen-av-update.timer"])
check(timer.returncode==0 and "ConditionKernelCommandLine=!rd.live.image" in timer.stdout,"Live timer guard")
check("OnCalendar=*-*-* 00,06,12,18:00:00" in timer.stdout and "Persistent=true" in timer.stdout,"periodic schedule")
unit=run(["systemctl","cat","lumen-av-update.service"])
check(unit.returncode==0 and "User=clamupdate" in unit.stdout and "NoNewPrivileges=yes" in unit.stdout and "ProtectSystem=strict" in unit.stdout,"unprivileged hardened updater")
check("ExecStart=/usr/bin/freshclam --config-file=/etc/freshclam.conf --stdout" in unit.stdout,"official updater command")
for name in ("lumen-av-update.timer","lumen-av-update.service"):
    p=run(["systemctl","show","-p","ActiveState","--value",name])
    check(p.returncode==0 and p.stdout.strip()=="inactive",name+" inactive in offline Live")
p=run(["/usr/bin/lumen-av","status"])
check(p.returncode==2 and "indisponiveis" in p.stdout,"offline missing DB visibly unavailable")
# Intercept authorization only for dispatch test. No real update, sudo or network.
with tempfile.TemporaryDirectory(prefix="lumen-managed-av-") as td:
    root=pathlib.Path(td); marker=root/"events"; stub=root/"systemctl"
    stub.write_text('#!/bin/sh\nprintf "%s\\n" "$*" > "$QA_MARKER"\nexit "$QA_RC"\n')
    stub.chmod(0o755)
    env=dict(os.environ,PATH=str(root)+":"+os.environ["PATH"],QA_MARKER=str(marker),QA_RC="0")
    p=run(["/usr/bin/lumen-av","update"],env)
    check(p.returncode==0 and marker.read_text().strip()=="--no-block start lumen-av-update.service","explicit update request dispatch")
    env["QA_RC"]="1"
    check(run(["/usr/bin/lumen-av","update"],env).returncode==1,"authorization failure propagated")
    check(run(["/usr/bin/lumen-av","invalid"],env).returncode==2,"invalid argument rejected")
print("MANAGED_AV_TESTS=pass",flush=True)
