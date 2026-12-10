#!/bin/bash
set -euo pipefail
[[ $# == 1 ]]
root=$(realpath "$1")
here=$(dirname "$(realpath "$0")")/../features/maintenance
test "$root" != /
test -f "$root/Containerfile"
install -D -m 0644 "$here/lumen-deferred-mandb.timer" "$root/overlay/usr/lib/systemd/system/lumen-deferred-mandb.timer"
install -D -m 0644 "$here/00-lumen-maintenance.preset" "$root/overlay/usr/lib/systemd/system-preset/00-lumen-maintenance.preset"
install -m 0644 "$here/install-deferred-mandb.py" "$root/install-deferred-mandb.py"
python3 - "$root/Containerfile" <<'PY'
import pathlib, sys
p=pathlib.Path(sys.argv[1])
s=p.read_text()
assert "bootc container lint" in s
assert "install-deferred-mandb.py" not in s
p.write_text(s+"\nCOPY install-deferred-mandb.py /tmp/lumen-deferred-mandb.py\nRUN python3 /tmp/lumen-deferred-mandb.py && rm /tmp/lumen-deferred-mandb.py && bootc container lint\n")
PY
echo LUMEN_MANDB_PRODUCT_SOURCE=prepared
