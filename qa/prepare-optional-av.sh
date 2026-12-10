#!/bin/bash
# Beta6+ only: stage an AV-free base after the historical integrated source gates.
set -euo pipefail
[[ $# == 1 ]]
root=$(realpath "$1")
here=$(dirname "$(realpath "$0")")/../features/optional-av
[[ "$root" != / && -f "$root/Containerfile" && -f "$root/build/packages.txt" ]]
python3 - "$root" <<'PY'
import pathlib, sys
root=pathlib.Path(sys.argv[1])
p=root/"build/packages.txt"
packages=p.read_text().splitlines()
assert packages.count("clamav")==packages.count("clamav-freshclam")==1
p.write_text("\n".join(x for x in packages if x not in ("clamav","clamav-freshclam"))+"\n")
p=root/"Containerfile"
s=p.read_text()
block="\nCOPY lumen-freshclam.conf /tmp/lumen-freshclam.conf\nCOPY setup-av.sh /tmp/lumen-setup-av.sh\nRUN bash /tmp/lumen-setup-av.sh && rm /tmp/lumen-setup-av.sh /tmp/lumen-freshclam.conf && bootc container lint\n"
assert s.count(block)==1
p.write_text(s.replace(block,"\n",1))
for name in ("lumen-freshclam.conf","setup-av.sh","overlay/usr/lib/systemd/system/lumen-av-update.service","overlay/usr/lib/systemd/system/lumen-av-update.timer","overlay/usr/lib/tmpfiles.d/lumen-clamav.conf"):
    (root/name).unlink()
p=root/"overlay/usr/bin/lumen-scan"
s=p.read_text()
anchor="exec clamscan "
assert s.count(anchor)==1
p.write_text(s.replace(anchor,"if ! command -v clamscan >/dev/null; then echo 'Antivírus complementar não instalado; análise indisponível.' >&2; exit 2; fi\n"+anchor,1))
p=root/"overlay/usr/bin/lumen-center"
s=p.read_text()
a=s.index("    av)\n")
b=s.index("    vm) launch virt-manager;;",a)
s=s[:a]+"""    av)
        action=$(kdialog --menu 'Lumen Security | Antivírus complementar' status 'Consultar scanner disponível' guide 'Informações de instalação opcional' || true)
        case "$action" in
            status) report 'Estado do antivírus complementar' lumen-av status;;
            guide) kdialog --title 'Antivírus complementar' --textbox /usr/share/lumen/optional-av.txt 780 480 || true;;
        esac;;
"""+s[b:]
p.write_text(s)
p=root/"overlay/usr/bin/lumen-diagnostics"
s=p.read_text()
old="check 'ClamAV' clamscan --version"
assert s.count(old)==1
p.write_text(s.replace(old,"check 'Antivírus complementar' lumen-av status"))
PY
install -m 0755 "$here/lumen-av" "$root/overlay/usr/bin/lumen-av"
install -D -m 0644 "$here/optional-av.txt" "$root/overlay/usr/share/lumen/optional-av.txt"
bash -n "$root/overlay/usr/bin/lumen-av"
bash -n "$root/overlay/usr/bin/lumen-center"
bash -n "$root/overlay/usr/bin/lumen-scan"
echo LUMEN_OPTIONAL_AV_SOURCE=prepared
