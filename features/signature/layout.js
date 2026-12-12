// Lumen Signature. One panel pair on primary screen, including multi-display sessions.
(function () {
    const required = ["kickoff", "appmenu", "panelspacer", "systemtray", "digitalclock", "icontasks", "trash"]
        .map(name => "org.kde.plasma." + name);
    if (!Number.isInteger(screenCount) || screenCount < 1) throw new Error("Lumen Signature: no active display.");
    if (required.some(name => !knownWidgetTypes.includes(name))) {
        throw new Error("Lumen Signature: required Plasma widgets missing; existing panels preserved.");
    }
    const existing = panels().slice();
    const created = [];
    function add(panel, name) {
        const widget = panel.addWidget("org.kde.plasma." + name);
        if (!widget || widget.type !== "org.kde.plasma." + name) throw new Error("Widget unavailable: " + name);
        return widget;
    }
    try {
        const top = new Panel;
        created.push(top);
        top.screen = 0;
        top.location = "top";
        top.height = 32;
        top.lengthMode = "fill";
        add(top, "kickoff");
        add(top, "appmenu");
        add(top, "panelspacer").writeConfig("expanding", true);
        add(top, "systemtray");
        add(top, "digitalclock");
        const dock = new Panel;
        created.push(dock);
        dock.screen = 0;
        dock.location = "bottom";
        dock.height = 56;
        dock.alignment = "center";
        dock.lengthMode = "fit";
        const tasks = add(dock, "icontasks");
        tasks.currentConfigGroup = ["General"];
        const launchers = ["preferred://browser", "preferred://filemanager"];
        if (applicationExists("systemsettings.desktop")) launchers.push("applications:systemsettings.desktop");
        if (applicationExists("lumen-center.desktop")) launchers.push("applications:lumen-center.desktop");
        tasks.writeConfig("launchers", launchers);
        add(dock, "trash");
    } catch (err) {
        for (const p of created) { try { p.remove(); } catch (_) {} }
        throw err;
    }
    // Only replace original panels once the new panels and widgets exist.
    for (const p of existing) p.remove();
    print("LUMEN_SIGNATURE_LAYOUT=applied");
})();
