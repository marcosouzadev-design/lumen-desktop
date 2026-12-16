// Fusion 2 candidate: native Plasma panel; existing panels replaced only after creation.
(function () {
    const prefix = "org.kde.plasma.";
    const required = ["panelspacer","kickoff","icontasks","systemtray","digitalclock"];
    if (!Number.isInteger(screenCount) || screenCount < 1 ||
        required.some(n => !knownWidgetTypes.includes(prefix+n)))
        throw Error("Fusion 2: required display/widgets unavailable");
    const old = panels().slice();
    let panel;
    function add(name) {
        const w = panel.addWidget(prefix+name);
        if (!w || w.type !== prefix+name) throw Error("Missing "+name);
        w.currentConfigGroup=["General"];
        return w;
    }
    try {
        panel = new Panel;
        panel.screen=0;
        panel.location="bottom";
        panel.height=48;
        panel.lengthMode="fill";
        panel.alignment="center";
        panel.floating=false;
        add("panelspacer").writeConfig("expanding",true);
        // Native Kickoff: no additional resident process or private QML fork.
        // Values from the upstream Kickoff General KConfig schema.
        const superMenu=add("kickoff");
        for (const [key,value] of Object.entries({
            icon:"lumen-desktop", menuLabel:"",
            appNameFormat:0, favoritesDisplay:0, applicationsDisplay:1,
            alphaSort:true, primaryActions:3, showActionButtonCaptions:true,
            compactMode:false, switchCategoryOnHover:false, pin:false
        })) superMenu.writeConfig(key,value);
        // Favorites themselves use KDE's distro-default mechanism; do not
        // directly rewrite the user's KActivities database.
        const tasks=add("icontasks");
        const apps=["preferred://browser","preferred://filemanager"];
        for (const name of ["lumen-center.desktop","systemsettings.desktop"])
            if (applicationExists(name)) apps.push("applications:"+name);
        tasks.writeConfig("launchers",apps);
        add("panelspacer").writeConfig("expanding",true);
        add("systemtray");
        add("digitalclock");
    } catch (error) {
        if (panel) { try { panel.remove(); } catch (_) {} }
        throw error;
    }
    for (const p of old) p.remove();
    print("LUMEN_FUSION2_LAYOUT=applied");
})();
