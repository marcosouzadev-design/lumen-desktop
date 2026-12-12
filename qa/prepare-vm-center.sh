#!/bin/bash
set -euo pipefail
[[ $# == 1 ]]
root=$(realpath "$1")
test "$root" != /
test -f "$root/Containerfile"
python3 - "$root" <<'PY'
import pathlib,sys
p=pathlib.Path(sys.argv[1])/"overlay/usr/bin/lumen-center"
s=p.read_text()
old="    vm) launch virt-manager;;"
new="""    vm)
        if grep -qw rd.live.image /proc/cmdline; then
            kdialog --error 'Configure máquinas virtuais após instalar o Lumen.'
            exit 1
        fi
        if [[ $(id -u) -eq 0 ]]; then
            kdialog --error 'Abra a ferramenta como usuário comum.'
            exit 2
        fi
        launch virt-manager --connect qemu:///session;;"""
assert s.count(old)==1
p.write_text(s.replace(old,new,1))
PY
bash -n "$root/overlay/usr/bin/lumen-center"
echo LUMEN_VM_CENTER_SOURCE=prepared
