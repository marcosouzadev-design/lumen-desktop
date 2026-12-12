#!/bin/bash
# Next integrated candidate only: install a user-mode local backup tool.
set -euo pipefail
[[ $# == 1 ]]
root=$(realpath "$1")
here=$(dirname "$(realpath "$0")")/../features/backup
test "$root" != /
test -f "$root/Containerfile"
test -x "$root/overlay/usr/bin/lumen-center"
grep -Fx restic "$root/build/packages.txt"
install -D -m 0755 "$here/launch-backup.sh" "$root/overlay/usr/bin/lumen-backup"
install -D -m 0644 "$here/lumen-backup" "$root/overlay/usr/libexec/lumen/lumen-backup.py"
python3 - "$root" <<'PY'
import pathlib,sys
root=pathlib.Path(sys.argv[1])
p=root/"overlay/usr/bin/lumen-center"
s=p.read_text()
old="    backup) kdialog --msgbox 'Restic está disponível no terminal. Backup gráfico ainda não implementado. Mantenha cópia externa e teste a restauração.';;"
assert s.count(old)==1
p.write_text(s.replace(old,"    backup) launch lumen-backup;;",1))
compile((root/"overlay/usr/libexec/lumen/lumen-backup.py").read_text(),"lumen-backup.py","exec")
PY
bash -n "$root/overlay/usr/bin/lumen-center"
bash -n "$root/overlay/usr/bin/lumen-backup"
echo LUMEN_BACKUP_SOURCE=prepared
