#!/usr/bin/env python3
"""Source-only checks; cannot replace runtime KDE or storage QA."""
import configparser, pathlib, sys
root=pathlib.Path(sys.argv[1])
overlay=root/"overlay"
def config(path):
    c=configparser.ConfigParser(interpolation=None)
    assert c.read(overlay/path), path
    return c
scheme=config("usr/share/color-schemes/LumenFusion.colors")
defaults=config("etc/xdg/kdeglobals")
assert scheme["General"]["ColorScheme"]=="LumenFusion"
assert dict(scheme["Colors:View"])==dict(defaults["Colors:View"])
assert scheme["Colors:Selection"]["BackgroundNormal"]=="0,110,120"
assert config("etc/xdg/kwinrc")["org.kde.kdecoration2"]["ButtonsOnRight"]=="IAX"
assert config("etc/xdg/plasmarc")["Theme"]["name"]=="breeze-dark"
assert (overlay/"usr/lib/tmpfiles.d/lumen-clamav.conf").read_text()=="d /var/lib/clamav 0755 clamupdate clamupdate -\n"
assert "systemctl set-default graphical.target" in (root/"Containerfile").read_text()
assert "systemctl enable plasmalogin.service" in (root/"Containerfile").read_text()
assert not (overlay/"usr/bin/lumen-install").exists()
print("BETA_SOURCE_TESTS=pass; visual and installed behavior not yet qualified")
