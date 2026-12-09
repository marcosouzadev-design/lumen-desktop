#!/usr/bin/env python3
import configparser, pathlib, sys, xml.etree.ElementTree as ET
root=pathlib.Path(sys.argv[1])/"overlay"
p=root/"usr/share/plasma/plasma-welcome/intro-customization.desktop"
c=configparser.ConfigParser(interpolation=None)
c.read(p,encoding="utf-8")
entry=c["Desktop Entry"]
assert entry["Type"]=="Application"
assert "Lumen Desktop" in entry["Name"] and "Lumen Desktop" in entry["Name[pt_BR]"]
assert "Exec" not in entry and "URL" not in entry
assert entry["Icon"]=="file:/usr/share/lumen/branding/lumen-mark.svg"
ET.parse(root/entry["Icon"].removeprefix("file:/"))
assert not any((root/"etc/xdg/autostart").glob("*.desktop"))
print("LUMEN_ONBOARDING_SOURCE_TEST=pass")
