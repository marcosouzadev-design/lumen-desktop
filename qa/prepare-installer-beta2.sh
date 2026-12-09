#!/bin/bash
# Stage only the Live builder; never put installer patches in installed payload.
set -euo pipefail
[[ $# == 1 ]]
root=$(realpath "$1")
here=$(dirname "$(realpath "$0")")
test "$root" != /
test -f "$root/live/prepare.sh"
test -f "$root/Containerfile.live"
for name in apply-anaconda-upstream-qa.py anaconda-composefs-upstream.json integrate-anaconda-beta2.py; do
    install -m 0644 "$here/$name" "$root/live/$name"
done
python3 - "$root" <<'PY'
import pathlib, sys
root = pathlib.Path(sys.argv[1])
p = root / "live/prepare.sh"
s = p.read_text()
assert s.count("dnf clean all\n") == 1
p.write_text(s.replace("dnf clean all\n", "python3 /tmp/lumen-live/integrate-anaconda-beta2.py\ndnf clean all\n"))
ks = root / "live/interactive-defaults.ks"
s = ks.read_text()
directives = [x for x in s.splitlines() if x.strip() and not x.startswith("#")]
assert len(directives) == 1 and directives[0].startswith("bootc ")
ks.write_text(s.rstrip() + "\nxconfig --startxonboot\n")
# Adapt the existing exact allowlist test, not remove the safety assertion.
p = root / "tests/test_source.py"
s = p.read_text()
old = "self.assertEqual(len(cmds),1); self.assertTrue(cmds[0].startswith('bootc '));"
new = "self.assertEqual(len(cmds),2); self.assertEqual(cmds[1],'xconfig --startxonboot'); self.assertTrue(cmds[0].startswith('bootc '));"
assert s.count(old) == 1
p.write_text(s.replace(old, new))
assert not (root / "overlay/usr/share/lumen-installer").exists()
assert not (root / "overlay/usr/bin/lumen-install").exists()
PY
echo 'BETA2_INSTALLER_SOURCE=prepared'
