// Shared native panel construction. Only the primary panel hosts the system tray.
function makeFusionPanel(screen) {
    const prefix = "org.kde.plasma.";
    const required = ["panelspacer","kickoff","icontasks","digitalclock"];
    if (screen === 0) required.push("systemtray");
    if (!Number.isInteger(screen) || screen < 0 || screen >= screenCount ||
        required.some(n => !knownWidgetTypes.includes(prefix+n)))
        throw Error("Fusion 2: required display/widgets unavailable");
    let p;
    function add(name) {
        const w = p.addWidget(prefix+name);
        if (!w || w.type !== prefix+name) throw Error("Missing "+name);
        w.currentConfigGroup=["General"];
        return w;
    }
    try {
        p = new Panel;
        p.screen=screen;
        p.location="bottom";
        p.height=48;
        p.lengthMode="fill";
        p.alignment="center";
        p.floating=false;
        add("panelspacer").writeConfig("expanding",true);
        const superMenu=add("kickoff");
        for (const [key,value] of Object.entries({
            icon:"lumen-desktop", menuLabel:"",
            appNameFormat:0, favoritesDisplay:0, applicationsDisplay:1,
            alphaSort:true, primaryActions:3, showActionButtonCaptions:true,
            compactMode:false, switchCategoryOnHover:false, pin:false
        })) superMenu.writeConfig(key,value);
        const tasks=add("icontasks");
        const apps=["preferred://browser","preferred://filemanager"];
        for (const name of ["lumen-center.desktop","systemsettings.desktop"])
            if (applicationExists(name)) apps.push("applications:"+name);
        tasks.writeConfig("launchers",apps);
        add("panelspacer").writeConfig("expanding",true);
        if (screen === 0) add("systemtray");
        add("digitalclock");
        return p;
    } catch (error) {
        if (p) { try { p.remove(); } catch (_) {} }
        throw error;
    }
}
