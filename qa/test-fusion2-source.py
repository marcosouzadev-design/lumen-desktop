#!/usr/bin/env python3
"""Source-only checks: never claim runtime/keyboard/appearance approval."""
import configparser,json,pathlib,sys,xml.etree.ElementTree as ET
o=pathlib.Path(sys.argv[1]).resolve(strict=True)/"overlay"
def cfg(p):
    c=configparser.ConfigParser(interpolation=None); c.optionxform=str
    assert c.read(o/p,encoding="utf-8")
    return c
g=cfg("etc/xdg/kdeglobals")
assert g["General"]["ColorScheme"]=="LumenFusionDark"
assert g["KDE"]["LookAndFeelPackage"]=="org.lumen.signature.desktop"
assert g["KDE"]["DefaultDarkLookAndFeel"]=="org.lumen.signature.desktop"
assert g["KDE"]["DefaultLightLookAndFeel"]=="org.lumen.fusion2.light.desktop"
assert g["KDE"]["AutomaticDarkLightLookAndFeel"]=="false"
assert g["Colors:View"]["BackgroundNormal"]=="16,33,40"
assert (o/"usr/share/color-schemes/LumenFusion.colors").is_file()
assert (o/"usr/share/color-schemes/LumenFusionDark.colors").is_file()
d=o/"usr/share/plasma/look-and-feel/org.lumen.signature.desktop/contents/defaults"
assert "ColorScheme=LumenFusionDark\n" in d.read_text()
assert "ButtonsOnRight=IAX" in d.read_text()
light=d.parent.parent.parent/"org.lumen.fusion2.light.desktop"
assert json.loads((light/"metadata.json").read_text())["KPlugin"]["Id"]==light.name
ld=(light/"contents/defaults").read_text()
assert "ColorScheme=LumenFusion\n" in ld
assert "[kdeglobals][Icons]\nTheme=LumenFusionLight\n" in ld
assert "[plasmarc][Theme]\nname=default\n" in ld
for contents in (d.read_text(),ld):
    assert "[Wallpaper]\nImage=LumenAuroraDark\n" in contents
    assert "library=org.kde.kwin.aurorae.v2\n" in contents
    assert "theme=__aurorae__svg__LumenFusion\n" in contents
    assert "ButtonsOnRight=IAX\n" in contents
wall=o/"usr/share/wallpapers/LumenAuroraDark"
assert json.loads((wall/"metadata.json").read_text())["KPlugin"]["Id"]==wall.name
assert (wall/"contents/images/1920x1080.svg").read_bytes()==(o/"usr/share/lumen/branding/aurora-dark.svg").read_bytes()
assert (o/"usr/share/lumen/fusion2/ensure-displays.js").is_file()
assert (o/"usr/share/lumen/fusion2/first-login-repair.js").is_file()
assert cfg("etc/skel/.config/lumen-fusion2rc")["General"]["FirstLoginPending"]=="true"
assert not (o/"etc/xdg/lumen-fusion2rc").exists(), "Never opt in existing accounts globally"
helper=(o/"usr/libexec/lumen/ensure-fusion-displays").read_text()
assert "FirstLoginPending" in helper and "rd.live.image /proc/cmdline" in helper
assert "first-login-backup." in helper
print("FUSION2_R4_FIRST_LOGIN_SOURCE=pass; actual installed session still required")
units=o/"usr/lib/systemd/user"
for ext in ("path","timer"):
    link=units/"graphical-session.target.wants"/("lumen-fusion-displays."+ext)
    assert link.is_symlink() and link.resolve()==units/("lumen-fusion-displays."+ext)
assert "PathChanged=%h/.config/kwinoutputconfig.json" in (units/"lumen-fusion-displays.path").read_text()
assert "OnActiveSec=8s" in (units/"lumen-fusion-displays.timer").read_text()
assert "OnUnitActiveSec" not in (units/"lumen-fusion-displays.timer").read_text()
assert (o/"usr/libexec/lumen/ensure-fusion-displays").stat().st_mode & 0o111
print("FUSION2_NATIVE_THEME_PAIR_AND_DISPLAY_EVENT_SOURCE=pass; runtime pending")
a=cfg("etc/xdg/kcm-about-distrorc")["General"]
assert a["Name"]=="Lumen Desktop" and a["Version"]=="RC7" and a["Variant"]=="Fusion 2"
ET.parse(o/a["LogoPath"].lstrip("/"))
ET.parse(o/"usr/share/icons/hicolor/scalable/apps/lumen-center.svg")
assert (o/"usr/share/icons/hicolor/scalable/apps/lumen-center.svg").read_bytes()!=(o/a["LogoPath"].lstrip("/")).read_bytes()
assert cfg("usr/share/applications/lumen-center.desktop")["Desktop Entry"]["Icon"]=="lumen-center"
r=cfg("usr/share/lumen/fusion2/live-kxkbrc")["Layout"]
assert r["Model"]=="abnt2" and r["LayoutList"]=="br,us,us" and r["VariantList"]==",,intl"
assert (o/"usr/share/lumen/fusion2/live-timezone").read_text()=="America/Sao_Paulo\n"
assert not (o/"etc/xdg/kxkbrc").exists(), "Do not override installer choice in installed image"
favorites=cfg("etc/xdg/kicker-extra-favoritesrc")["General"]
assert favorites["Prepend"]=="lumen-center.desktop;lumen-fusion-mode.desktop;"
assert favorites["IgnoreDefaults"]=="false"
assert "Append" not in favorites
for name in favorites["Prepend"].strip(";").split(";"):
    assert (o/"usr/share/applications"/name).is_file()
print("FUSION2_SUPER_DEFAULT_FAVORITES=pass; runtime pending")
assert g["Icons"]["Theme"]=="LumenFusion"
assert "[kdeglobals][Icons]\nTheme=LumenFusion\n" in d.read_text()
icons=o/"usr/share/icons/LumenFusion"
idx=cfg("usr/share/icons/LumenFusion/index.theme")
assert idx["Icon Theme"]["Inherits"]=="breeze-dark,hicolor"
assert cfg("usr/share/icons/LumenFusionLight/index.theme")["Icon Theme"]["Inherits"]=="breeze,hicolor"
for name in ("preferences-system.svg","lumen-appearance.svg"):
    assert (icons/"scalable/apps"/name).read_bytes()==(o/"usr/share/icons/LumenFusionLight/scalable/apps"/name).read_bytes()
assert idx["Icon Theme"]["Directories"]=="scalable/apps"
assert idx["scalable/apps"]["Type"]=="Scalable"
assert idx["scalable/apps"]["Context"]=="Applications"
assets=[icons/"scalable/apps/preferences-system.svg",
        icons/"scalable/apps/lumen-appearance.svg",
        o/"usr/share/icons/hicolor/scalable/apps/lumen-center.svg"]
for p in assets:
    assert ET.parse(p).getroot().attrib["viewBox"]=="0 0 128 128"
assert len({p.read_bytes() for p in assets})==3
assert cfg("usr/share/applications/lumen-fusion-mode.desktop")["Desktop Entry"]["Icon"]=="lumen-appearance"
print("FUSION2_ICON_THEME_SOURCE=pass; runtime pending")
decor=o/"usr/share/aurorae/themes/LumenFusion"
assert "Name=Lumen Fusion\n" in (decor/"metadata.desktop").read_text()
rc=cfg("usr/share/aurorae/themes/LumenFusion/LumenFusionrc")
assert rc["Layout"]["ButtonWidth"]=="40" and rc["Layout"]["ButtonHeight"]=="32"
assert rc["General"]["Animation"]=="0"
def svg_ids(name):
    root=ET.parse(decor/name).getroot()
    ids=[e.attrib["id"] for e in root.iter() if "id" in e.attrib]
    assert len(ids)==len(set(ids))
    return set(ids)
assert svg_ids("decoration.svg")=={
    p+"-"+s for p in ("decoration","decoration-inactive","decoration-maximized","decoration-maximized-inactive")
    for s in ("topleft","top","topright","left","center","right","bottomleft","bottom","bottomright")}
buttons=("minimize","maximize","restore","close","menu","appmenu","alldesktops","keepabove","keepbelow","shade","help")
for name in buttons:
    assert svg_ids(name+".svg")=={state+"-center" for state in ("active","hover","pressed","inactive","hover-inactive","pressed-inactive","deactivated","deactivated-inactive")}
assert "fill=\"#b42336\"" in (decor/"close.svg").read_text()
assert "library=org.kde.kwin.aurorae.v2\n" in d.read_text()
assert "theme=__aurorae__svg__LumenFusion\n" in d.read_text()
kw=cfg("etc/xdg/kwinrc")["org.kde.kdecoration2"]
assert kw["library"]=="org.kde.kwin.aurorae.v2" and kw["theme"]=="__aurorae__svg__LumenFusion"
assert kw["ButtonsOnRight"]=="IAX" and kw["ButtonsOnLeft"]==""
assert "ButtonsOnRight=IAX" in d.read_text()
print("FUSION2_DECORATION_SOURCE=pass; default selection; runtime pending")
# Default branch only: do not re-write a user's Firefox profile at launch.
ff=o/"usr/lib64/firefox/browser/defaults/preferences/zz-lumen-fusion.js"
assert ff.is_file() and not ff.is_symlink()
assert ff.stat().st_mode & 0o777 == 0o644
assert [line.strip() for line in ff.read_text().splitlines()
        if line.strip() and not line.lstrip().startswith("//")] == ['pref("browser.tabs.inTitlebar", 0);']
print("FUSION2_FIREFOX_TITLEBAR_SOURCE=pass; fresh profile and override persistence runtime pending")
print("FUSION2_SOURCE_CONFIG=pass; runtime pending")
