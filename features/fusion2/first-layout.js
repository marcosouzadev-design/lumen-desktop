// New accounts only; never replace preexisting user panels or wallpaper.
(function () {
    if (panels().length !== 0) { print("LUMEN_FUSION2_DEFAULT=preserved"); return; }
    try {
        /* LUMEN_FUSION2_LAYOUT_BODY */
    } catch (error) {
        if (panels().length === 0) loadTemplate("org.kde.plasma.desktop.defaultPanel");
        print("LUMEN_FUSION2_DEFAULT=fallback "+String(error)); return;
    }
    for (let i=0;i<screenCount;i++) {
        const d=desktopForScreen(i);
        if (!d) throw Error("Missing desktop "+i);
        d.wallpaperPlugin="org.kde.image";
        d.currentConfigGroup=["Wallpaper","org.kde.image","General"];
        d.writeConfig("Image","file:///usr/share/lumen/branding/aurora-dark.svg");
    }
    print("LUMEN_FUSION2_DEFAULT=applied");
})();
