#!/usr/bin/env python3
"""Check staged product files and control flow with simulated dialogs.
No real filesystem outside a temporary fixture, no Restic invocation.
"""
import importlib.util,json,os,pathlib,subprocess,sys,tempfile
from unittest.mock import patch,Mock
root=pathlib.Path(sys.argv[1]).resolve()/"overlay"
launcher=root/"usr/bin/lumen-backup"
backend=root/"usr/libexec/lumen/lumen-backup.py"
assert os.access(launcher,os.X_OK)
assert launcher.read_text().splitlines()==["#!/bin/bash","set -euo pipefail","exec /usr/bin/python3 /usr/libexec/lumen/lumen-backup.py"]
subprocess.run(["bash","-n",str(launcher)],check=True)
spec=importlib.util.spec_from_file_location("lumen_backup",backend)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
assert "    backup) launch lumen-backup;;" in (root/"usr/bin/lumen-center").read_text().splitlines()
with tempfile.TemporaryDirectory() as tmp:
    base=pathlib.Path(tmp);repo=base/"repo";src=base/"source";dest=base/"destination"
    for p in (repo,src,dest):p.mkdir()
    (repo/"config").write_text("mock")
    original=dest/"keep.txt";original.write_text("untouched")
    ident="a"*64
    records=json.dumps([{"id":ident,"time":"2026-12-12","paths":[str(src)]}])
    def scenario(answers,folders,expected,exception=None,uid=1000,cmdline="quiet"):
        log=[]
        def run(p,pwd,args,**kwargs):
            assert p==repo and pwd=="pw"
            log.append(list(args))
            return records if kwargs.get("capture") else None
        orig_read=pathlib.Path.read_text
        def read(p,*a,**k):
            return cmdline if str(p)=="/proc/cmdline" else orig_read(p,*a,**k)
        with patch.object(m.os,"getuid",return_value=uid),patch.object(m.pathlib.Path,"read_text",read),patch.object(m.shutil,"which",return_value="/mock"),patch.object(m,"dialog",side_effect=answers),patch.object(m,"directory",side_effect=folders),patch.object(m,"notify"),patch.object(m,"restic",side_effect=run):
            try:m.main()
            except (m.Cancel,ValueError) as exc:
                assert exception is not None and isinstance(exc,exception),repr(exc)
            else:assert exception is None
        assert [a[0] for a in log]==expected,log
        return log
    scenario([m.Cancel()],[],[],m.Cancel)
    scenario(["init"],[repo],[],ValueError)
    scenario(["backup","pw"],[repo,repo],[],ValueError)
    scenario(["backup","pw",m.Cancel()],[repo,src],[],m.Cancel)
    assert scenario(["backup","pw",""],[repo,src],["backup"])[0]==["backup","--one-file-system","--",str(src)]
    scenario(["check","pw",""],[repo],["check"])
    scenario(["restore","pw","latest"],[repo],["snapshots"],m.Cancel)
    scenario(["restore","pw",ident],[repo,repo],["snapshots"],ValueError)
    scenario(["restore","pw",ident,m.Cancel()],[repo,dest],["snapshots"],m.Cancel)
    assert list(dest.iterdir())==[original]
    log=scenario(["restore","pw",ident,""],[repo,dest],["snapshots","restore"])
    target=pathlib.Path(log[-1][-1])
    assert log[-1][:3]==["restore",ident,"--target"]
    assert target.parent==dest and target.name.startswith("Lumen-restauracao-") and target.is_dir()
    assert original.read_text()=="untouched"
    scenario([],[],[],ValueError,uid=0)
    scenario([],[],[],ValueError,cmdline="quiet rd.live.image")
    (repo/"config").unlink()
    scenario(["init","","pw","different"],[repo],[],ValueError)
    scenario(["init","","pw","pw"],[repo],["init"])
print("QA_BACKUP_STAGED_FLOW=pass (14 scenarios; dialogs mocked)")
