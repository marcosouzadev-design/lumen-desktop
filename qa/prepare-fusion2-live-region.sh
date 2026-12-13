#!/bin/bash
# Apply only to a disposable extracted Live root, before final SELinux relabel.
# Not installed-system defaults. Do not run on an active system.
set -euo pipefail
[[ $# == 1 ]]
root=$(realpath "$1")
[[ "$root" != / && -f "$root/usr/lib/systemd/systemd" && -f "$root/usr/share/lumen/fusion2/live-kxkbrc" ]]
test -f "$root/usr/share/zoneinfo/America/Sao_Paulo"
test -d "$root/etc" && test ! -L "$root/etc"
test -d "$root/etc/xdg" && test ! -L "$root/etc/xdg"
# Ensure actual image includes XKB model/layout, not just a declared config.
rules=
for p in "$root/usr/share/X11/xkb/rules/evdev.lst" "$root/usr/share/xkeyboard-config-2/rules/evdev.lst"; do
  if [[ -r "$p" ]]; then rules="$p"; break; fi
done
test -n "$rules"
grep -Eq '^[[:space:]]*abnt2[[:space:]]' "$rules"
grep -Eq '^[[:space:]]*br[[:space:]]' "$rules"
# Replace path entries rather than editing potentially shared inodes.
tmp=$(mktemp "$root/etc/xdg/.lumen-kxkb.XXXXXX")
install -m 0644 "$root/usr/share/lumen/fusion2/live-kxkbrc" "$tmp"
mv -Tf "$tmp" "$root/etc/xdg/kxkbrc"
ln -sfnT ../usr/share/zoneinfo/America/Sao_Paulo "$root/etc/localtime"
[[ "$(readlink "$root/etc/localtime")" == ../usr/share/zoneinfo/America/Sao_Paulo ]]
cmp "$root/etc/xdg/kxkbrc" "$root/usr/share/lumen/fusion2/live-kxkbrc"
echo FUSION2_LIVE_REGION=prepared
