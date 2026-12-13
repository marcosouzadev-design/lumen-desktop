#!/usr/bin/env python3
import os,pathlib,subprocess,sys,tempfile
root=pathlib.Path(sys.argv[1]).resolve()/ "overlay"
app=root/"usr/bin/lumen-fusion-mode"
assert os.access(app,os.X_OK)
assert "Exec=/usr/bin/lumen-fusion-mode" in (root/"usr/share/applications/lumen-fusion-mode.desktop").read_text()
with tempfile.TemporaryDirectory() as td:
    p=pathlib.Path(td)
    def stub(name,body):
        f=p/name
        f.write_text("#!/bin/sh\n"+body+"\n");f.chmod(0o755)
    stub("id",'echo "${FAKE_UID:-1000}"')
    stub("kdialog",'echo "$CHOICE"; exit "$CANCEL"')
    stub("plasma-apply-colorscheme",'echo "$1" > "$STATE"; exit "$FAIL"')
    stub("plasma-apply-desktoptheme",'echo "$1" > "$PANEL"')
    stub("kreadconfig6",'cat "$STATE"')
    state,panel=p/"state",p/"panel"
    for args,choice,cancel,uid,fail,expected,want in [
        (["dark"],"","0","1000","0",0,("LumenFusionDark","breeze-dark")),
        (["light"],"","0","1000","0",0,("LumenFusion","default")),
        ([],"light","0","1000","0",0,("LumenFusion","default")),
        ([],"dark","1","1000","0",0,None),
        (["bad"],"","0","1000","0",2,None),
        (["dark"],"","0","0","0",2,None),
        (["dark"],"","0","1000","1",1,("LumenFusionDark",None)),
    ]:
        state.unlink(missing_ok=True);panel.unlink(missing_ok=True)
        env=dict(os.environ,PATH=td+":"+os.environ["PATH"],CHOICE=choice,CANCEL=cancel,FAKE_UID=uid,FAIL=fail,STATE=str(state),PANEL=str(panel))
        r=subprocess.run([str(app),*args],env=env,capture_output=True,text=True)
        assert r.returncode==expected,(args,r)
        got=tuple(x.read_text().strip() if x.exists() else None for x in (state,panel))
        assert got==(want or (None,None)),(args,got,want)
print("FUSION2_MODE_MOCK=pass (7 scenarios)")
# Fixture only: never modify running host or image protected stores.
with tempfile.TemporaryDirectory() as td:
    p=pathlib.Path(td)
    for rel,content in [("usr/lib/systemd/systemd","fixture"),("usr/share/zoneinfo/America/Sao_Paulo","zonefixture"),("usr/share/X11/xkb/rules/evdev.lst","  abnt2 model\n  br layout\n"),("usr/share/lumen/fusion2/live-kxkbrc",(root/"usr/share/lumen/fusion2/live-kxkbrc").read_text())]:
        q=p/rel;q.parent.mkdir(parents=True,exist_ok=True);q.write_text(content)
    (p/"etc/xdg").mkdir(parents=True)
    (p/"etc/localtime").write_text("old")
    script=pathlib.Path(__file__).with_name("prepare-fusion2-live-region.sh")
    subprocess.run(["bash",str(script),td],check=True)
    assert os.readlink(p/"etc/localtime")=="../usr/share/zoneinfo/America/Sao_Paulo"
    assert (p/"etc/xdg/kxkbrc").read_bytes()==(p/"usr/share/lumen/fusion2/live-kxkbrc").read_bytes()
    subprocess.run(["bash",str(script),td],check=True)
    assert subprocess.run(["bash",str(script),"/"],capture_output=True).returncode!=0
print("FUSION2_REGION_FIXTURE=pass")
