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
    print("LUMEN_DEFAULT_LAYOUT=applied");
})();
