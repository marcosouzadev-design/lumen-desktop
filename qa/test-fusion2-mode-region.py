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
    stub("plasma-apply-colorscheme",'echo "$1" > "$STATE"; if [ "$FAIL" = color ] && [ "$1" = LumenFusionDark ]; then exit 1; fi')
    stub("plasma-apply-desktoptheme",'if [ "$FAIL" = panel ] && [ "$1" = breeze-dark ]; then echo "$1" > "$PANEL"; exit 1; fi; if [ "$FAIL" = readback ] && [ "$1" = breeze-dark ]; then echo unexpected > "$PANEL"; else echo "$1" > "$PANEL"; fi')
    stub("plasma-changeicons",'echo "$1" > "$ICONS"; if [ "$FAIL" = icons ] && [ "$1" = LumenFusion ]; then exit 1; fi')
    stub("kreadconfig6",'if [ "$2" = kdeglobals ] && [ "$4" = Icons ]; then cat "$ICONS"; elif [ "$2" = kdeglobals ]; then cat "$STATE"; elif [ "$2" = plasmarc ]; then cat "$PANEL"; else exit 2; fi')
    state,panel,icons=p/"state",p/"panel",p/"icons"
    before=("LumenFusion","default","LumenFusionLight")
    for args,choice,cancel,uid,fail,expected,want in [
        (["dark"],"","0","1000","none",0,("LumenFusionDark","breeze-dark","LumenFusion")),
        (["light"],"","0","1000","none",0,before),
        ([],"light","0","1000","none",0,before),
        ([],"dark","1","1000","none",0,before),
        (["bad"],"","0","1000","none",2,before),
        (["dark"],"","0","0","none",2,before),
        (["dark"],"","0","1000","color",1,before),
        (["dark"],"","0","1000","panel",1,before),
        (["dark"],"","0","1000","readback",1,before),
        (["dark"],"","0","1000","icons",1,before),
    ]:
        state.write_text(before[0]+"\n");panel.write_text(before[1]+"\n");icons.write_text(before[2]+"\n")
        env=dict(os.environ,PATH=td+":"+os.environ["PATH"],CHOICE=choice,CANCEL=cancel,FAKE_UID=uid,FAIL=fail,STATE=str(state),PANEL=str(panel),ICONS=str(icons))
        r=subprocess.run([str(app),*args],env=env,capture_output=True,text=True)
        assert r.returncode==expected,(args,r)
        got=tuple(x.read_text().strip() for x in (state,panel,icons))
        assert got==want,(args,got,want)
        if expected==1:
            assert "LUMEN_FUSION_MODE_ROLLBACK=named-settings-restored" in r.stderr
            assert "LUMEN_FUSION_MODE=" not in r.stdout
        if expected==0 and cancel=="0":
            assert "LUMEN_FUSION_MODE=" in r.stdout
    # Verify incomplete rollback never claims success.
    stub("plasma-apply-desktoptheme",'echo broken > "$PANEL"; exit 1')
    state.write_text(before[0]+"\n");panel.write_text(before[1]+"\n");icons.write_text(before[2]+"\n")
    env=dict(os.environ,PATH=td+":"+os.environ["PATH"],FAKE_UID="1000",FAIL="none",STATE=str(state),PANEL=str(panel),ICONS=str(icons))
    r=subprocess.run([str(app),"dark"],env=env,capture_output=True,text=True)
    assert r.returncode==1 and "LUMEN_FUSION_MODE_ROLLBACK=incomplete" in r.stderr
    assert "LUMEN_FUSION_MODE=" not in r.stdout
print("FUSION2_MODE_MOCK=pass (11 scenarios)")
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
