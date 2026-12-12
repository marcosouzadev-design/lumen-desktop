#!/bin/bash
set -euo pipefail
[[ $# == 1 ]]
root=$(realpath "$1")
here=$(dirname "$(realpath "$0")")
[[ "$root" != / && -f "$root/Containerfile" && -f "$root/Containerfile.live" ]]
test -s "$root/overlay/usr/share/lumen/branding/lumen-mark.svg"
install -D -m 0644 "$here/rc61-branding.py" "$root/rc61-branding.py"
# Keep installer keyboard selection available; do not force ABNT2 on every keyboard.
install -d -m 0755 "$root/overlay/etc"
test ! -e "$root/overlay/etc/locale.conf"
printf 'LANG=pt_BR.UTF-8\n' > "$root/overlay/etc/locale.conf"
python3 - "$root" <<'PY'
import pathlib,sys
root=pathlib.Path(sys.argv[1])
p=root/"Containerfile"
s=p.read_text()
assert "bootc container lint" in s and "rc61-branding.py" not in s
p.write_text(s+"\nCOPY rc61-branding.py /tmp/rc61-branding.py\nRUN locale -a | grep -Eix 'pt_BR\\.(utf8|utf-8)' && python3 /tmp/rc61-branding.py && rm /tmp/rc61-branding.py && bootc container lint\n")
PY
echo RC61_SOURCE_PREPARED=pass
