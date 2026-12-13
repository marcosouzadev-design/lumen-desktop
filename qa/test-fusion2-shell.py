#!/usr/bin/env python3
"""Read actual fresh Plasma layout. No evaluateScript writes or theme application."""
import re,shutil,subprocess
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
 print("FUSION2_NATIVE_LAYOUT="+screenCount+":pass");
})();
"""
p=subprocess.run([qdbus,"org.kde.plasmashell","/PlasmaShell","org.kde.PlasmaShell.evaluateScript",source],capture_output=True,text=True,timeout=20,check=True)
print(p.stdout,p.stderr,flush=True)
assert re.fullmatch(r"FUSION2_NATIVE_LAYOUT=[1-9][0-9]*:pass",p.stdout.strip())
