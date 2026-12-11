#!/usr/bin/env python3
"""Run center dispatch against controlled backends. No real system operations."""
import os, pathlib, subprocess, tempfile, sys
app = pathlib.Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as td:
    root = pathlib.Path(td)
    bin = root / "bin"
    bin.mkdir()
    events = root / "events"
    def stub(name, text):
        p = bin / name
        p.write_text("#!/bin/sh\n" + text + "\n")
        p.chmod(0o755)
    stub("kdialog", """case "$1" in
--menu) printf '%s\\n' "$CHOICE";;
--title) printf 'report\\n' >> "$EVENTS"; cat "$4" >> "$EVENTS";;
--warningyesno) exit 1;;
esac""")
    stub("systemsettings", 'echo settings >> "$EVENTS"')
    stub("systemctl", 'case "$1" in --failed) echo "failed fixture";; *) echo "service listing";; esac')
    stub("nmcli", 'test "$*" = "-f DEVICE,TYPE,STATE,CONNECTION device status" && echo "network fixture"')
    stub("timedatectl", 'test "$*" = "status" && echo "time fixture"')
    stub("loginctl", 'test "$*" = "list-sessions --no-pager" && echo "users fixture"')
    stub("lpstat", 'test "$*" = "-t" && echo "printers fixture"')
    stub("lsblk", 'test "$*" = "-o NAME,SIZE,TYPE,FSTYPE,RO,RM,MOUNTPOINTS" && echo "storage fixture"')
    stub("free", 'test "$*" = "-h" && echo "memory fixture"')
    stub("pkexec", 'echo forbidden >> "$EVENTS"; exit 99')
    stub("partitionmanager", 'echo forbidden >> "$EVENTS"; exit 99')
    stub("bootc", 'echo "bootc status fixture"; exit 7')
    stub("lumen-diagnostics", 'echo "security fixture"')
    stub("sudo", 'echo forbidden >> "$EVENTS"; exit 99')
    for choice, expected in [("settings","settings"),("services","service listing"),("updates","Código de retorno: 7"),("security","security fixture"),("network","network fixture"),("datetime","time fixture"),("users","users fixture"),("printers","printers fixture"),("storage","storage fixture"),("memory","memory fixture"),("failed","failed fixture"),("disks",""),("","")]:
        events.unlink(missing_ok=True)
        result = subprocess.run([str(app)],env=dict(os.environ,PATH=str(bin)+":"+os.environ["PATH"],CHOICE=choice,EVENTS=str(events)),capture_output=True,text=True,timeout=10)
        assert result.returncode == 0 or (choice=="disks" and result.returncode==1), result.stderr
        output = events.read_text() if events.exists() else ""
        assert expected in output and "forbidden" not in output, (choice, output)
        if not choice or choice=="disks": assert not output
        if choice in {"network","datetime","users","printers","storage","memory","failed"}:
            assert "Código de retorno: 0" in output, (choice,output)
    # Native front-end delegates through a fixed action interface.
    for action,expected in [("settings","settings"),("memory","memory fixture"),("updates","Código de retorno: 7"),("disks","")]:
        events.unlink(missing_ok=True)
        p=subprocess.run([str(app),"--action",action],env=dict(os.environ,PATH=str(bin)+":"+os.environ["PATH"],CHOICE="invalid",EVENTS=str(events)),capture_output=True,text=True,timeout=10)
        assert p.returncode==0 or (action=="disks" and p.returncode==1),p.stderr
        output=events.read_text() if events.exists() else ""
        assert expected in output and "forbidden" not in output
        if action=="disks": assert not output
    for args in [("--action","sudo"),("--action","settings;sudo"),("--action",),("--action","settings","extra")]:
        events.unlink(missing_ok=True)
        p=subprocess.run([str(app),*args],env=dict(os.environ,PATH=str(bin)+":"+os.environ["PATH"],CHOICE="settings",EVENTS=str(events)),capture_output=True,text=True,timeout=10)
        assert p.returncode==2 and not events.exists(),args
print("LUMEN_CENTER_MOCK=pass (21 scenarios)")
