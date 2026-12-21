#!/bin/bash
# User-session event only. No root, no daemon/polling, no theme or GPU changes.
set -euo pipefail
[[ "$(id -u)" != 0 && -r /proc/cmdline ]] || exit 2
config_home="${XDG_CONFIG_HOME:-$HOME/.config}"
pending=$(kreadconfig6 --file lumen-fusion2rc --group General --key FirstLoginPending --default false)
cfg=$(kreadconfig6 --file lumen-fusion2rc --group General --key AutoSecondaryPanels --default false)
# Live continues to use its native layout; the skeleton marker only authorizes
# recovery in a newly created installed account, never in an existing profile.
if [[ "$pending" == true || "$pending" == 1 ]] &&
   [[ -f "$config_home/lumen-fusion2rc" && ! -L "$config_home/lumen-fusion2rc" ]] &&
   ! grep -Fqw rd.live.image /proc/cmdline; then
    script=$(cat /usr/share/lumen/fusion2/first-login-repair.js)
    state="${XDG_STATE_HOME:-$HOME/.local/state}/lumen"
    umask 077
    mkdir -p -- "$state"
    backup=$(mktemp -d "$state/first-login-backup.XXXXXXXX")
    for name in plasma-org.kde.plasma.desktop-appletsrc plasmashellrc lumen-fusion2rc; do
        if [[ -f "$config_home/$name" && ! -L "$config_home/$name" ]]; then
            cp -a -- "$config_home/$name" "$backup/$name"
        fi
    done
else
    [[ "$cfg" == true || "$cfg" == 1 ]] || exit 0
    script=$(cat /usr/share/lumen/fusion2/ensure-displays.js)
fi
qdbus=$(command -v qdbus6 || command -v qdbus-qt6 || true)
if [[ -z "$qdbus" && -x /usr/lib64/qt6/bin/qdbus ]]; then qdbus=/usr/lib64/qt6/bin/qdbus; fi
[[ -n "$qdbus" ]]
# A bounded delay gives KWin/Plasma a chance to finish adding/removing outputs.
sleep 2
for n in 1 2 3; do
    if out=$(timeout 10 "$qdbus" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$script" 2>&1); then
        case "$out" in
            LUMEN_DISPLAYS=ok|LUMEN_DISPLAYS=disabled|LUMEN_DISPLAYS=foreign-theme|LUMEN_FIRST_LOGIN=recovered|LUMEN_FIRST_LOGIN=native-ready|LUMEN_FIRST_LOGIN=preserved|LUMEN_FIRST_LOGIN=not-pending) echo "$out"; exit 0;;
            LUMEN_DISPLAYS=deferred|LUMEN_FIRST_LOGIN=deferred) ;;
            *) printf '%s\n' "$out" >&2; exit 1;;
        esac
    fi
    [[ "$n" == 3 ]] || sleep 2
done
echo 'LUMEN_DISPLAYS=still-deferred; next output event or login will retry'
