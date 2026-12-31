# -*- coding: utf-8 -*-
"""Load special://skin/patch notes.txt into Window(home) and open Custom_1122_PatchNotes.xml."""
import xbmc
import xbmcgui
import xbmcvfs

HOME = xbmcgui.Window(10000)
PATH = "special://skin/patch notes.txt"

def main():
    text = ""
    try:
        with xbmcvfs.File(PATH) as fh:
            raw = fh.read()
            if isinstance(raw, bytes):
                raw = raw.decode("utf-8", errors="replace")
            text = (raw or "").strip()
    except Exception:
        text = ""
    if not text:
        text = "No patch notes available."
    HOME.setProperty("masterwork.patchnotes", text)
    xbmc.executebuiltin("ActivateWindow(1122)")

if __name__ == "__main__":
    main()
