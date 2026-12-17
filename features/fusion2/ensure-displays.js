// Additional screens, triggered by a bounded user-session oneshot.
// Never replace/relocate an existing panel, overwrite a chosen wallpaper, or
// recreate a panel that the user removed from a previously provisioned desktop.
(function () {
    /* LUMEN_FUSION2_PANEL_FACTORY */
    const enabled=String(ConfigFile("lumen-fusion2rc","General").readEntry("AutoSecondaryPanels"));
    if (enabled!=="true" && enabled!=="1") { print("LUMEN_DISPLAYS=disabled"); return; }
    const lnf=String(ConfigFile("kdeglobals","KDE").readEntry("LookAndFeelPackage"));
    if (!["org.lumen.signature.desktop","org.lumen.fusion2.light.desktop"].includes(lnf)) {
        print("LUMEN_DISPLAYS=foreign-theme"); return;
    }
    const existing=panels().slice();
    let pending=false;
    for (let i=0;i<screenCount;i++) {
        const d=desktopForScreen(i);
        if (!d) { pending=true; continue; }
        d.currentConfigGroup=["LumenFusion2"];
        const seen=String(d.readConfig("PanelProvisioned",false));
        if (seen==="true" || seen==="1") continue;
        if (!existing.some(p=>p.screen===i)) makeFusionPanel(i);
        // The default wallpaper package covers empty Image settings; also
        // populate the native image containment when first seeing this screen.
        if (d.wallpaperPlugin==="org.kde.image") {
            d.currentConfigGroup=["Wallpaper","org.kde.image","General"];
            if (!String(d.readConfig("Image","")))
                d.writeConfig("Image","file:///usr/share/lumen/branding/aurora-dark.svg");
        }
        d.currentConfigGroup=["LumenFusion2"];
        d.writeConfig("PanelProvisioned",true);
    }
    print(pending ? "LUMEN_DISPLAYS=deferred" : "LUMEN_DISPLAYS=ok");
})();
