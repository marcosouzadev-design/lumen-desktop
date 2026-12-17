#!/usr/bin/env python3
"""Read-only native first-appearance gate for a fresh corrective Live candidate."""
import os,pathlib,re,shutil,subprocess,sys,time

def native_result(stdout):
    # Plasma evaluateScript concatenates print() calls without separators.
    match=re.fullmatch(r"QA_LIVE_NATIVE_RESULT=([1-9][0-9]*):pass",stdout.strip())
    if not match:
        raise AssertionError(f"Unexpected native appearance result: {stdout!r}")
    return ("QA_LIVE_NATIVE_SCREEN_COUNT="+match.group(1),
            "QA_LIVE_NATIVE_FIRST_APPEARANCE=pass")

if sys.argv[1:]==["--self-test"]:
    expected=("QA_LIVE_NATIVE_SCREEN_COUNT=1","QA_LIVE_NATIVE_FIRST_APPEARANCE=pass")
    assert native_result("QA_LIVE_NATIVE_RESULT=1:pass\n")==expected
    assert native_result("QA_LIVE_NATIVE_RESULT=2:pass")[0].endswith("=2")
    for bad in ("","QA_LIVE_NATIVE_RESULT=0:pass","QA_LIVE_NATIVE_RESULT=1:fail",
                "Error: QA_LIVE_NATIVE_RESULT=1:pass",
                "QA_LIVE_NATIVE_RESULT=1:passQA_LIVE_NATIVE_RESULT=2:pass",
                "QA_LIVE_NATIVE_SCREEN_COUNT=1QA_LIVE_NATIVE_FIRST_APPEARANCE=pass"):
        try:
            native_result(bad)
        except AssertionError:
            pass
        else:
            raise AssertionError("Malformed native result accepted: "+bad)
    print("QA_NATIVE_REPORT_REGRESSION=pass")
    sys.exit(0)

assert os.getuid()!=0 and "rd.live.image" in pathlib.Path("/proc/cmdline").read_text().split()
assert os.environ.get("XDG_SESSION_TYPE")=="wayland"
assert pathlib.Path("/usr/share/lumen/branding/aurora-dark.svg").is_file()
# QA command output uses LC_ALL=C; verify the actual desktop process environment.
pid=subprocess.check_output(["pgrep","-u",str(os.getuid()),"-x","plasmashell"],text=True).strip()
assert pid.isdigit(),pid
env=dict(x.split(b"=",1) for x in (pathlib.Path("/proc")/pid/"environ").read_bytes().split(b"\0") if b"=" in x)
lang=env.get(b"LC_ALL") or env.get(b"LC_MESSAGES") or env.get(b"LANG",b"")
assert lang.lower().replace(b"-",b"")==b"pt_br.utf8",lang
print("QA_LIVE_PTBR_SESSION=pass")
assert '"Lumen Desktop"' in next(x for x in pathlib.Path("/etc/os-release").read_text().splitlines() if x.startswith("NAME="))
print("QA_LIVE_BRANDING=pass")
def prop(name):
    return subprocess.check_output(["systemctl","show","ldconfig.service","-p",name,"--value"],text=True).strip()
assert pathlib.Path("/etc/ld.so.cache").stat().st_size>0
assert prop("ConditionResult")=="no" and prop("ExecMainStartTimestampMonotonic")=="0", "ldconfig executed or was not condition-skipped"
print("QA_LIVE_LDCONFIG_CONDITION_SKIP=pass")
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
for marker in layout(): print(marker,flush=True)
consolidated()
assert run("timedatectl","show","-p","Timezone","--value")=="America/Sao_Paulo"
assert run("date","+%z")=="-0300"
print("FUSION2_LIVE_TIMEZONE=pass",flush=True)
assert cfg("kxkbrc","Layout","Model")=="abnt2"
assert cfg("kxkbrc","Layout","LayoutList")=="br,us,us"
assert cfg("kxkbrc","Layout","VariantList")==",,intl"
assert cfg("kxkbrc","Layout","Use")=="true"
# Read actual compositor's active layout, without changing it.
active=run(qdbus,"org.kde.keyboard","/Layouts","org.kde.KeyboardLayouts.getLayout")
print("FUSION2_KWIN_ACTIVE_LAYOUT="+active,flush=True)
assert active=="0",active
print("FUSION2_LIVE_KEYBOARD=pass",flush=True)
assert cfg("kdeglobals","General","ColorScheme")=="LumenFusionDark"
print("FUSION2_DARK_DEFAULT=pass",flush=True)
assert cfg("kcm-about-distrorc","General","Name")=="Lumen Desktop"
assert cfg("kcm-about-distrorc","General","Version")=="RC7"
assert "Icon=lumen-center" in pathlib.Path("/usr/share/applications/lumen-center.desktop").read_text().splitlines()
print("FUSION2_ABOUT_METADATA=pass",flush=True)
# Explicit theme switch in disposable Live guest only. Check both states, restore dark.
# R3 uses actual native global-theme packages, not just the color-only helper.
# Frozen R2 has no display reconciler, so its historical evidence is unaffected.
if pathlib.Path("/usr/share/lumen/fusion2/ensure-displays.js").is_file():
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
        assert cfg("kdeglobals","KDE","LookAndFeelPackage")==pkg
        assert cfg("kdeglobals","General","ColorScheme")==scheme
        assert cfg("kdeglobals","Icons","Theme")==icons
        assert cfg("plasmarc","Theme","name")==style
        assert cfg("kwinrc","org.kde.kdecoration2","theme")=="__aurorae__svg__LumenFusion"
        assert cfg("kwinrc","org.kde.kdecoration2","library")=="org.kde.kwin.aurorae.v2"
        assert panel_ids()==before,"native theme switch replaced panels"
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
print("FUSION2_THEME_SWITCH=pass",flush=True)
