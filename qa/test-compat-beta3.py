#!/usr/bin/env python3
import os,pathlib,subprocess,tempfile,sys
app=pathlib.Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as td:
    root=pathlib.Path(td); bin=root/"bin"; bin.mkdir(); log=root/"events"
    def stub(name,body):
        p=bin/name; p.write_text("#!/bin/sh\n"+body+"\n");p.chmod(0o755)
    stub("kdialog", """case "$1" in
--menu) echo "$CHOICE";;
--yesno) exit "$CONFIRM";;
--getopenfilename) echo "$SELECTED";;
esac""")
    stub("flatpak", """echo "flatpak:$*" >> "$EVENTS"
if [ "$1" = info ]; then exit "$INSTALLED"; fi""")
    stub("lumen-compat",'printf "open:%s\\n" "$1" >> "$EVENTS"')
    stub("lumen-scan",'printf "scan:%s\\n" "$1" >> "$EVENTS"; exit "$SCAN_RC"')
    stub("sudo",'echo forbidden >> "$EVENTS"; exit 99')
    cases=[
      ("bottles","0","0",["flatpak:info com.usebottles.bottles","flatpak:run com.usebottles.bottles"]),
      ("steam","1","0",["flatpak:info com.valvesoftware.Steam","flatpak:remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo","flatpak:install --user flathub com.valvesoftware.Steam"]),
      ("heroic","1","1",["flatpak:info com.heroicgameslauncher.hgl"]),
      ("scan","1","0",["scan:/tmp/example file.exe"]),
      ("open","1","0",["open:/tmp/example file.exe"]),
      ("open","1","1",[]),
      ("","1","0",[])
    ]
    for choice,installed,confirm,expected in cases:
        log.unlink(missing_ok=True)
        p=subprocess.run([str(app)],env=dict(os.environ,PATH=str(bin)+":"+os.environ["PATH"],CHOICE=choice,INSTALLED=installed,CONFIRM=confirm,SCAN_RC="0",SELECTED="/tmp/example file.exe",EVENTS=str(log)),capture_output=True,text=True,timeout=10)
        assert p.returncode==0,p.stderr
        assert (log.read_text().splitlines() if log.exists() else [])==expected,choice
    for rc in (1,2):
        log.unlink(missing_ok=True)
        p=subprocess.run([str(app)],env=dict(os.environ,PATH=str(bin)+":"+os.environ["PATH"],CHOICE="scan",INSTALLED="1",CONFIRM="0",SCAN_RC=str(rc),SELECTED="/tmp/example file.exe",EVENTS=str(log)),capture_output=True,text=True,timeout=10)
        assert p.returncode==rc,p.stderr
        assert log.read_text().splitlines()==["scan:/tmp/example file.exe"]
print("COMPAT_CENTER_MOCK=pass (9 scenarios)")
