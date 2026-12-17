#!/usr/bin/env python3
"""Read native first login and exercise explicit theme switch in disposable installed QA only."""
import os,pathlib,re,shutil,subprocess,time,stat
assert os.getuid()!=0 and os.environ.get("USER")=="lumenqa"
assert os.environ.get("XDG_SESSION_TYPE")=="wayland"
assert "rd.live.image" not in pathlib.Path("/proc/cmdline").read_text().split()
assert pathlib.Path("/etc/lumen-qa/session-fixture-ready").is_file()
runtime=pathlib.Path(os.environ["XDG_RUNTIME_DIR"])
sockets=[p.name for p in runtime.glob("wayland-*") if stat.S_ISSOCK(p.stat().st_mode)]
assert len(sockets)==1,sockets
os.environ.update(QT_QPA_PLATFORM="wayland",WAYLAND_DISPLAY=sockets[0],XDG_CURRENT_DESKTOP="KDE")
def native_result(value):
    m=re.fullmatch(r"QA_LIVE_NATIVE_RESULT=([1-9][0-9]*):pass",value.strip())
    assert m,value
    return int(m.group(1))
qdbus=shutil.which("qdbus6") or shutil.which("qdbus-qt6") or "/usr/lib64/qt6/bin/qdbus"
source=r"""
(function(){
 const ps=panels();
 if(screenCount<1||ps.length!==1)throw Error("expected exactly one panel");
 const p=ps[0];
 if(p.location!=="bottom"||p.screen!==0||p.lengthMode!=="fill"||p.height!==48)throw Error("panel geometry");
 const ws=p.widgetIds.map(id=>p.widgetById(id));
 const want=["panelspacer","kickoff","icontasks","panelspacer","systemtray","digitalclock"].map(n=>"org.kde.plasma."+n);
 if(ws.map(w=>w.type).join(",")!==want.join(","))throw Error("widget order");
 ws[1].currentConfigGroup=["General"];
 if(String(ws[1].readConfig("icon",""))!=="lumen-desktop")throw Error("Super icon config");
 ws[2].currentConfigGroup=["General"];
 if(!String(ws[2].readConfig("launchers","")).includes("lumen-center.desktop"))throw Error("Center pin");
 for(let i=0;i<screenCount;i++){
   const d=desktopForScreen(i);
   if(!d||d.wallpaperPlugin!=="org.kde.image")throw Error("desktop missing");
   d.currentConfigGroup=["Wallpaper","org.kde.image","General"];
   if(String(d.readConfig("Image",""))!=="file:///usr/share/lumen/branding/aurora-dark.svg")throw Error("wallpaper");
 }
 print("QA_LIVE_NATIVE_RESULT="+screenCount+":pass");
})();
"""
def run(*args):
    result=subprocess.run(args,capture_output=True,text=True,timeout=25)
    if result.stderr.strip(): print(result.stderr,flush=True)
    if result.returncode: raise RuntimeError(str(args)+": "+result.stdout)
    return result.stdout.strip()
def layout():
    value=run(qdbus,"org.kde.plasmashell","/PlasmaShell","org.kde.PlasmaShell.evaluateScript",source)
    print(value,flush=True)
    return native_result(value)
def cfg(file,group,key):
    return run("kreadconfig6","--file",file,"--group",group,"--key",key)

def consolidated():
    if pathlib.Path("/usr/share/icons/LumenFusion/index.theme").is_file():
        assert cfg("kdeglobals","Icons","Theme")=="LumenFusion"
        if pathlib.Path("/usr/share/icons/LumenFusionLight/index.theme").is_file():
            assert cfg("kwinrc","org.kde.kdecoration2","library")=="org.kde.kwin.aurorae.v2"
            assert cfg("kwinrc","org.kde.kdecoration2","theme")=="__aurorae__svg__LumenFusion"
            assert cfg("kwinrc","org.kde.kdecoration2","ButtonsOnRight")=="IAX"
            print("FUSION2_PHYSICAL_FIX_DEFAULTS=pass",flush=True)
        assert pathlib.Path("/usr/share/aurorae/themes/LumenFusion/decoration.svg").is_file()
        assert "Prepend=lumen-center.desktop;lumen-fusion-mode.desktop;" in pathlib.Path("/etc/xdg/kicker-extra-favoritesrc").read_text().splitlines()
        settings=r"""
(function(){
 const p=panels()[0], w=p.widgetById(p.widgetIds[1]);
 if(w.type!=="org.kde.plasma.kickoff")throw Error("missing Super");
 w.currentConfigGroup=["General"];
 const wanted={appNameFormat:"0",favoritesDisplay:"0",applicationsDisplay:"1",alphaSort:"true",primaryActions:"3",showActionButtonCaptions:"true"};
 for(const [k,v] of Object.entries(wanted))
   if(String(w.readConfig(k,"unavailable"))!==v)throw Error("Super config "+k);
 print("FUSION2_SUPER_READBACK=pass");
})();
"""
        assert run(qdbus,"org.kde.plasmashell","/PlasmaShell","org.kde.PlasmaShell.evaluateScript",settings)=="FUSION2_SUPER_READBACK=pass"
        print("FUSION2_CONSOLIDATED_RUNTIME=pass",flush=True)
assert cfg("kdeglobals","KDE","LookAndFeelPackage")=="org.lumen.signature.desktop"
assert cfg("kdeglobals","General","ColorScheme")=="LumenFusionDark"
assert cfg("plasmarc","Theme","name")=="breeze-dark"
layout()
consolidated()
print("QA_SIGNATURE_FIRST_LOGIN=pass",flush=True)
print("SIGNATURE_RUNTIME=pass",flush=True)
print("FUSION2_INSTALLED_DARK_DEFAULT=pass",flush=True)
# Existing unattended Kickstart deliberately selects UTC and US. Ensure Live
# Brazil defaults did not override the explicit installer timezone choice.
assert run("timedatectl","show","-p","Timezone","--value") in ("UTC","Etc/UTC")
print("FUSION2_INSTALLER_TIMEZONE_CHOICE=pass",flush=True)
assert cfg("kcm-about-distrorc","General","Version")=="RC7"
try:
    print(run("/usr/bin/lumen-fusion-mode","light"),flush=True)
    assert cfg("kdeglobals","General","ColorScheme")=="LumenFusion"
    assert cfg("plasmarc","Theme","name")=="default"
    if pathlib.Path("/usr/share/icons/LumenFusionLight/index.theme").is_file():
        assert cfg("kdeglobals","Icons","Theme")=="LumenFusionLight"
    time.sleep(2)
    layout()
finally:
    print(run("/usr/bin/lumen-fusion-mode","dark"),flush=True)
assert cfg("kdeglobals","General","ColorScheme")=="LumenFusionDark"
assert cfg("plasmarc","Theme","name")=="breeze-dark"
if pathlib.Path("/usr/share/icons/LumenFusionLight/index.theme").is_file():
    assert cfg("kdeglobals","Icons","Theme")=="LumenFusion"
time.sleep(2)
layout()
print("FUSION2_INSTALLED_THEME_SWITCH=pass",flush=True)
