# -*- coding: utf-8 -*-
"""MasterWork: frame-accurate startup intro synced to intro.wav via monotonic deadlines."""
import time
import wave
import xbmc
import xbmcgui
import xbmcvfs

HOME = xbmcgui.Window(10000)
WAV_PATH = xbmcvfs.translatePath("special://skin/media/sounds/intro.wav")

def _wav_duration(path, fallback=5.48):
    try:
        with wave.open(path, "rb") as wf:
            frames = wf.getnframes()
            rate = wf.getframerate()
            if rate > 0:
                return frames / float(rate)
    except Exception:
        pass
    return fallback

RUN_ID = str(time.monotonic_ns())
HOME.setProperty("masterwork.intro.run", RUN_ID)
HOME.setProperty("masterwork.intro.step", "1")
HOME.setProperty("masterwork.intro.go", "1")

monitor = xbmc.Monitor()
audio_dur = _wav_duration(WAV_PATH)
t0 = time.monotonic()

if not xbmc.getCondVisibility("Skin.HasSetting(masterwork.introsound.off)"):
    xbmc.playSFX(WAV_PATH, False)

# Cumulative beat offsets locked to t0 so scheduling jitter never accumulates
BEATS = (
    (0.440, "0"),
    (0.480, "2"),
    (1.560, "0"),
    (1.600, "3"),
    (2.600, "4"),
    (3.520, "0"),
    (3.560, "5"),
)

aborted = False
for offset_sec, next_step in BEATS:
    remaining = (t0 + offset_sec) - time.monotonic()
    if remaining > 0 and monitor.waitForAbort(remaining):
        aborted = True
        break
    if not xbmc.getCondVisibility("Window.IsActive(startup)") or HOME.getProperty("masterwork.intro.run") != RUN_ID:
        aborted = True
        break
    HOME.setProperty("masterwork.intro.step", next_step)

end_offset = max(6.000, audio_dur + 0.520)
remaining_end = (t0 + end_offset) - time.monotonic()
if not aborted and remaining_end > 0 and monitor.waitForAbort(remaining_end):
    aborted = True

if aborted:
    try:
        xbmc.stopSFX()
    except Exception:
        pass
elif xbmc.getCondVisibility("Window.IsActive(startup)") and HOME.getProperty("masterwork.intro.run") == RUN_ID:
    xbmc.executebuiltin("CancelAlarm(masterworkintrosafe,true)")
    xbmc.executebuiltin("ReplaceWindow(%s)" % (xbmc.getInfoLabel("System.StartupWindow") or "home"))

if HOME.getProperty("masterwork.intro.run") == RUN_ID:
    HOME.clearProperty("masterwork.intro.go")
    HOME.clearProperty("masterwork.intro.step")
    HOME.clearProperty("masterwork.intro.run")
