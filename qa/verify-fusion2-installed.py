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
# runuser starts an isolated environment, not the active Plasma session.
# Discover the actual same-UID KDE session selectors (including the
# writable kdedefaults directory); never write or fake the theme readback.
modern=pathlib.Path("/usr/share/lumen/fusion2/ensure-displays.js").is_file()
if modern:
    keys={"XDG_CONFIG_HOME","XDG_CONFIG_DIRS","XDG_DATA_HOME","XDG_DATA_DIRS",
          "XDG_CURRENT_DESKTOP","XDG_SESSION_DESKTOP","DESKTOP_SESSION",
          "KDE_FULL_SESSION","KDE_SESSION_VERSION","QT_QPA_PLATFORMTHEME"}
    session_env=subprocess.run(["systemctl","--user","show-environment"],
        text=True,capture_output=True,timeout=10,check=True)
    actual={}
    for line in session_env.stdout.splitlines():
        key,sep,value=line.partition("=")
        if sep and key in keys: actual[key]=value
    pids=subprocess.check_output(["pgrep","-u",str(os.getuid()),"-x","plasmashell"],text=True).split()
    assert len(pids)==1,pids
    for item in pathlib.Path("/proc",pids[0],"environ").read_bytes().split(b"\0"):
        key,sep,value=item.partition(b"=")
        if sep and key.decode("ascii",errors="ignore") in keys:
            actual[key.decode("ascii")]=value.decode("utf-8",errors="strict")
    assert "KDE" in actual.get("XDG_CURRENT_DESKTOP","").split(":"), "Real KDE session not discovered"
    config_home=pathlib.Path(actual.get("XDG_CONFIG_HOME",str(pathlib.Path.home()/".config")))
    config_dirs=actual.get("XDG_CONFIG_DIRS","")
    print("FUSION2_INSTALLED_CONFIG_DIRS="+config_dirs,flush=True)
    assert str(config_home/"kdedefaults") in config_dirs.split(":"), "Running KDE session did not expose writable theme defaults"
    assert (config_home/"kdedefaults").is_dir(), "Native theme defaults directory missing"
    for key in keys:
        if key in actual: os.environ[key]=actual[key]
        else: os.environ.pop(key,None)
    print("FUSION2_INSTALLED_SESSION_ENV=pass",flush=True)
os.environ.update(QT_QPA_PLATFORM="wayland",WAYLAND_DISPLAY=sockets[0],XDG_CURRENT_DESKTOP="KDE")
def native_result(value):
    m=re.fullmatch(r"QA_LIVE_NATIVE_RESULT=([1-9][0-9]*):pass",value.strip())
    assert m,value
    return int(m.group(1))
qdbus=shutil.which("qdbus6") or shutil.which("qdbus-qt6") or "/usr/lib64/qt6/bin/qdbus"
source=r"""
(function(){
 const ps=panels();
 // Exact frozen R2 remains testable. R3 requires one panel per logical screen.
 const modern=fileExists("/usr/share/lumen/fusion2/ensure-displays.js");
 const expected=modern ? screenCount : 1;
 if(screenCount<1||ps.length!==expected)throw Error("unexpected panel count "+ps.length+"/"+expected);
 for(let i=0;i<expected;i++){
   const matches=ps.filter(p=>p.screen===i);
   if(matches.length!==1)throw Error("missing or duplicate panel "+i);
   const p=matches[0];
   if(p.location!=="bottom"||p.lengthMode!=="fill"||p.height!==48)throw Error("panel geometry "+i);
   const ws=p.widgetIds.map(id=>p.widgetById(id));
   const want=["panelspacer","kickoff","icontasks","panelspacer"];
   if(i===0)want.push("systemtray");
   want.push("digitalclock");
   if(ws.map(w=>w.type).join(",")!==want.map(n=>"org.kde.plasma."+n).join(","))throw Error("widget order "+i);
   ws[1].currentConfigGroup=["General"];
   if(String(ws[1].readConfig("icon",""))!=="lumen-desktop")throw Error("Super icon config");
   ws[2].currentConfigGroup=["General"];
   if(!String(ws[2].readConfig("launchers","")).includes("lumen-center.desktop"))throw Error("Center pin");
 }
 for(let i=0;i<screenCount;i++){
   const d=desktopForScreen(i);
   if(!d||d.wallpaperPlugin!=="org.kde.image")throw Error("desktop missing");
   d.currentConfigGroup=["Wallpaper","org.kde.image","General"];
   const image=String(d.readConfig("Image",""));
   if(image!=="file:///usr/share/lumen/branding/aurora-dark.svg" &&
      !(modern && (image==="file:///usr/share/wallpapers/LumenAuroraDark/" || image==="file:///usr/share/wallpapers/LumenAuroraDark" || image==="file:///usr/share/wallpapers/LumenAuroraDark/contents/images/1920x1080.svg")))throw Error("wallpaper "+i+" "+image);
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
 const p=panels().find(p=>p.screen===0), w=p.widgetById(p.widgetIds[1]);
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
# R3 uses actual native global-theme packages, not just the color-only helper.
# Frozen R2 has no display reconciler, so its historical evidence is unaffected.
if modern:
    dark=cfg("kdeglobals","KDE","DefaultDarkLookAndFeel")
    light=cfg("kdeglobals","KDE","DefaultLightLookAndFeel")
    assert dark=="org.lumen.signature.desktop" and light=="org.lumen.fusion2.light.desktop"
    assert cfg("kdeglobals","KDE","AutomaticDarkLightLookAndFeel")=="false"
    def panel_ids():
        return run(qdbus,"org.kde.plasmashell","/PlasmaShell","org.kde.PlasmaShell.evaluateScript",
                   'print(panels().map(p=>p.id).sort().join(","));')
    before=panel_ids()
    assert before
    def assert_native(pkg,scheme,icons,style):
        print(run("plasma-apply-lookandfeel","--apply",pkg),flush=True)
        time.sleep(3)
        actual=(cfg("kdeglobals","KDE","LookAndFeelPackage"),
                cfg("kdeglobals","General","ColorScheme"),
                cfg("kdeglobals","Icons","Theme"),
                cfg("plasmarc","Theme","name"),
                cfg("kwinrc","org.kde.kdecoration2","theme"),
                cfg("kwinrc","org.kde.kdecoration2","library"),
                cfg("kdeglobals","Colors:View","BackgroundNormal"),
                panel_ids())
        view=cfg("/usr/share/color-schemes/"+scheme+".colors","Colors:View","BackgroundNormal")
        assert view,"Missing reference palette"
        expected=(pkg,scheme,icons,style,"__aurorae__svg__LumenFusion",
                  "org.kde.kwin.aurorae.v2",view,before)
        print("FUSION2_INSTALLED_NATIVE_READBACK actual="+repr(actual)+" expected="+repr(expected),flush=True)
        assert actual==expected,(actual,expected)
        layout()
    try:
        assert_native(light,"LumenFusion","LumenFusionLight","default")
    finally:
        assert_native(dark,"LumenFusionDark","LumenFusion","breeze-dark")
    print("FUSION2_NATIVE_THEME_PAIR_RUNTIME=pass",flush=True)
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

# R4 only: test the newly shipped recovery against the real native default
# panel template in the disposable installed account. This is not an OOBE
# interaction test: the actual account creation wizard still needs its own run.
if pathlib.Path("/usr/share/lumen/fusion2/first-login-repair.js").is_file():
    assert pathlib.Path("/etc/skel/.config/lumen-fusion2rc").is_file()
    assert cfg("lumen-fusion2rc","General","FirstLoginPending")=="false", (
        "New account skeleton was not consumed by installed session service")
    print("FUSION2_R4_AUTOMATIC_FIRST_LOGIN=pass",flush=True)
    def evaluate_script(script):
        return run(qdbus,"org.kde.plasmashell","/PlasmaShell",
                   "org.kde.PlasmaShell.evaluateScript",script)
    fixture=r"""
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
"""
    assert evaluate_script(fixture)=="QA_R4_STOCK_FALLBACK_FIXTURE=pass"
    assert cfg("lumen-fusion2rc","General","FirstLoginPending")=="true"
    # Run the product service via the active user manager, not a fake script.
    subprocess.run(["systemctl","--user","start","lumen-fusion-displays.service"],
                   check=True,timeout=60)
    assert cfg("lumen-fusion2rc","General","FirstLoginPending")=="false"
    layout()
    repaired=panel_ids()
    assert repaired
    subprocess.run(["systemctl","--user","start","lumen-fusion-displays.service"],
                   check=True,timeout=60)
    assert repaired==panel_ids()
    layout()
    print("FUSION2_R4_STOCK_FALLBACK_RUNTIME=pass; synthetic stock fixture, not OOBE",flush=True)
