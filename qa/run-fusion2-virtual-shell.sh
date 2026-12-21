#!/bin/bash
# Disposable unprivileged QA session; not a real login or performance benchmark.
set -Eeuo pipefail
export LC_ALL=C
kwin= shell= logdir=
stage=entry
cleanup() {
    rc=$?
    trap - EXIT ERR
    set +e
    echo "FUSION2_QA_EXIT stage=$stage rc=$rc"
    if [[ -n "$shell" ]]; then kill "$shell" 2>/dev/null; fi
    if [[ -n "$kwin" ]]; then kill "$kwin" 2>/dev/null; fi
    if [[ -n "$logdir" ]]; then
        for log in "$logdir"/*.log; do
            if [[ -f "$log" ]]; then echo "=== $log ==="; tail -100 "$log"; fi
        done
    fi
    exit "$rc"
}
trap cleanup EXIT
trap 'echo "FUSION2_QA_ERROR stage=$stage line=$LINENO command=$BASH_COMMAND" >&2' ERR
echo "FUSION2_QA_ENTER uid=$(id -u) user=$(id -un) home=$HOME"
[[ "$(id -u)" != 0 && "$(id -un)" == fusionqa ]]
stage=account
home=$(getent passwd fusionqa | cut -d: -f6)
[[ "$home" == /home/fusionqa || "$home" == /var/home/fusionqa ]]
[[ "$(realpath "$HOME")" == "$(realpath "$home")" && -d "$home" && -w "$home" ]]
export HOME="$home"
logdir=$(mktemp -d "$HOME/fusionqa-logs.XXXXXX")
stage=dbus
[[ -n "${DBUS_SESSION_BUS_ADDRESS:-}" ]]
# Verify bus access before compositor startup; do not use a host session.
dbus-send --session --print-reply --dest=org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus.ListNames >"$logdir/dbus.log" 2>&1
echo FUSION2_QA_DBUS_SESSION=pass
stage=runtime
export XDG_RUNTIME_DIR
XDG_RUNTIME_DIR=$(mktemp -d "$HOME/fusionqa-runtime.XXXXXX")
chmod 0700 "$XDG_RUNTIME_DIR"
export XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=KDE KDE_FULL_SESSION=true
export LIBGL_ALWAYS_SOFTWARE=1
# startplasma prepends this writable defaults directory (KLookAndFeelManager
# writes its theme selections there). A raw kwin/plasmashell session must do
# the same, otherwise kreadconfig6 sees /etc/xdg defaults after applying a theme.
export XDG_CONFIG_HOME="$HOME/.config"
mkdir -p "$XDG_CONFIG_HOME/kdedefaults"
export XDG_CONFIG_DIRS="$XDG_CONFIG_HOME/kdedefaults:${XDG_CONFIG_DIRS:-/etc/xdg}"
dbus-update-activation-environment XDG_CONFIG_HOME XDG_CONFIG_DIRS XDG_RUNTIME_DIR XDG_SESSION_TYPE XDG_CURRENT_DESKTOP KDE_FULL_SESSION
echo "FUSION2_QA_CONFIG_DIRS=$XDG_CONFIG_DIRS"
unset QT_QPA_PLATFORM WAYLAND_DISPLAY DISPLAY
stage=kwin_help
command -v kwin_wayland
kwin_wayland --help > "$logdir/kwin-help.log" 2>&1
for option in virtual width height socket output-count; do
    grep -q -- "--$option" "$logdir/kwin-help.log"
done
echo FUSION2_QA_KWIN_OPTIONS=pass
stage=kwin_start
kwin_wayland --virtual --output-count 2 --width 1280 --height 800 --socket wayland-fusionqa >"$logdir/kwin.log" 2>&1 &
kwin=$!
for i in {1..40}; do
    kill -0 "$kwin"
    if [[ -S "$XDG_RUNTIME_DIR/wayland-fusionqa" ]]; then break; fi
    sleep 1
done
test -S "$XDG_RUNTIME_DIR/wayland-fusionqa"
echo FUSION2_QA_WAYLAND_SOCKET=pass
# Client environment only after the compositor owns its socket.
export QT_QPA_PLATFORM=wayland WAYLAND_DISPLAY=wayland-fusionqa
dbus-update-activation-environment WAYLAND_DISPLAY QT_QPA_PLATFORM XDG_RUNTIME_DIR XDG_SESSION_TYPE XDG_CURRENT_DESKTOP KDE_FULL_SESSION XDG_CONFIG_HOME XDG_CONFIG_DIRS
stage=plasma_start
plasmashell >"$logdir/plasma.log" 2>&1 &
shell=$!
stage=layout
for i in {1..25}; do
    kill -0 "$shell"
    kill -0 "$kwin"
    if python3 /qa/test-fusion2-shell.py >"$logdir/layout.log" 2>&1; then break; fi
    sleep 2
done
grep -Eq '^FUSION2_NATIVE_LAYOUT=2:pass' "$logdir/layout.log"
cat "$logdir/layout.log"
stage=dark_default
test "$(kreadconfig6 --file kdeglobals --group General --key ColorScheme)" = LumenFusionDark
stage=native_theme_pair
dark=$(kreadconfig6 --file kdeglobals --group KDE --key DefaultDarkLookAndFeel)
light=$(kreadconfig6 --file kdeglobals --group KDE --key DefaultLightLookAndFeel)
test "$dark" = org.lumen.signature.desktop
test "$light" = org.lumen.fusion2.light.desktop
test "$(kreadconfig6 --file kdeglobals --group KDE --key AutomaticDarkLightLookAndFeel)" = false
plasma-apply-lookandfeel --list | grep -Fx "$dark"
plasma-apply-lookandfeel --list | grep -Fx "$light"
# Same native global-theme packages as the tray toggle; no layout reset.
qdbus=$(command -v qdbus6 || command -v qdbus-qt6 || echo /usr/lib64/qt6/bin/qdbus)
panel_ids() { "$qdbus" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript 'print(panels().map(p=>p.id).sort().join(","));'; }
before=$(panel_ids)
test -n "$before"
for mode in light dark; do
    if [[ "$mode" == light ]]; then pkg=$light; scheme=LumenFusion; icons=LumenFusionLight; style=default
    else pkg=$dark; scheme=LumenFusionDark; icons=LumenFusion; style=breeze-dark; fi
    plasma-apply-lookandfeel --apply "$pkg"
    sleep 3
    actual_pkg=$(kreadconfig6 --file kdeglobals --group KDE --key LookAndFeelPackage)
    actual_scheme=$(kreadconfig6 --file kdeglobals --group General --key ColorScheme)
    actual_icons=$(kreadconfig6 --file kdeglobals --group Icons --key Theme)
    actual_style=$(kreadconfig6 --file plasmarc --group Theme --key name)
    actual_deco=$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme)
    actual_library=$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key library)
    actual_view=$(kreadconfig6 --file kdeglobals --group Colors:View --key BackgroundNormal)
    expected_view=$(kreadconfig6 --file "/usr/share/color-schemes/$scheme.colors" --group Colors:View --key BackgroundNormal)
    actual_panels=$(panel_ids)
    printf 'FUSION2_NATIVE_THEME_READBACK mode=%s package=%s scheme=%s icons=%s plasma=%s deco=%s library=%s view=%s expected_view=%s panels=%s\n' "$mode" "$actual_pkg" "$actual_scheme" "$actual_icons" "$actual_style" "$actual_deco" "$actual_library" "$actual_view" "$expected_view" "$actual_panels"
    test "$actual_pkg" = "$pkg"
    test "$actual_scheme" = "$scheme"
    test "$actual_icons" = "$icons"
    test "$actual_style" = "$style"
    test "$actual_deco" = __aurorae__svg__LumenFusion
    test "$actual_library" = org.kde.kwin.aurorae.v2
    test -n "$expected_view"
    test "$actual_view" = "$expected_view"
    test "$actual_panels" = "$before"
    python3 /qa/test-fusion2-shell.py
done
echo FUSION2_NATIVE_THEME_PAIR=pass
stage=event_reconciliation
/usr/libexec/lumen/ensure-fusion-displays
test "$(panel_ids)" = "$before"
python3 /qa/test-fusion2-shell.py
echo FUSION2_NATIVE_DISPLAY_RECONCILIATION=pass
if [[ -f /usr/share/lumen/fusion2/first-login-repair.js ]]; then
    test "$(kreadconfig6 --file lumen-fusion2rc --group General --key FirstLoginPending)" = false
    echo FUSION2_R4_NATIVE_MARKER_CONSUMED=pass
fi
stage=light_switch
/usr/bin/lumen-fusion-mode light
test "$(kreadconfig6 --file kdeglobals --group General --key ColorScheme)" = LumenFusion
stage=dark_switch
/usr/bin/lumen-fusion-mode dark
test "$(kreadconfig6 --file kdeglobals --group General --key ColorScheme)" = LumenFusionDark
stage=layout_preservation
python3 /qa/test-fusion2-shell.py
# Native fallback regression: QA-only, in the disposable fusionqa session.
# Simulate a stock fallback with the exact packaged template, not a mock panel.
if [[ -f /usr/share/lumen/fusion2/first-login-repair.js ]]; then
    stage=stock_fallback
    fixture=$(cat <<'JS'
(function(){
    for(const p of panels().slice())p.remove();
    loadTemplate("org.kde.plasma.desktop.defaultPanel");
    const ps=panels();
    if(ps.length!==1)throw Error("Expected one stock panel");
    ps[0].location="bottom";ps[0].screen=0;
    for(let i=0;i<screenCount;i++){
        const d=desktopForScreen(i);
        if(!d)throw Error("Missing desktop");
        d.wallpaperPlugin="org.kde.image";
        d.currentConfigGroup=["Wallpaper","org.kde.image","General"];
        d.writeConfig("Image","");
        d.currentConfigGroup=["LumenFusion2"];
        d.writeConfig("PanelProvisioned",false);
    }
    ConfigFile("lumen-fusion2rc","General").writeEntry("FirstLoginPending",true);
    print("QA_R4_STOCK_FALLBACK_FIXTURE=pass");
})();
JS
)
    test "$("$qdbus" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$fixture")" = QA_R4_STOCK_FALLBACK_FIXTURE=pass
    test "$(kreadconfig6 --file lumen-fusion2rc --group General --key FirstLoginPending)" = true
    /usr/libexec/lumen/ensure-fusion-displays
    test "$(kreadconfig6 --file lumen-fusion2rc --group General --key FirstLoginPending)" = false
    python3 /qa/test-fusion2-shell.py
    repaired=$(panel_ids)
    /usr/libexec/lumen/ensure-fusion-displays
    test "$(panel_ids)" = "$repaired"
    python3 /qa/test-fusion2-shell.py
    echo FUSION2_R4_STOCK_FALLBACK_VIRTUAL=pass
fi
echo FUSION2_VIRTUAL_SHELL=pass
