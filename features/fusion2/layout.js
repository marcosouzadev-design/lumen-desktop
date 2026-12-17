// Explicit layout application / fresh profile: one native panel per logical screen.
// Replace old panels only after every new panel has been created successfully.
(function () {
    /* LUMEN_FUSION2_PANEL_FACTORY */
    if (!Number.isInteger(screenCount) || screenCount < 1)
        throw Error("Fusion 2: no logical screen");
    const old = panels().slice();
    const made = [];
    try {
        for (let i=0;i<screenCount;i++) made.push(makeFusionPanel(i));
    } catch (error) {
        for (const p of made) { try { p.remove(); } catch (_) {} }
        throw error;
    }
    for (const p of old) p.remove();
    print("LUMEN_FUSION2_LAYOUT=applied");
})();
