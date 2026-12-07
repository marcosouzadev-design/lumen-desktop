#!/bin/bash
set -euo pipefail
[[ $# == 1 ]]
root=$(realpath "$1")
here=$(dirname "$(realpath "$0")")/../features/av-017
test -f "$root/Containerfile"
install -D -m 0755 "$here/lumen-av" "$root/overlay/usr/bin/lumen-av"
install -D -m 0644 "$here/lumen-av-update.service" "$root/overlay/usr/lib/systemd/system/lumen-av-update.service"
install -D -m 0644 "$here/lumen-av-update.timer" "$root/overlay/usr/lib/systemd/system/lumen-av-update.timer"
install -m 0644 "$here/freshclam.conf" "$root/lumen-freshclam.conf"
install -m 0755 "$here/setup-av.sh" "$root/setup-av.sh"
python3 - "$root" <<'PY'
import pathlib, sys, re
root=pathlib.Path(sys.argv[1])
p=root/"overlay/usr/bin/lumen-center"
s=p.read_text()
old=" av) sudo freshclam; read -rp 'Enter para sair';;"
assert s.count(old)==1, "unexpected original Lumen Center AV branch"
s=s.replace(old, """ av)
   action=$(kdialog --menu 'Lumen Antivirus' status 'Consultar bases e atualizacoes' update 'Solicitar atualizacao oficial' || true)
   case "$action" in
     status) result=$(lumen-av status 2>&1 || true); kdialog --msgbox "$result";;
     update) if kdialog --yesno 'Solicitar download das assinaturas oficiais? Pode exigir autorizacao.'; then
               if lumen-av update; then
                 kdialog --msgbox 'Atualizacao solicitada. Consulte o estado para confirmar a conclusao.'
               else
                 kdialog --error 'Nao foi possivel solicitar a atualizacao.'
               fi
             fi;;
   esac;;""")
p.write_text(s)
p=root/"Containerfile"
s=p.read_text()
assert "bootc container lint" in s
s += "\nCOPY lumen-freshclam.conf /tmp/lumen-freshclam.conf\nCOPY setup-av.sh /tmp/lumen-setup-av.sh\nRUN bash /tmp/lumen-setup-av.sh && rm /tmp/lumen-setup-av.sh /tmp/lumen-freshclam.conf && bootc container lint\n"
p.write_text(s)
PY
bash -n "$root/overlay/usr/bin/lumen-av"
bash -n "$root/overlay/usr/bin/lumen-center"
bash -n "$root/setup-av.sh"
grep -Fx 'ConditionKernelCommandLine=!rd.live.image' "$root/overlay/usr/lib/systemd/system/lumen-av-update.timer"
