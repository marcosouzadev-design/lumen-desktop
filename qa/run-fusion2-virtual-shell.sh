#!/bin/bash
# Disposable unprivileged QA session; not a real login or performance benchmark.
set -euo pipefail
[[ "$(id -u)" != 0 ]]
[[ "$HOME" == /home/fusionqa ]]
export XDG_RUNTIME_DIR="$HOME/runtime" XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=KDE KDE_FULL_SESSION=true
export QT_QPA_PLATFORM=wayland WAYLAND_DISPLAY=wayland-fusionqa LIBGL_ALWAYS_SOFTWARE=1
mkdir -m 0700 "$XDG_RUNTIME_DIR"
kwin_wayland --help > "$HOME/kwin-help.log"
grep -q -- '--virtual' "$HOME/kwin-help.log"
kwin_wayland --virtual --width 1280 --height 800 --socket "$WAYLAND_DISPLAY" >"$HOME/kwin.log" 2>&1 &
kwin=$!
shell=
cleanup() {
    rc=$?
    trap - EXIT
    if [[ -n "$shell" ]]; then kill "$shell" 2>/dev/null || true; fi
    kill "$kwin" 2>/dev/null || true
    for log in "$HOME"/kwin*.log "$HOME"/plasma.log "$HOME"/layout.log; do
        if [[ -f "$log" ]]; then echo "=== $log ==="; tail -100 "$log"; fi
    done
    exit "$rc"
}
trap cleanup EXIT
for i in {1..40}; do
    kill -0 "$kwin"
    if [[ -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY" ]]; then break; fi
    sleep 1
done
test -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY"
plasmashell >"$HOME/plasma.log" 2>&1 &
shell=$!
for i in {1..40}; do
    kill -0 "$shell"
    if python3 /qa/test-fusion2-shell.py >"$HOME/layout.log" 2>&1; then break; fi
    sleep 2
done
grep -Eq '^FUSION2_NATIVE_LAYOUT=[1-9][0-9]*:pass' "$HOME/layout.log"
test "$(kreadconfig6 --file kdeglobals --group General --key ColorScheme)" = LumenFusionDark
/usr/bin/lumen-fusion-mode light
test "$(kreadconfig6 --file kdeglobals --group General --key ColorScheme)" = LumenFusion
/usr/bin/lumen-fusion-mode dark
test "$(kreadconfig6 --file kdeglobals --group General --key ColorScheme)" = LumenFusionDark
python3 /qa/test-fusion2-shell.py
echo FUSION2_VIRTUAL_SHELL=pass
