// First-start native Plasma layout. Never replace preexisting panels here.
(function () {
    if (panels().length !== 0) {
        print("LUMEN_DEFAULT_LAYOUT=preserved");
        return;
    }
    try {
        // Generated at staging from the previously tested Signature script.
        /* LUMEN_LAYOUT_BODY */
    } catch (error) {
        print("LUMEN_DEFAULT_LAYOUT=fallback " + String(error));
        if (panels().length === 0) loadTemplate("org.kde.plasma.desktop.defaultPanel");
        return;
    }
    // First layout only; never override wallpapers of existing users.
    try {
        for (let i = 0; i < screenCount; i++) {
            const desktop = desktopForScreen(i);
            if (!desktop) throw Error("Missing desktop for screen " + i);
            desktop.wallpaperPlugin = "org.kde.image";
            desktop.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
            desktop.writeConfig("Image", "file:///usr/share/lumen/branding/aurora-dark.svg");
        }
        print("LUMEN_DEFAULT_WALLPAPER=applied");
    } catch (error) {
        print("LUMEN_DEFAULT_WALLPAPER=failed " + String(error));
    }
    print("LUMEN_DEFAULT_LAYOUT=applied");
})();
