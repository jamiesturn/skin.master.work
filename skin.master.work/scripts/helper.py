# -*- coding: utf-8 -*-
"""MasterWork: one background helper for everything.

Before, every part had its own Python process (calendar, sport, updates, Tonight for you, poster colour,
subtitles). Each one costs memory, so now this single helper does all the jobs in turn:

  every ~0.25 s   poster colour (not in light mode)
  every 30 s      sport: refresh, reminders / switching / recording, the card on Home (only with TV channels)
  every 60 s      Tonight for you (works from its saved list; asks TMDB a few times a day)
  every 6 h       check for a new version of MasterWork
  (subtitles and skip intro moved to the video add-on in 1.37.0)

Started from Home.xml; a second start does nothing while the first one is running.

The slow jobs (they ask the internet) run one after another in a worker thread, so the poster colour
never waits for them. A small heartbeat thread tells a new start that this helper is still alive,
also while a job takes long. After a skin update (masterwork.helper.stop) this helper stops so the new one can start.
"""
import threading
import time

import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

HOME = xbmcgui.Window(10000)
RUNNING = "masterwork.helper"
STOP = "masterwork.helper.stop"


def log(text):
    xbmc.log(f"[skin.master.work] helper: {text}", xbmc.LOGINFO)


def cond(text):
    return xbmc.getCondVisibility(text)


def _update_screen_ratio():
    """masterwork.screen.ratio: 4:5, 1:1, 5:4, 4:3, 3:2, 16:10, 16:9, 17:9, 18:9, 19.5:9, 21:9, 32:9
    masterwork.screen.portrait: true for 4:5 or 1:1"""
    try:
        w = int(xbmc.getInfoLabel("System.ScreenWidth") or 0)
        h = int(xbmc.getInfoLabel("System.ScreenHeight") or 0)
        if w > 0 and h > 0:
            r = w / float(h)
            candidates = [
                ("4:5", 0.8), ("1:1", 1.0), ("5:4", 1.25), ("4:3", 4.0 / 3),
                ("3:2", 1.5), ("16:10", 1.6), ("16:9", 16.0 / 9),
                ("17:9", 17.0 / 9), ("18:9", 2.0), ("19.5:9", 19.5 / 9),
                ("21:9", 21.0 / 9), ("32:9", 32.0 / 9),
            ]
            best_label = min(candidates, key=lambda x: abs(x[1] - r))[0]
            HOME.setProperty("masterwork.screen.ratio", best_label)
            HOME.setProperty("masterwork.screen.portrait",
                             "true" if best_label in ("4:5", "1:1", "5:4") else "false")
    except Exception as error:  # noqa: BLE001
        log(f"screen ratio: {error}")


class Job:
    def __init__(self, name, every, first, func, when=None):
        self.name, self.every, self.func, self.when = name, every, func, when
        self.next = time.time() + first

    def maybe(self, now):
        if now < self.next:
            return
        self.next = now + self.every
        if self.when and not self.when():
            return
        try:
            self.func()
        except Exception as error:  # noqa: BLE001 - one job may fail, the helper goes on
            log(f"{self.name}: {error}")


def run():
    if HOME.getProperty(STOP):                      # right after a skin update: give the old helper a moment to stop
        waiter = xbmc.Monitor()
        for _ in range(20):
            if not HOME.getProperty(RUNNING) or waiter.waitForAbort(0.5):
                break
    last = HOME.getProperty(RUNNING)
    if last and time.time() - float(last) < 60:
        return
    log("started")
    class LibraryWatch(xbmc.Monitor):
        """2.1.17: the skin's own library rows (plugin://skin.master.work/) load again when the Kodi library changes:
        a new episode, a resume point or a watched mark (also when NLZiet or Videoland write them)."""
        def onNotification(self, sender, method, data):  # noqa: N802 - Kodi's name
            # 2.1.29: Kodi is closing - stop now. Kodi does not always tell this script's monitor (a script without an
            # add-on), and the helper kept running, so Kodi could not close and Home logged 'no focus' twice a second
            if method in ("System.OnQuit", "System.OnRestart"):
                quitting["v"] = True
                log(f"Kodi is closing ({method}) - stopping")
                return
            if method in ("VideoLibrary.OnUpdate", "VideoLibrary.OnScanFinished", "VideoLibrary.OnRemove", "VideoLibrary.OnCleanFinished"):
                fid = xbmc.getInfoLabel("System.CurrentControlId") or ""
                if fid.isdigit() and (8101 <= int(fid) <= 8115 or 8201 <= int(fid) <= 8215):
                    slot_idx = int(fid) % 100
                    psrc = HOME.getProperty(f"masterwork.slot.{slot_idx}.src") or ""
                    if psrc:
                        HOME.setProperty("masterwork.priority_src", psrc)
                HOME.setProperty("masterwork.lib.changed", f"{time.time():.0f}")

        def onScreensaverDeactivated(self):  # noqa: N802 - Kodi's name
            back_trace.update(home=False)                # 2.1.17: log the first seconds after the screensaver too
            log("screensaver off")

    class PlaybackResumeTracker(xbmc.Player):
        """Sync movie/episode/file resume points to VideoLibrary on pause/stop/end and refresh Continue Watching."""
        def __init__(self):
            super().__init__()
            self.active = {}

        def _capture_now(self):
            if not self.isPlayingVideo():
                return
            try:
                pos = float(self.getTime() or 0.0)
                tot = float(self.getTotalTime() or 0.0)
            except Exception:
                return
            if tot <= 0:
                return
            dbtype = (xbmc.getInfoLabel("VideoPlayer.DBType") or "").strip().lower()
            dbid = (xbmc.getInfoLabel("VideoPlayer.DBID") or "").strip()
            tmdb_id = (xbmc.getInfoLabel("VideoPlayer.UniqueID(tmdb)") or "").strip()
            imdb_id = (xbmc.getInfoLabel("VideoPlayer.UniqueID(imdb)") or "").strip()
            title = (xbmc.getInfoLabel("VideoPlayer.OriginalTitle") or xbmc.getInfoLabel("VideoPlayer.Title") or "").strip()
            year = (xbmc.getInfoLabel("VideoPlayer.Year") or "").strip()
            fpath = ""
            try:
                fpath = self.getPlayingFile() or ""
            except Exception:
                pass
            self.active = {
                "dbtype": dbtype, "dbid": dbid, "tmdb_id": tmdb_id, "imdb_id": imdb_id,
                "title": title, "year": year, "file": fpath, "pos": pos, "total": tot,
            }

        def _resolve_dbid(self, info):
            if info.get("dbid") and info["dbid"].isdigit() and int(info["dbid"]) > 0:
                return info.get("dbtype") or "movie", int(info["dbid"])
            title = (info.get("title") or "").strip()
            if not title:
                return "", 0
            try:
                year_int = int(str(info.get("year") or "0")[:4])
            except ValueError:
                year_int = 0
            req = {
                "jsonrpc": "2.0", "id": 1, "method": "VideoLibrary.GetMovies",
                "params": {"properties": ["title", "year", "uniqueid"]},
            }
            try:
                res = json.loads(xbmc.executeJSONRPC(json.dumps(req)))
                movies = ((res.get("result") or {}).get("movies") or [])
                for m in movies:
                    uids = m.get("uniqueid") or {}
                    if info.get("tmdb_id") and str(uids.get("tmdb") or "") == info["tmdb_id"]:
                        return "movie", int(m["movieid"])
                    if info.get("imdb_id") and str(uids.get("imdb") or "") == info["imdb_id"]:
                        return "movie", int(m["movieid"])
                    if m.get("title", "").strip().lower() == title.lower() and (not year_int or int(m.get("year") or 0) == year_int):
                        return "movie", int(m["movieid"])
            except Exception:
                pass
            return "", 0

        def _flush_resume(self, ended=False):
            info = dict(self.active)
            if not info or info.get("total", 0) <= 0:
                return
            pos = 0 if ended else int(info.get("pos") or 0)
            tot = int(info.get("total") or 0)
            if not ended and (pos < 60 or (tot > 0 and (pos / float(tot)) >= 0.92)):
                if tot > 0 and (pos / float(tot)) >= 0.92:
                    pos = 0
                    ended = True
                else:
                    return
            dbtype, dbid = self._resolve_dbid(info)
            if dbid > 0:
                if dbtype == "episode":
                    method = "VideoLibrary.SetEpisodeDetails"
                    params = {"episodeid": dbid, "resume": {"position": pos, "total": tot}}
                    if ended:
                        params["playcount"] = 1
                else:
                    method = "VideoLibrary.SetMovieDetails"
                    params = {"movieid": dbid, "resume": {"position": pos, "total": tot}}
                    if ended:
                        params["playcount"] = 1
                try:
                    xbmc.executeJSONRPC(json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}))
                except Exception:
                    pass
            if info.get("file") and not info["file"].startswith("plugin://"):
                try:
                    fb_path = xbmcvfs.translatePath("special://profile/addon_data/skin.master.work/resume_fallback.json")
                    fb = {}
                    if os.path.isfile(fb_path):
                        with open(fb_path, "r", encoding="utf-8") as fh:
                            fb = json.load(fh) or {}
                    if pos > 0:
                        fb[info["file"]] = {"position": pos, "total": tot, "at": int(time.time())}
                    else:
                        fb.pop(info["file"], None)
                    with open(fb_path, "w", encoding="utf-8") as fh:
                        json.dump(fb, fh)
                except Exception:
                    pass
            HOME.setProperty("masterwork.lib.changed", f"{time.time():.0f}")
            HOME.setProperty("masterwork.rows.dirty", str(time.time()))
            if ended:
                self.active = {}

        def onAVStarted(self):  # noqa: N802
            self._capture_now()
            fpath = self.active.get("file") or ""
            if fpath and not fpath.startswith("plugin://") and self.active.get("pos", 0) < 5:
                try:
                    fb_path = xbmcvfs.translatePath("special://profile/addon_data/skin.master.work/resume_fallback.json")
                    if os.path.isfile(fb_path):
                        with open(fb_path, "r", encoding="utf-8") as fh:
                            fb = json.load(fh) or {}
                        saved = fb.get(fpath)
                        if saved and int(saved.get("position") or 0) > 60:
                            self.seekTime(float(saved["position"]))
                except Exception:
                    pass

        def onPlayBackPaused(self):  # noqa: N802
            self._capture_now()
            self._flush_resume(ended=False)

        def onPlayBackStopped(self):  # noqa: N802
            self._flush_resume(ended=False)
            self.active = {}

        def onPlayBackEnded(self):  # noqa: N802
            self._flush_resume(ended=True)
            try:
                import recs
                threading.Thread(target=recs.rebuild, daemon=True).start()
            except Exception:
                pass

    player_tracker = PlaybackResumeTracker()

    def rebuild_basedon():
        import smart_scanner
        import recs
        smart_scanner.build_index(force=False)
        recs.rebuild()

    quitting = {"v": False}
    STATE_HOME_ROW = {"was_modal": False, "cid": 0, "slot": 0, "pos": 0}
    monitor = LibraryWatch()

    import foryou
    import tint
    import omdb
    import seasoninfo
    import bestep
    import views
    import mediaflags
    import rows
    import updater
    import scroll_delay
    import logocrop

    scroll_monitor = scroll_delay.run()
    sport_state = {}
    colour = tint.TintJob()
    logo_cropper = logocrop.LogoCropJob()
    subs = {"watcher": None}

    def sport():
        import sport_plan                           # only loaded on boxes with TV channels
        sport_plan.tick(sport_state, monitor)

    # calendar() removed — agenda_core.py deleted


    def maintenance():
        import maintenance as m
        m.auto()

    def auto_backup():
        if cond("!String.IsEmpty(Skin.String(masterwork.backup.auto.dir))"):
            import backup
            backup.auto_backup()

    def channel_filter():
        import xbmcvfs
        if xbmcvfs.exists("special://profile/addon_data/skin.master.work/channel_filter.json"):
            import channels
            channels.refresh()

    def youtube_fix():
        import ytfix
        ytfix.check()
        xbmc.executebuiltin(f'Skin.SetString(masterwork.ytfix.state,"{ytfix.label()}")')

    slow = [                                        # network work: in the worker thread
        Job("sport", 30, 15, sport, lambda: cond("Pvr.HasTVChannels")),
        Job("for you", 60, 20, foryou.update, lambda: not cond("Skin.HasSetting(masterwork.fy.off)")),
        Job("based on recs", 3 * 3600, 12, rebuild_basedon),

        Job("youtube fix", 3 * 3600, 25, youtube_fix, lambda: cond("System.HasAddon(plugin.video.youtube)")),   # trailers stopped at ~1:05 (ytfix.py)
        Job("update", 6 * 3600, 90, updater.check, lambda: not cond("Skin.HasSetting(masterwork.update.off)")),
        Job("auto backup", 3600, 600, auto_backup),         # a weekly backup into the folder you chose (checked every hour)
        Job("maintenance", 6 * 3600, 1500, maintenance, lambda: cond("Skin.HasSetting(masterwork.maint.auto)")),   # once a month
        Job("channel filter", 24 * 3600, 420, channel_filter),
    ]


    def lv_features():
        """No-op: the video add-on has been replaced by the skin's own code paths."""
        for _, prop in (("replay", "masterwork.lv.replay"), ("intro_mark", "masterwork.lv.intromark"),
                        ("credits_mark", "masterwork.lv.creditsmark")):
            HOME.clearProperty(prop)

    def fanart_tick():
        import fanartcycle                          # 3.0.26: the extra backgrounds on the info page take turns
        fanartcycle.tick()

    quick = [Job("video add-on", 300, 6, lv_features), Job("fanart cycle", 1, 3, fanart_tick)]
    stop = threading.Event()

    def beat():
        while not stop.wait(10):
            HOME.setProperty(RUNNING, f"{time.time():.1f}")

    def worker():
        while not stop.is_set() and not monitor.abortRequested() and not quitting["v"]:
            for job in slow:
                if stop.is_set():
                    break
                job.maybe(time.time())
            stop.wait(1)

    HOME.setProperty(RUNNING, f"{time.time():.1f}")
    HOME.clearProperty(STOP)
    _update_screen_ratio()
    threading.Thread(target=beat, daemon=True).start()
    threading.Thread(target=worker, daemon=True).start()
    threading.Thread(target=views.fast_loop, args=(monitor, stop), daemon=True).start()   # 3.0.21 (#44)
    threading.Thread(target=scroll_monitor.fast_loop, args=(monitor, stop), daemon=True).start()
    threading.Thread(target=rows.RowService(monitor, stop).run, daemon=True).start()     # 3.0.36: the rows of Home
    try:
        import watchdog                              # 2.1.35 (#22): writes to the log when Kodi stops reacting
        watchdog.Watchdog(stop).start()
    except Exception as error:  # noqa: BLE001
        log(f"watchdog: {error}")


    lost = {"n": 0, "last": 0}
    lost_settings = {"n": 0}
    rowstate = {"ok": {}, "memo": {}, "path": {}, "fresh": {}}
    ROW_ORDER = [(8090, 9988), (8091, 9989)] + [(base + n, marker + n) for n in range(1, 11) for base, marker in ((8100, 9900), (8200, 9910))]

    def top_row():
        """masterwork.toprow: the highest Home row on screen - Back from a row goes there (then to the menu)."""
        top = ""
        for cid, marker in ROW_ORDER:
            if cond(f"Control.IsVisible({marker}) + Integer.IsGreater(Container({cid}).NumItems,0)"):
                top = str(cid)
                break
        if HOME.getProperty("masterwork.toprow") != top:
            HOME.setProperty("masterwork.toprow", top)

    def home_on_top():
        """True when no dialog covers Home: from Python, Container(9000) means the window on top."""
        return cond("Window.IsActive(home) + !System.HasModalDialog + !System.HasVisibleModalDialog"
                    " + !Window.IsVisible(busydialog) + !Window.IsVisible(busydialognocancel) + !Window.IsVisible(contextmenu)")

    def rows_state(now):
        """masterwork.rowok.N: show Home row N even while its list is empty. Kodi only reads the list of a VISIBLE row, so a
        row hidden for being empty would never fill. A row is shown for a few seconds after its path changed (a tab
        switch), long enough for Kodi to read it. Nothing here pulses on a timer, so the rows do not jump."""
        if not cond("Window.IsActive(home)"):
            return
        # 2.1.3: with a dialog on top (loading circle, context menu) Container(9000) read from Python is that dialog:
        # the paths read empty and every row was flagged as new - look only when Home itself is on top
        if not home_on_top():
            return
        top_row()
        for n in range(1, 11):
            # 3.0.36: the rows service (rows.py) puts the rows of the tab in slots; a slot with a known count is never empty
            path = HOME.getProperty(f"masterwork.slot.{n}.path")
            if rowstate["path"].get(n) != path:
                rowstate["path"][n] = path
                rowstate["fresh"][n] = now + 4.0
            count = HOME.getProperty(f"masterwork.slot.{n}.count") + "|" + HOME.getProperty(f"masterwork.load.{n}")
            if path and count and rowstate.setdefault("count", {}).get(n) != count:   # (also when a lazy row starts)
                rowstate["count"][n] = count               # a new list: shown while Kodi reads it (not for ever: a
                rowstate["fresh"][n] = now + 4.0           # list that stays empty is hidden after 4 s)
            ok = bool(path) and now < rowstate["fresh"].get(n, 0)
            if rowstate["ok"].get(n) != ok:
                rowstate["ok"][n] = ok
                if ok:
                    HOME.setProperty(f"masterwork.rowok.{n}", "1")
                else:
                    HOME.clearProperty(f"masterwork.rowok.{n}")

    def pause_clean():
        """Paused with the player menu open (OK on a Shield): close the menu once no button was pressed for as long as the
        pause screen setting says, so the pause info (or the clean picture) can come. Not while a sub-menu is open."""
        if not cond("Window.IsActive(videoosd) + !Window.IsActive(subtitlesearch) + !Window.IsActive(contextmenu) + !Window.IsActive(selectdialog) + !Window.IsActive(MasterWork_PlayerInfo.xml) + !Window.IsActive(MasterWork_Subtitles.xml) + !Window.IsActive(osdvideosettings) + !Window.IsActive(osdaudiosettings) + !Window.IsActive(osdsubtitlesettings) + !Window.IsActive(sliderdialog) + !Window.IsActive(videobookmarks) + !Window.IsActive(numericinput)"):
            return
        # the menu goes when the pause screen would come: after the time of the setting (default 5 s); 'Off' keeps it
        if not cond("Player.Paused"):                       # playing: the setting 'Close the player menu by itself'
            secs = xbmc.getInfoLabel("Skin.String(masterwork.osdclose)")
            if secs.isdigit() and cond(f"System.IdleTime({secs}) + !Player.Seeking + !Player.Forwarding + !Player.Rewinding"):
                xbmc.executebuiltin("Dialog.Close(videoosd)")
            return
        choice = xbmc.getInfoLabel("Skin.String(masterwork.pauseinfo)")
        wait = {"clean3": 3, "clean5": 5, "clean10": 10, "": 5, "3": 3, "5": 5, "10": 10, "15": 15, "30": 30, "60": 60}.get(choice)
        if wait and cond(f"System.IdleTime({wait})"):
            xbmc.executebuiltin("Dialog.Close(videoosd)")

    settings_state = {"open": False, "since": 0.0, "counted": False}

    def addon_settings():
        """Add-on settings in three columns: remember which group is chosen and how many groups there are, for the
        tiles and the picture (the group buttons have the ids -100, -99, ...; the skin cannot ask for negative ids).
        2.1.28 (#22, Shield froze in an add-on's settings): the dialog is never touched while Kodi still builds it. The
        chosen group comes from Kodi's own info label; the groups are counted once, when the dialog has been open for
        1.5 seconds, and the window itself is not asked for its focus any more."""
        if xbmcgui.getCurrentWindowDialogId() != 10140:
            if settings_state["open"]:
                settings_state.update(open=False, counted=False)
                HOME.clearProperty("masterwork.as.cat")
                HOME.clearProperty("masterwork.as.count")
                HOME.clearProperty("masterwork.as.lv")
            return
        if not settings_state["open"]:
            settings_state.update(open=True, since=time.time(), counted=False)
            HOME.setProperty("masterwork.as.cat", "0")
            HOME.clearProperty("masterwork.as.lv")
            return
        if time.time() - settings_state["since"] < 1.5 or not cond("Window.IsActive(addonsettings)"):
            return
        if not settings_state["counted"]:
            settings_state["counted"] = True
            win = xbmcgui.Window(10140)
            count = 0
            for n in range(20):
                try:
                    win.getControl(-100 + n)
                except (RuntimeError, TypeError):
                    break
                count += 1
            HOME.setProperty("masterwork.as.count", str(count))
        fid = xbmc.getInfoLabel("System.CurrentControlID")
        try:
            fid = int(fid)
        except ValueError:
            return
        if -100 <= fid < -80 and HOME.getProperty("masterwork.as.cat") != str(fid + 100):
            HOME.setProperty("masterwork.as.cat", str(fid + 100))

    # 9340/9350/9360/9370 = existing panel rows; 9401–9420 = Playlists tile grid
    HOME_FOCUS_IDS = {9000, 9095, 9100, 9901, 9902, 9903, 9904, 9905, 9906, 9907, 9908, 9909, 9910, 9911, 9912, 9988, 9989,
                      8090, 8091, 8101, 8102, 8103, 8104, 8105, 8106, 8107, 8108, 8109, 8110, 8111, 8112,
                      8201, 8202, 8203, 8204, 8205, 8206, 8207, 8208, 8209, 8210, 8211, 8212,
                      9340, 9350, 9360, 9370, *range(9401, 9441)}

    # Focus-bounce guard range: 9340–9420 covers all MasterWorkPanel playlist buttons.
    # When focus is here, skip bounce detection, focus routing, and art-fetch ticks
    # to prevent OOM crashes from repeated poster loads.
    _NAV_FOCUS_RANGE = range(9340, 9441)

    def _is_nav_focus(fid):
        """Return True if *fid* is inside the nav-focus guard range."""
        return fid in _NAV_FOCUS_RANGE

    def home_focus():
        """Home without any focus (for example OK on the Home tab while it has no rows yet, or after closing the setup
        assistant on a new installation): nothing reacts to the remote any more. Give the focus back to the menu."""
        if not cond("Window.IsActive(home) + !System.HasVisibleModalDialog + !Window.IsVisible(contextmenu)"):
            lost["n"] = 0
            return
        try:
            fid = HOME.getFocusId()
        except RuntimeError:
            fid = 0
        stuck = fid == 0 or (fid == 9100 and not cond("Control.IsVisible(9991)"))
        # Defensive: skip all focus routing while on nav buttons to prevent OOM from bounce loops.
        if _is_nav_focus(fid):
            lost["last"] = fid
            lost["n"] = 0
            return
        if not stuck:
            lost["last"] = fid                       # where you were on Home, for when it comes back without focus
        lost["n"] = lost["n"] + 1 if stuck else 0
        if lost["n"] >= 2:
            lost["n"] = 0
            row = HOME.getProperty("masterwork.row")
            last = lost["last"]
            if last and cond(f"Control.IsVisible({last})") and last in HOME_FOCUS_IDS:
                # 2.1.35: back where you were when you left Home (the side menu, or the tiles of the Settings tab, #22):
                # 2.1.37: not only the menu - the Settings tab's tiles (9350) were sent to a row you could not see
                xbmc.executebuiltin(f"SetFocus({last})")
                log(f"Home had no focus - back to {last} (you were there)")
            # a mouse or a tap on an empty spot also leaves Home without focus (issue #13): then go back to the row you
            # were on, so the side menu does not open by itself; only without such a row back to the menu
            elif row.isdigit() and cond(f"Control.IsVisible({row}) + Integer.IsGreater(Container({row}).NumItems,0)"):
                # 2.1.35: MasterWork put the focus there, not you: no poster trailer until you pick a card yourself
                HOME.setProperty("masterwork.trailer.hold", "1")
                xbmc.executebuiltin(f"SetFocus({row})")
                log(f"Home had no focus - back to row {row}")
            else:
                # 2.1.19 (#22): no row with tiles to go back to - straight to the side menu (focusing the empty rows
                # did nothing and left the remote dead)
                if cond("Window.IsActive(6)"):
                    xbmc.executebuiltin("SetFocus(9000)")
                    log("Home had no focus - back to the menu")

    def settings_focus():
        """2.1.33 (#22): back in the Settings menu (Settings.xml) the category list sometimes can't take the focus on a
        Shield ('Control 9000 in window 10004 ... can't'); then the remote does nothing until Back. Put it back."""
        if not cond("Window.IsActive(settings) + !System.HasVisibleModalDialog + !Window.IsVisible(contextmenu)"):
            lost_settings["n"] = 0
            return
        stuck = not xbmc.getInfoLabel("System.CurrentControlID")
        lost_settings["n"] = lost_settings["n"] + 1 if stuck else 0
        if lost_settings["n"] >= 2:
            lost_settings["n"] = 0
            xbmc.executebuiltin("SetFocus(9000)")
            log("Settings had no focus - back to the list")

    started_as = {"v": xbmcaddon.Addon("skin.master.work").getAddonInfo("version"), "t": time.time()}

    def updated():
        """Kodi updated the skin by itself (not through MasterWork's own update button): start the new helper code."""
        if time.time() - started_as["t"] < 30:
            return False
        started_as["t"] = time.time()
        try:
            now_v = xbmcaddon.Addon("skin.master.work").getAddonInfo("version")
        except Exception:  # noqa: BLE001
            return False
        if now_v and now_v != started_as["v"]:
            log(f"skin updated by Kodi ({started_as['v']} -> {now_v}) - starting the new helper")
            HOME.setProperty(STOP, "1")
            xbmc.executebuiltin("RunScript(special://skin/scripts/startup.py)")
            return True
        return False

    back_trace = {"home": False, "t": 0.0, "last": ""}

    def home_return_trace():
        """2.1.15 (Home slow or stuck after a menu): for 12 seconds after you come back to Home, write to the log what has
        the focus and which rows are ready - only when it changes, so a log shows what happened on that box."""
        on_home = cond("Window.IsActive(home)")
        # Skip logging while focus is on nav buttons (prevents noise during bounce loops).
        if on_home:
            try:
                _fid = HOME.getFocusId()
            except RuntimeError:
                _fid = 0
            if _is_nav_focus(_fid):
                return
        if on_home and not back_trace["home"]:
            back_trace.update(t=time.time(), last="")
        back_trace["home"] = on_home
        if not on_home or time.time() - back_trace["t"] > 12:
            return
        rows = [str(cid) for cid in (8101, 8201, 8102, 8202, 8103, 8203) if cond(f"Integer.IsGreater(Container({cid}).NumItems,0)")]
        state = (f"window {xbmc.getInfoLabel('System.CurrentWindow')}, focus {xbmc.getInfoLabel('System.CurrentControlID') or '-'}, "
                 f"menu {xbmc.getInfoLabel('Container(9000).CurrentItem')}, screensaver {int(cond('System.ScreenSaverActive'))}, "
                 f"rows {'/'.join(rows) or 'none'}, busy {int(cond('Window.IsVisible(busydialog) | Window.IsVisible(busydialognocancel)'))}, "
                 f"dialog {int(cond('System.HasVisibleModalDialog'))}")
        if state != back_trace["last"]:
            back_trace["last"] = state
            log(f"back on Home +{time.time() - back_trace['t']:.1f}s: {state}")

    trailer = {"t": None}

    def trailer_service():
        """2.1.20: the poster trailers (trailers.py) run inside the helper instead of in a Python process of their own:
        one process less in memory, and no Python start every time Home opens. Started as soon as the setting is on."""
        if (trailer["t"] and trailer["t"].is_alive()) or not cond("Skin.HasSetting(masterwork.trailers.menu)"):
            return
        import trailers
        if trailers.running():                       # a trailers.py of an older MasterWork still runs: let it be
            return

        def go():                                    # made in its own thread, so Kodi's player callbacks arrive there
            trailers.Trailers(stop).run()
        trailer["t"] = threading.Thread(target=go, daemon=True)
        trailer["t"].start()

    try:
        while not monitor.abortRequested() and not quitting["v"]:
            _update_screen_ratio()
            try:
                home_return_trace()
                trailer_service()
            except Exception as error:  # noqa: BLE001
                log(f"home trace: {error}")
            if HOME.getProperty(STOP) or updated():
                log("skin updated - making way for the new helper")
                break
            # 3.0.4 (#37): another skin was chosen. The helper kept running there until Kodi restarted: it set MasterWork's
            # view numbers in that skin's lists (a season list in List instead of Poster) and moved its focus. Stop,
            # and take MasterWork's keymaps away so that skin has Kodi's normal OK, menu key and Back.
            if xbmc.getSkinDir() != "skin.master.work":
                try:
                    import keymap
                    keymap.remove_all()
                except Exception as error:  # noqa: BLE001
                    log(f"keymaps: {error}")
                log(f"another skin ({xbmc.getSkinDir()}) - stopping")
                break
            now = time.time()
            if cond("Player.HasVideo"):
                # a video plays: keep the box as quiet as possible (Dolby Vision FEL on small boxes needs all of it).
                # Only the score in the TV player and closing the player menu; everything else waits until it stops.
                for job in quick:
                    if job.name == "live sport":
                        job.maybe(now)
                try:
                    pause_clean()
                except Exception as error:  # noqa: BLE001
                    log(f"pause clean: {error}")
                if monitor.waitForAbort(1) or quitting["v"]:
                    break
                continue
            for job in quick:
                job.maybe(now)
            try:
                rows_state(now)
            except Exception as error:  # noqa: BLE001
                log(f"rows: {error}")
            try:
                home_focus()
                settings_focus()
            except Exception as error:  # noqa: BLE001
                log(f"focus: {error}")
            try:
                omdb.list_tick()                     # Rotten Tomatoes / Metacritic of the title under the cursor
            except Exception as error:  # noqa: BLE001
                log(f"omdb: {error}")

            try:
                omdb.home_tick()                     # 2.1.3: the same scores for the title under the cursor on Home
                seasoninfo.tick()                    # 2.1.3: episodes left in the season, premiere / finale
                bestep.tick()                        # 3.0.10: the best episode of the season in the list
            except Exception as error:  # noqa: BLE001
                log(f"home extra: {error}")
            # views.tick() (the view you chose, for every folder of that kind, issue #5) runs in its own quick thread
            try:
                mediaflags.tick()                    # flags of the title under the cursor in the lists (issue #9)
            except Exception as error:  # noqa: BLE001
                log(f"media flags: {error}")
            try:
                addon_settings()                     # the chosen group in the add-on settings (three columns)
            except Exception as error:  # noqa: BLE001
                log(f"add-on settings: {error}")
            try:
                pause_clean()                        # "Clean picture" when paused: the player menu goes too (issue #4)
            except Exception as error:  # noqa: BLE001
                log(f"pause clean: {error}")
            fast = colour.tick() or settings_state["open"]      # quick while the add-on settings are open
            try:
                logo_cropper.tick()
            except Exception as error:  # noqa: BLE001
                log(f"logocrop: {error}")
            try:
                if cond("Window.IsActive(home)"):
                    _modal_now = cond("System.HasActiveModalDialog")
                    _fid_now = xbmc.getInfoLabel("System.CurrentControlID") or ""
                    if not _modal_now and _fid_now.isdigit() and (8101 <= int(_fid_now) <= 8115 or 8201 <= int(_fid_now) <= 8215):
                        _cur_cid = int(_fid_now)
                        _cur_slot = _cur_cid % 100
                        _cur_item = xbmc.getInfoLabel(f"Container({_cur_cid}).CurrentItem") or "1"
                        STATE_HOME_ROW["cid"] = _cur_cid
                        STATE_HOME_ROW["slot"] = _cur_slot
                        STATE_HOME_ROW["pos"] = max(0, int(_cur_item) - 1) if _cur_item.isdigit() else 0
                    if STATE_HOME_ROW["was_modal"] and not _modal_now and STATE_HOME_ROW["cid"] > 0:
                        _target_cid = STATE_HOME_ROW["cid"]
                        _target_slot = STATE_HOME_ROW["slot"]
                        _target_pos = STATE_HOME_ROW["pos"]
                        _vis_before = 0
                        for _s in range(1, _target_slot):
                            if cond(f"Control.IsVisible({8100 + _s}) | Control.IsVisible({8200 + _s})"):
                                _vis_before += 1
                        _gl = "9101" if cond("Control.IsVisible(9101)") else "9100"
                        xbmc.executebuiltin(f"SetFocus({_gl})")
                        if _vis_before > 0:
                            xbmc.executebuiltin(f"Control.Move({_gl},{_vis_before})")
                        xbmc.executebuiltin(f"SetFocus({_target_cid},{_target_pos},absolute)")
                    STATE_HOME_ROW["was_modal"] = _modal_now
            except Exception as error:  # noqa: BLE001
                log(f"home row restore: {error}")
            # nobody pressed a button for half a minute: look around less often (small boxes)
            pause = 0.25 if fast else (2.5 if cond("System.IdleTime(30)") else 1)
            if monitor.waitForAbort(pause) or quitting["v"]:
                break
    finally:
        stop.set()
        colour.save()
        HOME.clearProperty(RUNNING)
        HOME.clearProperty(STOP)
    log("stopped")



class working_overlay:
    """Context manager showing modal input-blocking Custom_1121_WorkingOverlay.xml while long work runs."""
    def __init__(self, text="Working…"):
        self.text = text

    def __enter__(self):
        HOME.setProperty("masterwork.working.text", self.text)
        xbmc.executebuiltin("ActivateWindow(1121)")
        return self

    def __exit__(self, *_exc):
        xbmc.executebuiltin("Dialog.Close(1121,true)")
        HOME.clearProperty("masterwork.working.text")
        return False


def restore_home_row():
    """Immediately scroll Home vertical grouplist (9100/9101) back to Window(home).Property(masterwork.row)."""
    xbmc.sleep(30)
    if not cond("Window.IsActive(home)") or cond("System.HasActiveModalDialog"):
        return
    row_str = (HOME.getProperty("masterwork.row") or "").strip()
    if not row_str.isdigit():
        return
    target_cid = int(row_str)
    if not (8101 <= target_cid <= 8115 or 8201 <= target_cid <= 8215 or 8301 <= target_cid <= 8315 or 8401 <= target_cid <= 8415):
        return
    slot = target_cid % 100
    cur_item = xbmc.getInfoLabel(f"Container({target_cid}).CurrentItem") or "1"
    pos = max(0, int(cur_item) - 1) if cur_item.isdigit() else 0

    first_cid = 0
    vis_steps = 0
    for s in range(1, 16):
        cands = (8300 + s, 8400 + s) if cond("String.IsEqual(Window(Home).Property(masterwork.screen.portrait),true)") else (8100 + s, 8200 + s)
        vis_c = next((c for c in cands if cond(f"Control.IsVisible({c})")), 0)
        if vis_c:
            if first_cid == 0:
                first_cid = vis_c
            if s < slot:
                vis_steps += 1
    if first_cid and vis_steps > 0:
        xbmc.executebuiltin(f"SetFocus({first_cid},0,absolute)")
        for _ in range(vis_steps):
            xbmc.executebuiltin("Action(Down)")
    xbmc.executebuiltin(f"SetFocus({target_cid},{pos},absolute)")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "restorerow":
        restore_home_row()
    else:
        run()
