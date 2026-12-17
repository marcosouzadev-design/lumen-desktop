#!/bin/bash
# RC7 source fixture only: run after historical RC6 source tests, not on a host.
set -euo pipefail
[[ $# == 1 ]]
root=$(realpath "$1")
here=$(dirname "$(realpath "$0")")/../features/fusion2
[[ "$root" != / && -f "$root/Containerfile" && -f "$root/Containerfile.live" ]]
overlay="$root/overlay"
[[ -f "$overlay/etc/xdg/kdeglobals" && -f "$overlay/usr/share/lumen/branding/lumen-mark.svg" ]]
dest="$overlay/usr/share/plasma/look-and-feel/org.lumen.signature.desktop"
[[ -f "$dest/contents/defaults" ]]
install -D -m 0644 "$here/LumenFusionDark.colors" "$overlay/usr/share/color-schemes/LumenFusionDark.colors"
# Native Firefox package defaults; do not modify profiles or enterprise policies.
firefox_pref="$overlay/usr/lib64/firefox/browser/defaults/preferences/zz-lumen-fusion.js"
test ! -e "$firefox_pref"
install -D -m 0644 "$here/firefox-defaults.js" "$firefox_pref"
install -D -m 0755 "$here/lumen-fusion-mode" "$overlay/usr/bin/lumen-fusion-mode"
install -D -m 0644 "$here/lumen-fusion-mode.desktop" "$overlay/usr/share/applications/lumen-fusion-mode.desktop"
install -D -m 0644 "$here/layout.js" "$overlay/usr/share/lumen/layout.js"
install -D -m 0644 "$overlay/usr/share/lumen/branding/lumen-mark.svg" "$overlay/usr/share/icons/hicolor/scalable/apps/lumen-desktop.svg"
install -D -m 0644 "$here/lumen-center.svg" "$overlay/usr/share/icons/hicolor/scalable/apps/lumen-center.svg"
install -D -m 0644 "$here/kcm-about-distrorc" "$overlay/etc/xdg/kcm-about-distrorc"
install -D -m 0755 "$here/fusion2-base-info" "$overlay/usr/libexec/lumen/fusion2-base-info"
# Stage regional defaults as inert assets, to be applied only to disposable Live root.
install -D -m 0644 "$here/live-kxkbrc" "$overlay/usr/share/lumen/fusion2/live-kxkbrc"
printf '%s\n' America/Sao_Paulo > "$overlay/usr/share/lumen/fusion2/live-timezone"
install -D -m 0644 "$here/lumen-center.desktop" "$overlay/usr/share/applications/lumen-center.desktop"
install -D -m 0644 "$here/kicker-extra-favoritesrc" "$overlay/etc/xdg/kicker-extra-favoritesrc"
# A small inherited icon theme, not a replacement for KDE's icon inventory.
for asset in index.theme scalable/apps/preferences-system.svg scalable/apps/lumen-appearance.svg; do
    install -D -m 0644 "$here/icons/$asset" "$overlay/usr/share/icons/LumenFusion/$asset"
done
# Separate inherited icon themes so switching colors cannot leave dark glyphs on dark panels.
for asset in scalable/apps/preferences-system.svg scalable/apps/lumen-appearance.svg; do
    install -D -m 0644 "$here/icons/$asset" "$overlay/usr/share/icons/LumenFusionLight/$asset"
done
install -D -m 0644 "$here/icons/index-light.theme" "$overlay/usr/share/icons/LumenFusionLight/index.theme"
python3 - "$overlay" "$dest" "$here" <<'PY'
import pathlib,sys
o,d,h=map(pathlib.Path,sys.argv[1:])
old=o/"etc/xdg/kdeglobals"
text=old.read_text()
assert text.count("LookAndFeelPackage=org.lumen.signature.desktop")==1
# Preserve non-color settings from the existing global defaults.
import configparser
def read(p):
    c=configparser.ConfigParser(interpolation=None)
    c.optionxform=str
    c.read(p,encoding="utf-8")
    return c
cfg=read(old)
dark=read(h/"LumenFusionDark.colors")
for group in dark:
    if group=="DEFAULT": continue
    if not cfg.has_section(group): cfg.add_section(group)
    for k,v in dark[group].items(): cfg[group][k]=v
if not cfg.has_section("Icons"): cfg.add_section("Icons")
cfg["Icons"]["Theme"]="LumenFusion"
with old.open("w") as f: cfg.write(f,space_around_delimiters=False)
defaults=d/"contents/defaults"
s=defaults.read_text()
assert s.count("ColorScheme=LumenFusion\n")==1
assert s.count("[kdeglobals][Icons]\nTheme=breeze\n")==1
assert s.count("library=org.kde.breeze\ntheme=Breeze\n")==1
defaults.write_text(s.replace("ColorScheme=LumenFusion\n","ColorScheme=LumenFusionDark\n").replace(
    "[kdeglobals][Icons]\nTheme=breeze\n","[kdeglobals][Icons]\nTheme=LumenFusion\n").replace(
    "library=org.kde.breeze\ntheme=Breeze\n","library=org.kde.kwin.aurorae.v2\ntheme=__aurorae__svg__LumenFusion\n"))
# Native KConfig fallback also covers the first compositor start, before the
# LookAndFeel defaults are imported. Not immutable; user can choose Breeze.
kw=o/"etc/xdg/kwinrc"
k=read(kw) if kw.exists() else configparser.ConfigParser(interpolation=None)
k.optionxform=str
group="org.kde.kdecoration2"
if not k.has_section(group): k.add_section(group)
k[group].update({"library":"org.kde.kwin.aurorae.v2","theme":"__aurorae__svg__LumenFusion","ButtonsOnLeft":"","ButtonsOnRight":"IAX"})
with kw.open("w") as fp: k.write(fp,space_around_delimiters=False)
wrapper=(h/"first-layout.js").read_text()
assert wrapper.count("/* LUMEN_FUSION2_LAYOUT_BODY */")==1
(d/"contents/layouts/org.kde.plasma.desktop-layout.js").write_text(wrapper.replace("/* LUMEN_FUSION2_LAYOUT_BODY */",(h/"layout.js").read_text()))
PY
# Update only the staged build copy, not the historical RC6 branding script.
python3 - "$root/rc61-branding.py" "$overlay/usr/bin/lumen-layout" <<'PY'
import pathlib,sys
p,launcher=map(pathlib.Path,sys.argv[1:])
s=p.read_text()
assert s.count("Lumen Desktop RC6.1 (base Fedora Kinoite)")==1
p.write_text(s.replace("Lumen Desktop RC6.1 (base Fedora Kinoite)","Lumen Desktop RC7 (base Fedora Kinoite)"))
s=launcher.read_text()
assert s.count("Aplicar Lumen Signature?")==1
launcher.write_text(s.replace("Aplicar Lumen Signature?","Aplicar Lumen Fusion 2?"))
PY
# Physical operator approved the selectable decoration; use it by default.
python3 "$(dirname "$(realpath "$0")")/prepare-fusion2-decoration.py" "$root"
node --check "$overlay/usr/share/lumen/layout.js"
node --check "$dest/contents/layouts/org.kde.plasma.desktop-layout.js"
echo FUSION2_SOURCE_STAGED=pass
