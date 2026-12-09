#!/bin/bash
set -euo pipefail
[[ $# == 1 ]]
root=$(realpath "$1")
here=$(dirname "$(realpath "$0")")/../features/onboarding
test "$root" != /
test -f "$root/Containerfile"
test -x "$root/overlay/usr/bin/lumen-layout"
install -D -m 0644 "$here/intro-customization.desktop" "$root/overlay/usr/share/plasma/plasma-welcome/intro-customization.desktop"
install -D -m 0644 "$here/lumen-mark.svg" "$root/overlay/usr/share/lumen/branding/lumen-mark.svg"
echo 'LUMEN_ONBOARDING_SOURCE=prepared'
