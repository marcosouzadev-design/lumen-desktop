#!/bin/bash
# Apply to extracted Beta source only, after prepare-managed-av-017.sh.
set -euo pipefail
[[ $# == 1 ]]
root=$(realpath "$1")
here=$(dirname "$(realpath "$0")")/../features/beta-installed
test "$root" != /
test -f "$root/Containerfile"
test -f "$root/overlay/usr/lib/systemd/system/lumen-av-update.service"
# /var is stateful and may be empty after bootc installation. Provision at boot.
# Verified in installed QA 47967319058; tmpfiles also applies policy labels.
install -D -m 0644 "$here/lumen-clamav.conf" "$root/overlay/usr/lib/tmpfiles.d/lumen-clamav.conf"
grep -Fx 'd /var/lib/clamav 0755 clamupdate clamupdate -' "$root/overlay/usr/lib/tmpfiles.d/lumen-clamav.conf"
# Never change the service's unprivileged account or filesystem protections.
grep -Fx 'User=clamupdate' "$root/overlay/usr/lib/systemd/system/lumen-av-update.service"
grep -Fx 'ProtectSystem=strict' "$root/overlay/usr/lib/systemd/system/lumen-av-update.service"
# Initial Lumen Fusion defaults. Users retain control of their own settings.
install -D -m 0644 "$here/LumenFusion.colors" "$root/overlay/usr/share/color-schemes/LumenFusion.colors"
install -D -m 0644 "$here/LumenFusion.colors" "$root/overlay/etc/xdg/kdeglobals"
install -D -m 0644 "$here/kwinrc" "$root/overlay/etc/xdg/kwinrc"
install -D -m 0644 "$here/plasmarc" "$root/overlay/etc/xdg/plasmarc"
# Set desktop boot default in the image; Anaconda may override in cmdline mode.
# Do not force a target on an existing installed user's machine.
python3 - "$root/Containerfile" <<'PY'
import pathlib, sys
p = pathlib.Path(sys.argv[1])
s = p.read_text()
assert "bootc container lint" in s
assert "systemctl set-default graphical.target" not in s
p.write_text(s + "\nRUN systemctl enable plasmalogin.service && systemctl set-default graphical.target && bootc container lint\n")
PY
echo 'BETA_INSTALLED_SOURCE=prepared; runtime qualification pending'
