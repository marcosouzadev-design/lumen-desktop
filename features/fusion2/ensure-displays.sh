#!/bin/bash
# User-session event only. No root, no daemon/polling, no theme or GPU changes.
set -euo pipefail
[[ "$(id -u)" != 0 ]] || exit 2
cfg=$(kreadconfig6 --file lumen-fusion2rc --group General --key AutoSecondaryPanels --default false)
[[ "$cfg" == true || "$cfg" == 1 ]] || exit 0
qdbus=$(command -v qdbus6 || command -v qdbus-qt6 || true)
if [[ -z "$qdbus" && -x /usr/lib64/qt6/bin/qdbus ]]; then qdbus=/usr/lib64/qt6/bin/qdbus; fi
[[ -n "$qdbus" ]]
script=$(cat /usr/share/lumen/fusion2/ensure-displays.js)
# A bounded delay gives KWin/Plasma a chance to finish adding/removing outputs.
sleep 2
for n in 1 2 3; do
    if out=$(timeout 10 "$qdbus" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$script" 2>&1); then
        case "$out" in
            LUMEN_DISPLAYS=ok|LUMEN_DISPLAYS=disabled|LUMEN_DISPLAYS=foreign-theme) echo "$out"; exit 0;;
            LUMEN_DISPLAYS=deferred) ;;
            *) printf '%s\n' "$out" >&2; exit 1;;
        esac
    fi
    [[ "$n" == 3 ]] || sleep 2
done
echo 'LUMEN_DISPLAYS=still-deferred; next output event or login will retry'
