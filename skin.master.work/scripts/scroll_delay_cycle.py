import xbmc, xbmcgui
DELAYS = [(3, "3 Seconds"), (5, "5 Seconds"), (7, "7 Seconds"), (10, "10 Seconds")]
cur = int(xbmc.getInfoLabel("Skin.String(masterwork.scroll.delay)") or "3")
pre = next((i for i, (val, _) in enumerate(DELAYS) if val == cur), 0)
idx = xbmcgui.Dialog().select("Masterwork Scroll Delay", [lbl for _, lbl in DELAYS], preselect=pre)
if idx >= 0:
    val, lbl = DELAYS[idx]
    xbmc.executebuiltin(f"Skin.SetString(masterwork.scroll.delay,{val})")
