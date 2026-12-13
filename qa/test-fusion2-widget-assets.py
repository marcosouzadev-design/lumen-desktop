#!/usr/bin/env python3
"""Inventory real installed Plasma applet assets, including compiled Qt plugins.
Asset presence is not proof of successful instantiation or configuration.
"""
import json
import pathlib
import subprocess
import xml.etree.ElementTree as ET

def check(root=pathlib.Path("/")):
    for name in ("panelspacer","kickoff","icontasks","systemtray","digitalclock"):
        ident="org.kde.plasma."+name
        package=root/"usr/share/plasma/plasmoids"/ident
        metadata=package/"metadata.json"
        plugins=[root/p/"plasma/applets"/(ident+".so") for p in ("usr/lib64/qt6/plugins","usr/lib/qt6/plugins")]
        found=[]
        if metadata.is_file():
            data=json.loads(metadata.read_text())
            assert data.get("KPlugin",{}).get("Id")==ident,metadata
            found.append(metadata)
        for plugin in plugins:
            if plugin.is_file():
                with plugin.open("rb") as stream:
                    assert stream.read(4)==b"\x7fELF",plugin
                out=subprocess.check_output(["ldd",str(plugin)],text=True,stderr=subprocess.STDOUT)
                assert "not found" not in out,(plugin,out)
                found.append(plugin)
        print(f"FUSION2_WIDGET_ASSET {ident}: "+(", ".join(map(str,found)) or "MISSING"),flush=True)
        assert found,ident
        for path in found:
            print(subprocess.check_output(["rpm","-qf",str(path)],text=True).strip(),flush=True)
    schema=root/"usr/share/plasma/plasmoids/org.kde.plasma.kickoff/contents/config/main.xml"
    if schema.is_file():
        assert any(x.get("name")=="icon" for x in ET.parse(schema).iter() if x.tag.endswith("entry")),schema
        print("FUSION2_KICKOFF_DISK_SCHEMA=pass",flush=True)
    else:
        print("FUSION2_KICKOFF_DISK_SCHEMA=not_external; mandatory real shell icon readback and screenshot pending",flush=True)
    print("FUSION2_WIDGET_INVENTORY=pass; instantiation and configuration pending",flush=True)

if __name__=="__main__":
    check()
