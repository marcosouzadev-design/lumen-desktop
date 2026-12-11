#!/usr/bin/env python3
import configparser, pathlib, sys, os, subprocess, tempfile, xml.etree.ElementTree as ET
root=(pathlib.Path(sys.argv[1])/"overlay").resolve(strict=True)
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
for mode in ("dark","light"):
    svg=ET.parse(root/f"usr/share/lumen/branding/aurora-{mode}.svg").getroot()
    assert svg.attrib["viewBox"]=="0 0 3840 2160"
    for element in svg.iter():
        assert element.tag.split("}")[-1] not in {"script","image","foreignObject"}
        assert not any("href" in k or k.startswith("on") for k in element.attrib)
app=root/"usr/bin/lumen-appearance"
assert os.access(app,os.X_OK)
with tempfile.TemporaryDirectory() as td:
    path=pathlib.Path(td)
    def stub(name,body):
        f=path/name; f.write_text("#!/bin/sh\n"+body+"\n"); f.chmod(0o755)
    stub("id",'echo 1000')
    stub("kdialog",'case "$1" in --menu) echo "$CHOICE";; --yesno) exit "$CONFIRM";; esac')
    stub("plasma-apply-wallpaperimage",'printf "%s\\n" "$1" > "$MARKER"; exit "$APPLY_RC"')
    marker=path/"events"
    for choice,confirm,rc,expected in [("dark","0","0",0),("light","0","0",0),("dark","1","0",0),("","0","0",0),("invalid","0","0",0),("light","0","1",1)]:
        marker.unlink(missing_ok=True)
        env=dict(os.environ,PATH=str(path)+":"+os.environ["PATH"],CHOICE=choice,CONFIRM=confirm,APPLY_RC=rc,MARKER=str(marker))
        result=subprocess.run([str(app)],env=env,capture_output=True,text=True,timeout=10)
        assert result.returncode==expected,(choice,result.stderr)
        if choice in {"dark","light"} and confirm=="0":
            actual=pathlib.Path(marker.read_text().strip())
            wanted=root/f"usr/share/lumen/branding/aurora-{choice}.svg"
            assert actual.is_absolute() and actual==wanted,(str(actual),str(wanted))
            assert actual.is_file() and actual.samefile(wanted),(str(actual),str(wanted))
        else:
            assert not marker.exists()
print("LUMEN_APPEARANCE_SOURCE=pass (6 scenarios)")
print("LUMEN_ONBOARDING_SOURCE_TEST=pass")
