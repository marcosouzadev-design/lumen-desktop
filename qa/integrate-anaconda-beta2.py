#!/usr/bin/env python3
"""Build-time-only integration of the exact R3-validated Anaconda patch."""
import hashlib
import importlib.util
import json
import os
import pathlib
import subprocess
import sys

here = pathlib.Path(__file__).resolve().parent
assert here == pathlib.Path("/tmp/lumen-live")
assert os.geteuid() == 0
assert not pathlib.Path("/run/ostree-booted").exists()
assert "rd.live.image" not in pathlib.Path("/proc/cmdline").read_text().split()
spec = importlib.util.spec_from_file_location("patch_helpers", here / "apply-anaconda-upstream-qa.py")
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)
patch = json.loads((here / "anaconda-composefs-upstream.json").read_text())
root = helper.installed_root()
changes = helper.prepare(root, patch)
# All source hunks have matched and compiled before any write.
manifest = []
for path, source in sorted(changes.items()):
    path.write_text(source)
    subprocess.run([sys.executable, "-m", "py_compile", str(path)], check=True)
    manifest.append(hashlib.sha256(path.read_bytes()).hexdigest() + "  " + str(path))
dest = pathlib.Path("/usr/share/lumen-installer")
dest.mkdir(mode=0o755, exist_ok=False)
(dest / "patched-modules.sha256").write_text("\n".join(manifest) + "\n")
(dest / "qualification.txt").write_text(
    "R3=48113531953\nUpstream=" + patch["upstream"] +
    "\nScope=engineering; tested automatic unencrypted Btrfs layout only\n")
subprocess.run(["sha256sum", "-c", str(dest / "patched-modules.sha256")], check=True)
print("LUMEN_INSTALLER_BUILD_PATCH=pass")
