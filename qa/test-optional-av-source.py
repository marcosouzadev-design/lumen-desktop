#!/usr/bin/env python3
import os, pathlib, subprocess, sys, tempfile, shutil
root=pathlib.Path(sys.argv[1])
ov=root/"overlay"
assert not any(x.startswith("clamav") for x in (root/"build/packages.txt").read_text().splitlines())
assert "setup-av.sh" not in (root/"Containerfile").read_text()
assert "lumen-freshclam.conf" not in (root/"Containerfile").read_text()
for name in ("usr/lib/systemd/system/lumen-av-update.service","usr/lib/systemd/system/lumen-av-update.timer","usr/lib/tmpfiles.d/lumen-clamav.conf"):
    assert not (ov/name).exists()
assert "Antivírus complementar" in (ov/"usr/bin/lumen-center").read_text()
assert "lumen-av update" not in (ov/"usr/bin/lumen-center").read_text()
with tempfile.TemporaryDirectory() as td:
    tmp=pathlib.Path(td)
    for cmd in ("bash","realpath","stat"):
        (tmp/cmd).symlink_to(shutil.which(cmd))
    sample=tmp/"clean.exe"
    sample.write_text("test fixture only")
    env=dict(os.environ,PATH=str(tmp))
    def run(name,*args):
        return subprocess.run(["/bin/bash",str(ov/"usr/bin"/name),*map(str,args)],env=env,capture_output=True,text=True)
    assert run("lumen-av","status").returncode==2
    assert "não instalado" in run("lumen-av","status").stdout
    assert run("lumen-av","update").returncode==2
    assert run("lumen-scan",sample).returncode==2
    assert "não instalado" in run("lumen-scan",sample).stderr
    for code in (0,1,2):
        scanner=tmp/"clamscan"
        scanner.write_text("#!/bin/sh\nexit "+str(code)+"\n")
        scanner.chmod(0o755)
        assert run("lumen-scan",sample).returncode==code
    scanner.unlink()
print("LUMEN_OPTIONAL_AV_SOURCE_TEST=pass")
