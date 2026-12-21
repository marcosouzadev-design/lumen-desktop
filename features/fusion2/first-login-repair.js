// One-shot recovery for a freshly created installed account. Never migrate
// existing accounts, change the theme, or overwrite a non-distribution wallpaper.
(function () {
    /* LUMEN_FUSION2_PANEL_FACTORY */
    const cfg=ConfigFile("lumen-fusion2rc","General");
    const truth=v=>["true","1"].includes(String(v));
    if (!truth(cfg.readEntry("FirstLoginPending"))) {
        print("LUMEN_FIRST_LOGIN=not-pending"); return;
    }
    function finish(result) {
        cfg.writeEntry("FirstLoginPending",false);
        print("LUMEN_FIRST_LOGIN="+result);
    }
    const theme=String(ConfigFile("kdeglobals","KDE").readEntry("LookAndFeelPackage"));
    if (!["org.lumen.signature.desktop","org.lumen.fusion2.light.desktop"].includes(theme) ||
        ["false","0"].includes(String(cfg.readEntry("AutoSecondaryPanels")))) {
        finish("preserved"); return;
    }
    if (!Number.isInteger(screenCount) || screenCount<1) {
        print("LUMEN_FIRST_LOGIN=deferred"); return;
    }
    const desks=[];
    const imageGroup=["Wallpaper","org.kde.image","General"];
    const aurora="file:///usr/share/lumen/branding/aurora-dark.svg";
    function distroImage(image) {
        // The fresh-account marker and known stock panel are also required.
        // Never treat a path in the user's home or a remote URL as a default.
        return image==="" || image===aurora ||
            /^(?:file:\/\/)?\/usr\/share\/(?:wallpapers|backgrounds)\//.test(image);
    }
    for(let i=0;i<screenCount;i++) {
        const d=desktopForScreen(i);
        if(!d) { print("LUMEN_FIRST_LOGIN=deferred"); return; }
        if(d.wallpaperPlugin!=="org.kde.image") { finish("preserved"); return; }
        d.currentConfigGroup=imageGroup;
        const image=String(d.readConfig("Image",""));
        if(!distroImage(image)) { finish("preserved"); return; }
        d.currentConfigGroup=["LumenFusion2"];
        desks.push({d,image,seen:truth(d.readConfig("PanelProvisioned",false))});
    }
    const prefix="org.kde.plasma.";
    const types=p=>p.widgetIds.map(id=>p.widgetById(id).type);
    const matches=(p,want)=>types(p).join(",")===want.map(n=>prefix+n).join(",");
    function fusionPanel(p) {
        if(!Number.isInteger(p.screen)||p.screen<0||p.screen>=screenCount||
           p.location!=="bottom"||p.lengthMode!=="fill"||p.height!==48) return false;
        const want=["panelspacer","kickoff","icontasks","panelspacer"];
        if(p.screen===0) want.push("systemtray");
        want.push("digitalclock");
        if(!matches(p,want)) return false;
        const launcher=p.widgetById(p.widgetIds[1]);
        launcher.currentConfigGroup=["General"];
        return String(launcher.readConfig("icon",""))==="lumen-desktop";
    }
    function stockPanel(p) {
        if(p.screen!==0||p.location!=="bottom") return false;
        // Upstream Plasma defaultPanel: pager and marginsseparator can be
        // absent in a distributor variant; optional IME panel is recognized.
        let stock=false;
        for(const pager of [[],["pager"]])
            for(const separator of [[],["marginsseparator"]])
                for(const ime of [[],["kimpanel"]])
                    if(matches(p,["kickoff",...pager,"icontasks",...separator,...ime,
                                  "systemtray","digitalclock","showdesktop"])) stock=true;
        if(!stock) return false;
        const launcher=p.widgetById(p.widgetIds[0]);
        launcher.currentConfigGroup=["General"];
        const icon=String(launcher.readConfig("icon",""));
        return ["","start-here-kde","start-here","start-here-symbolic","fedora-logo-icon","fedora-logo"].includes(icon);
    }
    const old=panels().slice();
    const present=new Set(old.map(p=>p.screen));
    const alreadyFusion=old.length>0&&present.size===old.length&&old.every(fusionPanel);
    const stock=old.length===1&&stockPanel(old[0]);
    if(old.length>0&&!alreadyFusion&&!stock) { finish("preserved"); return; }
    // A provisioned desktop is not a blank first run. Respect removed panels.
    if(!alreadyFusion&&desks.some(x=>x.seen)) { finish("preserved"); return; }
    const made=[];
    try {
        for(let i=0;i<screenCount;i++)
            if(!alreadyFusion||(!present.has(i)&&!desks[i].seen))
                made.push(makeFusionPanel(i));
    } catch(error) {
        for(const p of made) { try { p.remove(); } catch(_) {} }
        print("LUMEN_FIRST_LOGIN=deferred"); return;
    }
    if(stock) for(const p of old) p.remove();
    for(const {d,image,seen} of desks) {
        // Native first-layout has already set Aurora; do not replace any
        // existing wallpaper on a desktop previously provisioned by Lumen.
        if(!seen && image!==aurora) {
            d.currentConfigGroup=imageGroup;
            d.writeConfig("Image",aurora);
        }
        d.currentConfigGroup=["LumenFusion2"];
        d.writeConfig("PanelProvisioned",true);
    }
    cfg.writeEntry("AutoSecondaryPanels",true);
    finish(alreadyFusion?"native-ready":"recovered");
})();
