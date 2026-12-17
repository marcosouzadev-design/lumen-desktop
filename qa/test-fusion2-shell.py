#!/usr/bin/env python3
"""Read actual fresh Plasma layout. No evaluateScript writes or theme application."""
import re,shutil,subprocess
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
 print("FUSION2_NATIVE_LAYOUT="+screenCount+":pass");
})();
"""
p=subprocess.run([qdbus,"org.kde.plasmashell","/PlasmaShell","org.kde.PlasmaShell.evaluateScript",source],capture_output=True,text=True,timeout=20,check=True)
print(p.stdout,p.stderr,flush=True)
assert re.fullmatch(r"FUSION2_NATIVE_LAYOUT=[1-9][0-9]*:pass",p.stdout.strip())
