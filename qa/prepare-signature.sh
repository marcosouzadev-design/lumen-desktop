#!/bin/bash
# Feature overlay for the next integrated candidate; run after AV and Beta2 installer preparation.
set -euo pipefail
[[ $# == 1 ]]
root=$(realpath "$1")
here=$(dirname "$(realpath "$0")")/../features/signature
test "$root" != /
test -f "$root/Containerfile"
test -f "$root/overlay/usr/bin/lumen-av"
install -m 0755 "$here/lumen-center" "$root/overlay/usr/bin/lumen-center"
install -m 0755 "$here/lumen-layout" "$root/overlay/usr/bin/lumen-layout"
install -m 0644 "$here/layout.js" "$root/overlay/usr/share/lumen/layout.js"
bash -n "$root/overlay/usr/bin/lumen-center"
bash -n "$root/overlay/usr/bin/lumen-layout"
node --check "$root/overlay/usr/share/lumen/layout.js"
echo 'SIGNATURE_SOURCE=prepared'
