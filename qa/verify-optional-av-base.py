#!/usr/bin/env python3
"""Prove the clean base has no bundled scanner and fails closed, not that it detects malware."""
import pathlib, shutil, subprocess, tempfile
assert not shutil.which("clamscan") and not shutil.which("freshclam")
pkgs=subprocess.check_output(["rpm","-qa","--qf","%{NAME}\n"],text=True).splitlines()
assert not any(x=="clamav" or x.startswith("clamav-") for x in pkgs)
for name in ("lumen-av-update.service","lumen-av-update.timer"):
    p=subprocess.run(["systemctl","show",name,"-p","LoadState","--value"],capture_output=True,text=True)
    assert p.stdout.strip()=="not-found", (name,p.stdout,p.stderr)
assert not pathlib.Path("/usr/lib/tmpfiles.d/lumen-clamav.conf").exists()
p=subprocess.run(["lumen-av","status"],capture_output=True,text=True)
assert p.returncode==2 and "não instalado" in p.stdout
with tempfile.TemporaryDirectory() as td:
    file=pathlib.Path(td)/"fixture.exe"
    file.write_text("Harmless test fixture\n")
    p=subprocess.run(["lumen-scan",str(file)],capture_output=True,text=True)
    assert p.returncode==2 and "não instalado" in p.stderr
print("LUMEN_OPTIONAL_AV_RUNTIME=pass")
