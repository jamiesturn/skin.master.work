import json, xbmc, xbmcgui
ITEMS = [("Default", "IBM Plex Serif (Default)"), ("iMWriting", "iMWriting"), ("iMWritingPropo", "iMWriting Proportional"), ("iMWritingMono", "iMWriting Mono"), ("Inter", "Inter")]
raw = xbmc.executeJSONRPC(json.dumps({"jsonrpc":"2.0","method":"Settings.GetSettingValue","params":{"setting":"lookandfeel.font"},"id":1}))
cur = json.loads(raw).get("result", {}).get("value", "Default")
pre = next((i for i, (fid, _) in enumerate(ITEMS) if fid == cur), 0)
idx = xbmcgui.Dialog().select("Skin Font", [lbl for _, lbl in ITEMS], preselect=pre)
if idx >= 0:
    fid, lbl = ITEMS[idx]
    xbmc.executebuiltin(f"Skin.SetString(masterwork.fontset,{fid})")
    xbmc.executebuiltin(f"Skin.SetString(masterwork.fontset.label,{lbl})")
    xbmc.executeJSONRPC(json.dumps({"jsonrpc":"2.0","method":"Settings.SetSettingValue","params":{"setting":"lookandfeel.font","value":fid},"id":1}))
    xbmc.sleep(150)
    xbmc.executebuiltin("SetFocus(2207)")
