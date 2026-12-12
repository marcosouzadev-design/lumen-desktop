#!/usr/bin/env python3
import os,pathlib,subprocess,sys,tempfile
app=pathlib.Path(sys.argv[1]).resolve()/"overlay/usr/bin/lumen-center"
with tempfile.TemporaryDirectory() as td:
    root=pathlib.Path(td); marker=root/"event"
    for name,body in {"grep":'exit "$LIVE_RC"', "id":'echo "$UID_FIXTURE"', "kdialog":'exit 0', "virt-manager":'printf "%s\\n" "$@" > "$MARKER"', "sudo":'exit 99',"pkexec":'exit 99'}.items():
        p=root/name;p.write_text("#!/bin/sh\n"+body+"\n");p.chmod(0o755)
    for live,uid,expected in [("1","1000",0),("0","1000",1),("1","0",2)]:
        marker.unlink(missing_ok=True)
        e=dict(os.environ,PATH=td+":"+os.environ["PATH"],LIVE_RC=live,UID_FIXTURE=uid,MARKER=str(marker))
        result=subprocess.run([str(app),"--action","vm"],env=e,timeout=10,capture_output=True)
        assert result.returncode==expected,result.stderr
        if expected==0:assert marker.read_text().splitlines()==["--connect","qemu:///session"]
        else:assert not marker.exists()
print("QA_VM_CENTER_DISPATCH=pass (3 scenarios)")
