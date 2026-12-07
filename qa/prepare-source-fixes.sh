#!/usr/bin/env bash
# Prepare only a separate extracted source tree. No image build or installation.
set -euo pipefail
root=$(realpath "$1")
test -f "$root/Containerfile"
test -f "$root/Containerfile.live"
test -f "$root/live/prepare.sh"
guard="$root/overlay/etc/systemd/system/mcelog.service.d"
install -d -m 0755 "$guard"
printf '[Service]\nExecCondition=/usr/sbin/mcelog --is-cpu-supported\n' > "$guard/90-lumen-cpu-support.conf"
install -d -m 0755 "$root/live/systemd"
printf '[Unit]\nConditionKernelCommandLine=!rd.live.image\n' > "$root/live/systemd/90-lumen-live.conf"
# Add Live-only guard to Live composition, not installed payload.
grep -q '^COPY live/ /tmp/lumen-live/$' "$root/Containerfile.live"
grep -q '^RUN /bin/bash /tmp/lumen-live/prepare.sh && rm -rf /tmp/lumen-live$' "$root/Containerfile.live"
python3 - "$root/Containerfile.live" <<'PY'
import pathlib, sys
p=pathlib.Path(sys.argv[1])
s=p.read_text()
old="RUN /bin/bash /tmp/lumen-live/prepare.sh && rm -rf /tmp/lumen-live"
new="RUN /bin/bash /tmp/lumen-live/prepare.sh && install -D -m 0644 /tmp/lumen-live/systemd/90-lumen-live.conf /etc/systemd/system/bootloader-update.service.d/90-lumen-live.conf && rm -rf /tmp/lumen-live"
assert s.count(old)==1
p.write_text(s.replace(old,new))
PY
test ! -e "$root/overlay/etc/systemd/system/bootloader-update.service.d/90-lumen-live.conf"
grep -Fx 'ExecCondition=/usr/sbin/mcelog --is-cpu-supported' "$guard/90-lumen-cpu-support.conf"
grep -Fx 'ConditionKernelCommandLine=!rd.live.image' "$root/live/systemd/90-lumen-live.conf"
echo 'Source integration prepared only; SELinux composition hardlinks and installed RAS still require build and QA.'
