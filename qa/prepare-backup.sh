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
install -D -m 0755 "$here/lumen-backup" "$root/overlay/usr/bin/lumen-backup"
python3 - "$root" <<'PY'
import pathlib,sys
root=pathlib.Path(sys.argv[1])
p=root/"overlay/usr/bin/lumen-center"
s=p.read_text()
old="    backup) kdialog --msgbox 'Restic está disponível no terminal. Backup gráfico ainda não implementado. Mantenha cópia externa e teste a restauração.';;"
assert s.count(old)==1
p.write_text(s.replace(old,"    backup) launch lumen-backup;;",1))
compile((root/"overlay/usr/bin/lumen-backup").read_text(),"lumen-backup","exec")
PY
bash -n "$root/overlay/usr/bin/lumen-center"
echo LUMEN_BACKUP_SOURCE=prepared
