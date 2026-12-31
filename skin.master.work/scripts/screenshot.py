# -*- coding: utf-8 -*-
"""Hide all OSD overlays for 2 seconds, capture a clean screenshot to addon_data/screenshots/, and restore OSD."""
import datetime
import os
import xbmc
import xbmcgui
import xbmcvfs

HOME = xbmcgui.Window(10000)
SHOT_DIR = "special://profile/addon_data/skin.master.work/screenshots/"

def main():
    real_dir = xbmcvfs.translatePath(SHOT_DIR)
    os.makedirs(real_dir, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    out_file = os.path.join(real_dir, f"screenshot_{ts}.png")

    HOME.setProperty("masterwork.screenshotmode", "1")
    xbmc.executebuiltin("Dialog.Close(videoosd,true)")
    xbmc.executebuiltin("Dialog.Close(seekbar,true)")
    xbmc.executebuiltin("Dialog.Close(fullscreeninfo,true)")

    monitor = xbmc.Monitor()
    try:
        if monitor.waitForAbort(2.0):
            return
        xbmc.executebuiltin(f'TakeScreenshot("{out_file}",false)')
        monitor.waitForAbort(0.25)
    finally:
        HOME.clearProperty("masterwork.screenshotmode")
        if xbmc.getCondVisibility("Player.HasVideo"):
            xbmc.executebuiltin("ActivateWindow(videoosd)")
        xbmcgui.Dialog().notification("MasterWork", f"Screenshot saved ({os.path.basename(out_file)})", xbmcgui.NOTIFICATION_INFO, 3000)

if __name__ == "__main__":
    main()
