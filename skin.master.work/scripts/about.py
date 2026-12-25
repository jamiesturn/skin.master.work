"""About MasterWork: version, what it is, credits and where to find it - in one pop-up."""
import xbmc
import xbmcgui

HEADING = "MasterWork " + xbmc.getInfoLabel("System.AddonVersion(skin.master.work)")
nl = xbmc.getLanguage(xbmc.ISO_639_1) == "nl"
lines = [
    xbmc.getLocalizedString(31174),
    "",
    f"Kodi {xbmc.getInfoLabel('System.BuildVersionShort')}",
    "Skin: MasterWork " + xbmc.getInfoLabel("System.AddonVersion(skin.master.work)"),

    "",
    ("Code, nieuws en hulp: " if nl else "Code, news and help: ") + "https://github.com/djdirty60/MasterWork",
    "",
    xbmc.getLocalizedString(31501),
    ("Licenties en naamsvermelding vind je onder Hulp en info > Licenties." if nl else "Licences and credits are under Help and info > Licences."),
]
xbmcgui.Dialog().textviewer(HEADING, "\n".join(lines))
