#!/bin/bash
set -euo pipefail
[[ $# == 1 ]]
root=$(realpath "$1")
here=$(dirname "$(realpath "$0")")/../features/compatibility
test "$root" != /
test -f "$root/overlay/usr/bin/lumen-compat"
install -m 0755 "$here/lumen-apps" "$root/overlay/usr/bin/lumen-apps"
bash -n "$root/overlay/usr/bin/lumen-apps"
echo 'COMPAT_CENTER_SOURCE=prepared'
