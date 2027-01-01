import os
from datetime import datetime
from time import localtime, strftime

from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.MenuList import MenuList
from Components.Sources.Event import Event as EpgEventSource
from enigma import (  # type: ignore
    RT_HALIGN_LEFT,
    RT_VALIGN_CENTER,
    eEPGCache,
    eListboxPythonMultiContent,
    ePicLoad,
    eServiceCenter,
    eTimer,
    gFont,
)
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen
from Tools.Directories import fileExists

from . import _
from .api_config import cfg
from .Css_Substitute import CssTitleSubstituteScreen
from .res_utils import get_adapted_skin, scale_coord
from .skin_data import EPGInfoScreen_1_skin, EPGInfoScreen_2_skin

# -------------------------------------------------------------
# Development Logger
# -------------------------------------------------------------
LOG_FILE = "/tmp/csslog/ccc_epg_info.log"


def write_log(message):
    try:
        with open(LOG_FILE, "a") as f:
            f.write("[{}] {}\n".format(
                datetime.now().strftime('%H:%M:%S'), message))
    except Exception:
        pass

# -------------------------------------------------------------
# Helper function to find standard Picons
# -------------------------------------------------------------


def getPiconPath(service_str):
    from Components.Renderer.Picon import getPiconName
    try:
        picon = getPiconName(service_str)
        if picon and fileExists(picon):
            return picon
    except Exception:
        pass

    try:
        ref_str = service_str.replace(':', '_')
        ref_str = ref_str.removesuffix('_')
        picon = "/usr/share/enigma2/picon/" + ref_str + ".png"
        if fileExists(picon):
            return picon
    except Exception:
        pass
    return None

# =============================================================
# MASTER LOGIC CLASS
# =============================================================


class EPGInfoScreenBase(Screen):
    def __init__(self, session, service=None):
        Screen.__init__(self, session)
        self.service = service

        write_log("=====================================================")
        write_log("EPGInfoScreen opened for service: {}".format(
            service.toString() if service else 'None'))

        self["Event"] = EpgEventSource()
        self["channel_name"] = Label("")
        self["version_label"] = Label("EPG Info v2.3.0")
        self["right_panel"] = Label()
        self["left_panel"] = Label()
        self["epg_title"] = Label("Loading EPG...")

        self["key_red"] = Label(_("Exit"))
        self["key_green"] = Label(_("Substitute"))
        self["key_yellow"] = Label(_("Del Info"))
        self["key_blue"] = Label(_("Prime"))
        self["key_menu"] = Label(_("Setup"))
        self["key_info"] = Label(_("Event Info"))

        if self.service:
            info = eServiceCenter.getInstance().info(self.service)
            if info:
                self["channel_name"].setText(info.getName(self.service))

        self["epg_list"] = MenuList(
            [], enableWrapAround=True, content=eListboxPythonMultiContent)
        self["epg_list"].l.setFont(0, gFont("Regular", scale_coord(30)))
        self["epg_list"].l.setFont(1, gFont("Regular", scale_coord(22)))
        self["epg_list"].l.setItemHeight(scale_coord(120))

        self.pixmap_cache = {}
        self.default_list_image = "/usr/lib/enigma2/python/Plugins/Extensions/CustomChannelSelection/skins/default_poster.png"

        # Lazy loading states
        self.raw_events = []
        self.pending_downloads = {}
        self.dl_timer = eTimer()
        try:
            self.dl_timer_conn = self.dl_timer.timeout.connect(
                self.checkDownloads)
        except AttributeError:
            self.dl_timer.callback.append(self.checkDownloads)

        self["actions"] = ActionMap(["SetupActions", "ColorActions", "DirectionActions", "EPGSelectActions", "InfobarActions"], {
            "cancel": self.exitScreen,
            "red": self.exitScreen,
            "green": self.openTitleSubstitution,
            "yellow": self.deleteEventInfo,
            "blue": self.openPrime,
            "menu": self.openSetup,
            "info": self.openEventInfo,
            "epg": self.openTitleSubstitution,
            "up": self.moveUp,
            "down": self.moveDown,
            "left": self.pageUp,
            "right": self.pageDown,
        }, -1)

        self.onLayoutFinish.append(self.loadEPGInfo)

    def openPrime(self):
        if not self.raw_events:
            return
        for idx, evt in enumerate(self.raw_events):
            if len(evt) > 1 and evt[1]:
                lt = localtime(evt[1])
                if lt.tm_hour >= 20:
                    self["epg_list"].moveToIndex(idx)
                    self.updateDetails()
                    break

    def openEventInfo(self):
        current = self["epg_list"].getCurrent()
        if current and current[0]:
            if self.service:
                try:
                    from Screens.EventView import EventViewSimple
                    from ServiceReference import ServiceReference
                    evt_id = current[0][0]
                    epgcache = eEPGCache.getInstance()
                    evt = epgcache.lookupEventId(self.service, evt_id)
                    if evt:
                        sref = self.service if hasattr(self.service, "ref") else ServiceReference(self.service)
                        self.session.open(EventViewSimple, evt, sref)
                        return
                except Exception as e:
                    write_log(f"EventViewSimple error: {e}")
                    try:
                        self.session.popCurrent()
                    except Exception:
                        pass
            title = current[0][3] or ""
            desc = current[0][4] or ""
            ext = current[0][5] or ""
            full_txt = f"{title}\n\n{desc}\n\n{ext}".strip()
            self.session.open(MessageBox, full_txt, MessageBox.TYPE_INFO)

    def deleteEventInfo(self):
        current = self["epg_list"].getCurrent()
        if current and current[0]:
            evt = current[0]
            title = evt[3] if len(evt) > 3 and evt[3] else ""
            if title:
                try:
                    from Components.Renderer.Css_lib import clean_search_title, smart_capitalize_title
                    st = smart_capitalize_title(clean_search_title(title))
                    try:
                        from Components.Renderer.Css_Utils import (
                            get_backdrop_folder,
                            get_imovie_folder,
                            get_logo_folder,
                            get_poster_folder,
                        )
                        folders = [
                            get_poster_folder(),
                            get_backdrop_folder(),
                            get_logo_folder(),
                            get_imovie_folder(),
                        ]
                    except ImportError:
                        folders = ["/media/hdd/poster", "/media/hdd/backdrop", "/media/hdd/logo", "/media/hdd/imovie"]
                    for folder in folders:
                        for ext in [".jpg", ".png"]:
                            path = os.path.join(folder, st + ext)
                            if os.path.exists(path):
                                os.remove(path)
                except Exception:
                    pass
                self.pixmap_cache.clear()
                self.loadEPGInfo()

    def openSetup(self):
        from .plugin import CustomChannelSelectionSetup
        self.session.openWithCallback(
            self.setupClosed, CustomChannelSelectionSetup, self.service)

    def setupClosed(self, changed=False):
        if changed:
            # --- NEW: Close the screen and tell plugin.py to re-open it instantly ---
            self.close(True)
        else:
            self.pixmap_cache.clear()
            self.loadEPGInfo()

    def openTitleSubstitution(self):
        self.session.openWithCallback(
            self.substituteClosed, CssTitleSubstituteScreen)

    def substituteClosed(self, *args):
        self.pixmap_cache.clear()  # <-- NEW: Clear memory cache
        self.loadEPGInfo()

    def getColors(self):
        try:
            alpha_val = int(cfg.highlight_alpha.value, 16)
            base_color = int(cfg.highlight_color.value, 16)
            bg_normal = 0x1A222C | alpha_val
            bg_selected = base_color | alpha_val
        except Exception:
            bg_normal = 0x151b24
            bg_selected = 0x2b3749
        return bg_normal, bg_selected

    def load_pixmap_fast(self, image_path, width, height):
        if not image_path:
            return None

        cache_key = f"{image_path}_{width}x{height}"
        if cache_key in self.pixmap_cache:
            return self.pixmap_cache[cache_key]

        if fileExists(image_path):
            self.picload = ePicLoad()
            self.picload.setPara((width, height, 1, 1, False, 1, "#00000000"))
            res = self.picload.startDecode(image_path, 0, 0, False)

            ptr = None
            if res == 0:
                ptr = self.picload.getData()

            if ptr:
                if len(self.pixmap_cache) > 200:
                    self.pixmap_cache.pop(next(iter(self.pixmap_cache)))
                self.pixmap_cache[cache_key] = ptr
                return ptr
        return None

    def getImagePath(self, title, short_desc, ext_desc):
        image_pref = "picon"
        if hasattr(cfg, 'list_image') and hasattr(cfg.list_image, 'value'):
            image_pref = str(cfg.list_image.value).lower()

        is_backdrop = False

        if "backdrop" in image_pref or "poster" in image_pref:
            is_backdrop = True
            try:
                from Components.Renderer.Css_lib import (
                    build_search_title,
                    clean_search_title,
                    smart_capitalize_title,
                )

                try:
                    res_title = build_search_title(title, short_desc, ext_desc)
                    search_title = smart_capitalize_title(res_title)
                except Exception:
                    search_title = smart_capitalize_title(
                        clean_search_title(title))

                if "backdrop" in image_pref:
                    from Components.Renderer.Css_Utils import get_backdrop_folder
                    image_path = os.path.join(
                        get_backdrop_folder(), search_title + ".jpg")
                else:
                    from Components.Renderer.Css_Utils import get_poster_folder
                    image_path = os.path.join(
                        get_poster_folder(), search_title + ".jpg")

                if fileExists(image_path):
                    return image_path, is_backdrop, True
                else:
                    # Queue it for download
                    try:
                        c_name = self["channel_name"].getText(
                        ) if self["channel_name"].getText() else "Unknown"
                        canal = [c_name, 0, title, ext_desc,
                                 short_desc, search_title]

                        if "backdrop" in image_pref:
                            from Components.Renderer.CssBackdrop import pdb
                            pdb.put(canal)
                        else:
                            from Components.Renderer.CssPoster import p_db
                            p_db.put(canal)
                    except Exception as e:
                        write_log(f"[CSS Image] Queue error: {e}")

                    return image_path, is_backdrop, False

            except Exception as e:
                write_log(f"-> Image resolution error: {e}")

        if self.service:
            picon_path = getPiconPath(self.service.toString())
            if picon_path:
                return picon_path, False, True

        return self.default_list_image, False, True

    def loadEPGInfo(self):
        if not self.service:
            self["epg_title"].setText("No Channel Selected")
            return

        self.raw_events = []
        live_event_id = None

        # 1. LIVE TUNER CHECK: Grab the Now event directly from the satellite stream
        try:
            from NavigationInstance import instance as nav_instance
            playing_ref = nav_instance.getCurrentlyPlayingServiceReference()

            if playing_ref and playing_ref.toString() == self.service.toString():
                active_service = nav_instance.getCurrentService()
                if active_service:
                    info = active_service.info()
                    if info:
                        live_evt = info.getEvent(0)
                        if live_evt:
                            live_event_id = live_evt.getEventId()
                            # Construct a raw event tuple that matches eEPGCache format:
                            # (ID, StartTime, Duration, Title, ShortDesc, ExtDesc)
                            self.raw_events.append((
                                live_event_id,
                                live_evt.getBeginTime(),
                                live_evt.getDuration(),
                                live_evt.getEventName(),
                                live_evt.getShortDescription(),
                                live_evt.getExtendedDescription()
                            ))
        except Exception as e:
            write_log(f"Live Tuner Check Failed: {e}")

        # 2. DATABASE CHECK: Grab the rest of the schedule from eEPGCache
        epgcache = eEPGCache.getInstance()
        cache_events = epgcache.lookupEvent(
            ['IBDTSE', (self.service.toString(), 0, -1, -1)])

        if cache_events:
            for evt in cache_events:
                # Deduplicate: Skip the live event if we already grabbed it directly from the tuner
                if live_event_id and evt[0] == live_event_id:
                    continue
                self.raw_events.append(evt)

        # 3. If everything is completely empty, provide a fallback dummy event
        if not self.raw_events:
            import time
            self.raw_events.append((
                0, int(time.time()), 3600, "No Information", "", ""
            ))

        self.buildList()

        # --- Force Event Update after short delay ---
        if self.raw_events:
            self.init_timer = eTimer()
            try:
                self.init_timer_conn = self.init_timer.timeout.connect(
                    self.updateDetails)
            except AttributeError:
                self.init_timer.callback.append(self.updateDetails)
            self.init_timer.start(50, True)

    def buildList(self):
        epg_list = []
        self.pending_downloads = {}

        if self.raw_events:
            for evt in self.raw_events:
                epg_list.append(self.build_epg_entry(evt))

        idx = self["epg_list"].getSelectedIndex()
        self["epg_list"].l.setList(epg_list)
        if idx >= 0:
            self["epg_list"].moveToIndex(idx)
        # (Removed the bare updateDetails() call here since the 50ms timer handles it much more reliably)

        if self.pending_downloads:
            self.dl_timer.start(2000, True)

    def checkDownloads(self):
        updated = False
        for evt_id, path in list(self.pending_downloads.items()):
            if fileExists(path):
                updated = True
                break

        if updated:
            self.buildList()
            self.updateDetails()
        elif self.pending_downloads:
            self.dl_timer.start(2000, True)

    def build_epg_entry(self, evt):
        start_t = localtime(evt[1])
        date_str = strftime("%a • %d.%m.%Y • %H:%M", start_t)
        duration_m = evt[2] // 60
        time_str = f"{date_str} • {duration_m}min"

        title = evt[3] if evt[3] else "Unknown Event"
        short_desc = evt[4] if evt[4] else ""
        ext_desc = evt[5] if evt[5] else ""

        bg_normal, bg_selected = self.getColors()

        image_path, is_backdrop, exists = self.getImagePath(
            title, short_desc, ext_desc)

        w_pix, h_pix = scale_coord(150), scale_coord(100)
        pixmap = None
        if exists:
            pixmap = self.load_pixmap_fast(image_path, w_pix, h_pix)
        else:
            self.pending_downloads[evt[0]] = image_path

        if not pixmap and is_backdrop and self.service:
            picon_path = getPiconPath(self.service.toString())
            if picon_path:
                pixmap = self.load_pixmap_fast(picon_path, w_pix, h_pix)

        if not pixmap:
            pixmap = self.load_pixmap_fast(self.default_list_image, w_pix, h_pix)

        res = [evt]

        res.append((eListboxPythonMultiContent.TYPE_RECT, 0, 0, scale_coord(950),
                   scale_coord(110), bg_normal, bg_selected, 0, None, None, scale_coord(10), scale_coord(15)))

        if pixmap:
            res.append((eListboxPythonMultiContent.TYPE_PIXMAP_ALPHABLEND,
                       scale_coord(10), scale_coord(5), w_pix, h_pix, pixmap, None, None, 0, 0, scale_coord(15)))

        res.append((eListboxPythonMultiContent.TYPE_TEXT, scale_coord(175), scale_coord(15), scale_coord(750), scale_coord(40), 0, RT_HALIGN_LEFT |
                   RT_VALIGN_CENTER, title, 0xFFFFFF, 0xFFFFFF, bg_normal, bg_selected))
        res.append((eListboxPythonMultiContent.TYPE_TEXT, scale_coord(175), scale_coord(60), scale_coord(750), scale_coord(35), 1, RT_HALIGN_LEFT |
                   RT_VALIGN_CENTER, time_str, 0x5BC0DE, 0xFFFFFF, bg_normal, bg_selected))

        return res

    def updateDetails(self):
        current = self["epg_list"].getCurrent()
        if current:
            evt = current[0]
            title = evt[3] if evt[3] else "Unknown Event"
            self["epg_title"].setText(title)

            if self.service:
                event_id = evt[0]
                epgcache = eEPGCache.getInstance()
                event = epgcache.lookupEventId(self.service, event_id)
                if event:
                    # This triggers your CssInfoEvents renderer automatically
                    self["Event"].newEvent(event)

    def moveUp(self):
        self["epg_list"].up()
        self.updateDetails()

    def moveDown(self):
        self["epg_list"].down()
        self.updateDetails()

    def pageUp(self):
        self["epg_list"].pageUp()
        self.updateDetails()

    def pageDown(self):
        self["epg_list"].pageDown()
        self.updateDetails()

    def exitScreen(self):
        if self.dl_timer:
            self.dl_timer.stop()
        self.close()


# =============================================================
# STYLE CLASSES (These inherit all logic, you just edit the skin!)
# =============================================================


class EPGInfoScreen_1(EPGInfoScreenBase):
    skin = get_adapted_skin(EPGInfoScreen_1_skin)

    def __init__(self, session, service=None):
        self.skin = get_adapted_skin(EPGInfoScreen_1_skin)
        EPGInfoScreenBase.__init__(self, session, service)


class EPGInfoScreen_2(EPGInfoScreenBase):
    skin = get_adapted_skin(EPGInfoScreen_2_skin)

    def __init__(self, session, service=None):
        self.skin = get_adapted_skin(EPGInfoScreen_2_skin)
        EPGInfoScreenBase.__init__(self, session, service)
