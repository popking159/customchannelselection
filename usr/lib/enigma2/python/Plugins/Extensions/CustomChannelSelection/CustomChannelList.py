import datetime
import os
import time

from Components.config import config
from Components.GUIComponent import GUIComponent
from Components.Renderer.Picon import getPiconName
from .res_utils import is_wqhd
from enigma import (  # type: ignore
    RT_HALIGN_CENTER,
    RT_HALIGN_LEFT,
    RT_HALIGN_RIGHT,
    RT_VALIGN_CENTER,
    eEPGCache,
    eListbox,
    eListboxPythonMultiContent,
    ePicLoad,
    eServiceCenter,
    eTimer,
    gFont,
    iServiceInformation,
    loadPNG,
)

# =========================================================================================
# DEVELOPMENT LOGGER & LOCK / CRYPT ICON CACHE
# =========================================================================================
LOG_FILE = "/tmp/CustomChannelList.log"
_CRYPT_ICON = None


def get_crypt_icon():
    global _CRYPT_ICON
    if _CRYPT_ICON is None:
        crypt_paths = [
            "/usr/lib/enigma2/python/Plugins/Extensions/CustomChannelSelection/icons/icon_crypt.png",
            os.path.join(os.path.dirname(__file__), "icons", "icon_crypt.png"),
            "/usr/lib/enigma2/python/Plugins/Extensions/CustomChannelSelection/images/lock.png",
            os.path.join(os.path.dirname(__file__), "images", "lock.png"),
            "/usr/share/enigma2/skin_default/icons/icon_crypt.png",
            "/usr/share/enigma2/skin_default/icons/lock.png",
        ]
        for p in crypt_paths:
            if os.path.exists(p):
                try:
                    _CRYPT_ICON = loadPNG(p)
                    if _CRYPT_ICON:
                        break
                except Exception:
                    pass
        if _CRYPT_ICON is None:
            _CRYPT_ICON = False
    return _CRYPT_ICON if _CRYPT_ICON is not False else None


get_lock_icon = get_crypt_icon


def write_log(msg):
    try:
        with open(LOG_FILE, "a") as f:
            f.write(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] {msg}\n")
    except Exception:
        pass


class CustomChannelList(GUIComponent):
    def __init__(self):
        GUIComponent.__init__(self)
        self.mlist = eListboxPythonMultiContent()
        self.list = []
        self.flat_list = []
        self.image_cache = {}
        self.crypted_cache = {}
        self.number_cache = {}
        self.current_col = 0

        self.scale = 4.0 / 3.0 if is_wqhd() else 1.0
        self.S = lambda v: int(round(v * self.scale))

        self.mlist.setFont(0, gFont("Regular", self.S(22)))
        self.mlist.setFont(1, gFont("Regular", self.S(18)))
        self.mlist.setFont(2, gFont("Regular", self.S(16)))
        self.mlist.setFont(3, gFont("Regular", self.S(14)))
        self.mlist.setFont(4, gFont("Regular", self.S(20)))

        # --- AUTO-REFRESH TIMER (Live EPG & Progress Bars) ---
        self.refresh_timer = eTimer()
        try:
            self.refresh_timer_conn = self.refresh_timer.timeout.connect(
                self.updateListVisuals)
        except AttributeError:
            self.refresh_timer.callback.append(self.updateListVisuals)

        # --- HIGHLIGHT ANIMATION ENGINE ---
        self.anim_timer = eTimer()
        try:
            self.anim_timer_conn = self.anim_timer.timeout.connect(
                self.onAnimTick)
        except AttributeError:
            self.anim_timer.callback.append(self.onAnimTick)
        self.anim_step = 0
        self.anim_max_steps = 6
        self.anim_active_idx = -1
        self.anim_active_ref = None
        self.anim_interval = 25

    def startAnimation(self, new_idx):
        try:
            from .api_config import cfg
            anim_type = cfg.anim_style.value
        except Exception:
            anim_type = "none"

        if anim_type == "none" or new_idx < 0:
            self.anim_active_idx = -1
            self.anim_active_ref = None
            return

        self.anim_active_idx = new_idx
        style = config.plugins.CustomChannelSelection.list_style.value
        if style == "grid":
            if 0 <= new_idx < len(self.list):
                chunk = self.list[new_idx][1]
                if self.current_col < len(chunk):
                    self.anim_active_ref = chunk[self.current_col][0].toString()
        elif style == "horizontal":
            if 0 <= new_idx < len(self.flat_list):
                self.anim_active_ref = self.flat_list[new_idx][0].toString()
        else:
            if 0 <= new_idx < len(self.list):
                self.anim_active_ref = self.list[new_idx][0].toString()

        self.anim_step = 0
        try:
            from .api_config import cfg
            speed_val = int(cfg.anim_speed.value)
        except Exception:
            speed_val = 20
        self.anim_interval = max(15, speed_val)
        self.anim_max_steps = 6
        self.anim_timer.start(self.anim_interval, True)

    def onAnimTick(self):
        self.anim_step += 1
        if self.instance and self.anim_active_idx >= 0:
            try:
                self.mlist.invalidateEntry(self.anim_active_idx)
            except Exception:
                pass
        if self.anim_step < self.anim_max_steps:
            self.anim_timer.start(self.anim_interval, True)
        else:
            self.anim_active_idx = -1
            self.anim_active_ref = None

    def getAnimTransform(self, service, base_w, base_h):
        try:
            from .api_config import cfg
            anim_type = cfg.anim_style.value
        except Exception:
            anim_type = "none"

        if anim_type == "none" or self.anim_active_ref is None:
            return 0, 0, base_w, base_h, 0

        ref_str = service.toString() if service else ""
        if ref_str != self.anim_active_ref or self.anim_step >= self.anim_max_steps:
            return 0, 0, base_w, base_h, 0

        t = float(self.anim_step) / float(self.anim_max_steps)
        p = 1.0 - (1.0 - t) * (1.0 - t)

        offset_x = 0
        offset_y = 0
        draw_w = base_w
        draw_h = base_h
        glow_alpha = 0

        if anim_type == "flip":
            scale = 0.25 + 0.75 * p
            draw_w = max(10, int(base_w * scale))
            offset_x = (base_w - draw_w) // 2
        elif anim_type in ("left_right", "slide_left"):
            offset_x = int(self.S(-45) * (1.0 - p))
        elif anim_type in ("right_left", "slide_right"):
            offset_x = int(self.S(45) * (1.0 - p))
        elif anim_type in ("bottom_top", "slide_bottom"):
            offset_y = int(self.S(20) * (1.0 - p))
        elif anim_type in ("top_bottom", "slide_top"):
            offset_y = int(self.S(-20) * (1.0 - p))
        elif anim_type in ("center_out", "zoom"):
            scale = 0.85 + 0.15 * p
            draw_w = int(base_w * scale)
            draw_h = int(base_h * scale)
            offset_x = (base_w - draw_w) // 2
            offset_y = (base_h - draw_h) // 2
        elif anim_type == "pulse":
            glow_alpha = int(0x50 * (1.0 - p))

        return offset_x, offset_y, draw_w, draw_h, glow_alpha

    def isCrypted(self, service):
        if not service:
            return False
        ref_str = service.toString()
        if ref_str in self.crypted_cache:
            return self.crypted_cache[ref_str]
        crypted = False
        try:
            info = eServiceCenter.getInstance().info(service)
            if info:
                if hasattr(info, "isCrypted"):
                    try:
                        if info.isCrypted():
                            crypted = True
                    except TypeError:
                        if info.isCrypted(service):
                            crypted = True
                if not crypted and hasattr(info, "getInfo"):
                    try:
                        if info.getInfo(service, iServiceInformation.sIsCrypted) == 1:
                            crypted = True
                    except TypeError:
                        if info.getInfo(iServiceInformation.sIsCrypted) == 1:
                            crypted = True
                if not crypted and hasattr(info, "getInfoObject") and hasattr(iServiceInformation, "sCAIDs"):
                    try:
                        caids = info.getInfoObject(service, iServiceInformation.sCAIDs)
                        if caids:
                            crypted = True
                    except Exception:
                        pass
        except Exception:
            pass
        self.crypted_cache[ref_str] = crypted
        return crypted

    def getChannelNum(self, service, fallback_idx=None):
        if not service:
            return fallback_idx + 1 if fallback_idx is not None else 0
        ref_str = service.toString()
        if ref_str in self.number_cache:
            return self.number_cache[ref_str]
        num = 0
        try:
            num = service.getChannelNum()
        except Exception:
            pass
        if not num and fallback_idx is not None:
            num = fallback_idx + 1
        self.number_cache[ref_str] = num
        return num

    def GUIcreate(self, parent):
        self.instance = eListbox(parent)
        self.instance.setContent(self.mlist)
        self.instance.setWrapAround(True)

        # Start a 3-second repeating timer to auto-refresh missing EPG and move progress bars
        self.refresh_timer.start(3000, False)

    def updateListVisuals(self):
        if self.instance is not None:
            # Instantly redraw the list items
            self.instance.invalidate()

            # Fire the selection changed event to force the right panel to update its EPG
            try:
                for cb in self.instance.selectionChanged.get():
                    cb()
            except Exception:
                pass

    def preWidgetRemove(self, instance):
        # Safely kill the timers when the screen closes to prevent memory leaks
        self.refresh_timer.stop()
        self.anim_timer.stop()
        if self.instance is not None:
            self.instance.setContent(None)
        self.instance = None

    def setStyle(self, style_name):
        if style_name == "grid":
            self.mlist.setItemHeight(self.S(250))
            self.mlist.setBuildFunc(self.buildGridListEntry)
        elif style_name == "horizontal":
            self.mlist.setItemHeight(self.S(320))
            self.mlist.setBuildFunc(self.buildHorizontalListEntry)
        elif style_name == "vertical":
            self.mlist.setItemHeight(self.S(175))
            self.mlist.setBuildFunc(self.buildVerticalListEntry)
        else:
            self.mlist.setItemHeight(self.S(95))
            self.mlist.setBuildFunc(self.buildListEntry)

    def setList(self, channel_list):
        self.flat_list = channel_list
        style = config.plugins.CustomChannelSelection.list_style.value

        if style == "grid":
            self.list = []
            for i in range(0, len(channel_list), 5):
                row_idx = i // 5
                chunk = channel_list[i:i+5]
                self.list.append((row_idx, chunk))
        elif style == "horizontal":
            self.list = [(i, item[0], item[1])
                         for i, item in enumerate(channel_list)]
        else:
            self.list = channel_list

        self.mlist.setList(self.list)

    def load_pixmap_fast(self, image_path, width, height):
        if not image_path:
            return None

        cache_key = f"{image_path}_{width}x{height}"
        if cache_key in self.image_cache:
            return self.image_cache[cache_key]

        if os.path.exists(image_path):
            picload = ePicLoad()
            picload.setPara((width, height, 1, 1, False, 1, "#00000000"))
            if picload.startDecode(image_path, 0, 0, False) == 0:
                ptr = picload.getData()
                if ptr:
                    if len(self.image_cache) > 200:
                        self.image_cache.pop(next(iter(self.image_cache)))
                    self.image_cache[cache_key] = ptr
                    return ptr
                else:
                    write_log(
                        f"-> ePicLoad failed to get data for {image_path}")
            else:
                write_log(f"-> ePicLoad startDecode failed for {image_path}")
        else:
            write_log(f"-> Path does not exist: {image_path}")

        return None

    def getListImage(self, service, channel_name, event_name, short_desc, ext_desc, width, height):
        use_backdrop = (config.plugins.Css.list_image.value == "backdrop")
        picon_path = getPiconName(service.toString())

        write_log(f"--- Channel: '{channel_name}' | Event: '{event_name}' ---")

        if not use_backdrop:
            return self.load_pixmap_fast(picon_path, width, height)

        img = None
        try:
            from Components.Renderer.Css_lib import (
                build_search_title,
                clean_search_title,
                smart_capitalize_title,
            )
            from Components.Renderer.Css_Utils import get_backdrop_folder

            def get_search_title(title, sdesc="", fdesc=""):
                try:
                    res = build_search_title(
                        title or "", sdesc or "", fdesc or "")
                    return smart_capitalize_title(res)
                except Exception:
                    return smart_capitalize_title(clean_search_title(title or ""))

            search_title = get_search_title(event_name, short_desc, ext_desc)
            if search_title:
                backdrop_path = os.path.join(
                    get_backdrop_folder(), search_title + ".jpg")

                if os.path.exists(backdrop_path):
                    img = self.load_pixmap_fast(backdrop_path, width, height)
                    if img:
                        return img
                else:
                    try:
                        from Components.Renderer.CssBackdrop import pdb
                        canal = [channel_name, 0, event_name,
                                 ext_desc, short_desc, search_title]
                        pdb.put(canal)
                    except Exception:
                        pass

        except Exception:
            pass

        img = self.load_pixmap_fast(picon_path, width, height)
        return img

    def getEventForService(self, service):
        evt = None

        # 1. LIVE TUNER CHECK: If this is the channel you are currently watching,
        # ask the live tuner directly. This perfectly matches the Infobar and
        # bypasses the delay of the EPG database waiting to save the stream data.
        try:
            from NavigationInstance import instance as nav_instance
            playing_ref = nav_instance.getCurrentlyPlayingServiceReference()

            if playing_ref and playing_ref.toString() == service.toString():
                active_service = nav_instance.getCurrentService()
                if active_service:
                    info = active_service.info()
                    if info:
                        # 0 gets the 'Now' event straight from the live EIT stream
                        evt = info.getEvent(0)
        except Exception:
            pass

        # 2. EPG DATABASE CHECK: For all other channels in the list, or if the live
        # tuner hasn't found the data yet, check the instant global EPG cache.
        if not evt or not evt.getEventName() or str(evt.getEventName()).strip() == "":
            try:
                epgcache = eEPGCache.getInstance()
                evt = epgcache.lookupEventTime(service, -1, 0)
            except Exception:
                pass

        # 3. STATIC FALLBACK: Final check against the service center memory.
        if not evt or not evt.getEventName() or str(evt.getEventName()).strip() == "":
            try:
                info = eServiceCenter.getInstance().info(service)
                if info:
                    evt = info.getEvent(service)
            except Exception:
                pass

        return evt

    def getEventData(self, evt):
        if not evt:
            return "No Information", "", "", 0

        event_name = evt.getEventName()

        # Ensure that if the event exists but the name is empty, it registers as missing
        if not event_name or str(event_name).strip() == "":
            return "No Information", "", "", 0

        start, duration, now = evt.getBeginTime(), evt.getDuration(), int(time.time())
        pct = max(0, min(int((now - start) * 100 / duration), 100)
                  ) if duration > 0 else 0

        return event_name, evt.getShortDescription(), evt.getExtendedDescription(), pct

    def getColors(self):
        alpha_val = int(config.plugins.Css.highlight_alpha.value, 16)
        base_color = int(config.plugins.Css.highlight_color.value, 16)
        bg_normal = 0x1A222C | alpha_val
        bg_selected = base_color | alpha_val
        return bg_normal, bg_selected

    def getProgColors(self):
        try:
            fg_color = int(config.plugins.Css.progress_fg_color.value, 16)
            bg_color = int(config.plugins.Css.progress_bg_color.value, 16)
        except Exception:
            fg_color = 0xFF2A61
            bg_color = 0x9E9E9E
        return fg_color, bg_color

    # --- STYLE 1: SIMPLE ---
    def buildListEntry(self, service, name, num=None, crypted=None, *args):
        res = [None]
        evt = self.getEventForService(service)
        event_name, short_desc, ext_desc, progress_pct = self.getEventData(evt)
        bg_normal, bg_selected = self.getColors()
        fg_color, bg_prog_color = self.getProgColors()
        S = self.S

        if num is None:
            num = self.getChannelNum(service)
        if crypted is None:
            crypted = self.isCrypted(service)

        num_str = str(num) if num else ""

        ox, oy, dw, dh, glow = self.getAnimTransform(service, S(560), S(85))
        if glow > 0:
            bg_selected = (bg_selected & 0x00FFFFFF) | (glow << 24)

        res.append((eListboxPythonMultiContent.TYPE_RECT, ox, oy, dw,
                   dh, bg_normal, bg_selected, 0, None, None, S(10), S(15)))

        img = self.getListImage(service, name, event_name,
                                short_desc, ext_desc, S(130), S(65))
        if img:
            res.append((eListboxPythonMultiContent.TYPE_PIXMAP_ALPHABLEND,
                       S(10) + ox, S(10) + oy, S(130), S(65), img, None, None, 0, 0, S(15)))

        # Channel number (Gold)
        num_w = S(46) if num_str else 0
        if num_str:
            res.append((eListboxPythonMultiContent.TYPE_TEXT, S(150) + ox, S(15) + oy, num_w, S(26), 1, RT_HALIGN_LEFT |
                       RT_VALIGN_CENTER, f"{num_str}.", 0xFFD700, 0xFFFFFF, bg_normal, bg_selected))

        # Channel name
        name_x = S(150) + num_w + (S(4) if num_w else 0)
        name_w = S(222) if crypted else S(256)
        res.append((eListboxPythonMultiContent.TYPE_TEXT, name_x + ox, S(15) + oy, name_w, S(26), 0, RT_HALIGN_LEFT |
                    RT_VALIGN_CENTER, name, 0xFFFFFF, 0xFFFFFF, bg_normal, bg_selected))

        # Encryption Symbol (18x18 px)
        if crypted:
            lock_img = get_crypt_icon()
            if lock_img:
                res.append((eListboxPythonMultiContent.TYPE_PIXMAP_ALPHABLEND,
                           S(426) + ox, S(19) + oy, S(18), S(18), lock_img, None, None, 0, 0, S(15)))
            else:
                res.append((eListboxPythonMultiContent.TYPE_TEXT, S(424) + ox, S(16) + oy, S(22), S(22), 2, RT_HALIGN_CENTER |
                           RT_VALIGN_CENTER, "$", 0xFFA500, 0xFFD700, bg_normal, bg_selected))

        # Progress bar
        res.append((eListboxPythonMultiContent.TYPE_PROGRESS, S(450) + ox, S(24) + oy,
                   S(95), S(4), progress_pct, 1, fg_color, fg_color, bg_prog_color, bg_prog_color))

        # Event name
        res.append((eListboxPythonMultiContent.TYPE_TEXT, S(150) + ox, S(45) + oy, S(340), S(24), 1, RT_HALIGN_LEFT |
                    RT_VALIGN_CENTER, event_name, 0x5BC0DE, 0xFFFFFF, bg_normal, bg_selected))

        # Progress %
        res.append((eListboxPythonMultiContent.TYPE_TEXT, S(495) + ox, S(45) + oy, S(55), S(24), 2, RT_HALIGN_RIGHT |
                    RT_VALIGN_CENTER, f"%{progress_pct}", 0x5BC0DE, 0xFFFFFF, bg_normal, bg_selected))

        return res

    # --- STYLE 2: VERTICAL ---
    def buildVerticalListEntry(self, service, name, num=None, crypted=None, *args):
        res = [None]
        evt = self.getEventForService(service)
        event_name, short_desc, ext_desc, progress_pct = self.getEventData(evt)
        bg_normal, bg_selected = self.getColors()
        fg_color, bg_prog_color = self.getProgColors()
        S = self.S

        if num is None:
            num = self.getChannelNum(service)
        if crypted is None:
            crypted = self.isCrypted(service)

        num_str = str(num) if num else ""

        ox, oy, dw, dh, glow = self.getAnimTransform(service, S(170), S(165))
        if glow > 0:
            bg_selected = (bg_selected & 0x00FFFFFF) | (glow << 24)

        res.append((eListboxPythonMultiContent.TYPE_RECT, ox, oy, dw,
                   dh, bg_normal, bg_selected, 0, None, None, S(10), S(15)))

        img = self.getListImage(service, name, event_name,
                                short_desc, ext_desc, S(150), S(100))
        if img:
            res.append((eListboxPythonMultiContent.TYPE_PIXMAP_ALPHABLEND,
                       S(10) + ox, S(10) + oy, S(150), S(100), img, None, None, 0, S(8), S(15)))

        # Number badge on top-left of preview image
        if num_str:
            badge_w = max(S(30), S(12) + len(num_str) * S(9))
            res.append((eListboxPythonMultiContent.TYPE_RECT, S(14) + ox, S(14) + oy, badge_w, S(20),
                       0xDD111822, 0xDD111822, 0, None, None, S(5), S(15)))
            res.append((eListboxPythonMultiContent.TYPE_TEXT, S(14) + ox, S(14) + oy, badge_w, S(20), 3,
                       RT_HALIGN_CENTER | RT_VALIGN_CENTER, num_str, 0xFFD700, 0xFFFFFF))

        # Encryption symbol on top-right of preview image (18x18 px)
        if crypted:
            res.append((eListboxPythonMultiContent.TYPE_RECT, S(130) + ox, S(13) + oy, S(26), S(24),
                       0xDD111822, 0xDD111822, 0, None, None, S(5), S(15)))
            lock_img = get_crypt_icon()
            if lock_img:
                res.append((eListboxPythonMultiContent.TYPE_PIXMAP_ALPHABLEND,
                           S(134) + ox, S(16) + oy, S(18), S(18), lock_img, None, None, 0, 0, S(15)))
            else:
                res.append((eListboxPythonMultiContent.TYPE_TEXT, S(130) + ox, S(13) + oy, S(26), S(24), 3,
                           RT_HALIGN_CENTER | RT_VALIGN_CENTER, "$", 0xFFA500, 0xFFD700))

        res.append((eListboxPythonMultiContent.TYPE_TEXT, S(10) + ox, S(115) + oy, S(150), S(22), 1, RT_HALIGN_LEFT |
                   RT_VALIGN_CENTER, name, 0xFFFFFF, 0xFFFFFF, bg_normal, bg_selected))
        res.append((eListboxPythonMultiContent.TYPE_TEXT, S(10) + ox, S(138) + oy, S(110), S(20), 2, RT_HALIGN_LEFT |
                   RT_VALIGN_CENTER, event_name, 0x5BC0DE, 0xFFFFFF, bg_normal, bg_selected))
        res.append((eListboxPythonMultiContent.TYPE_TEXT, S(125) + ox, S(138) + oy, S(35), S(20), 2, RT_HALIGN_RIGHT |
                   RT_VALIGN_CENTER, f"%{progress_pct}", 0x5BC0DE, 0xFFFFFF, bg_normal, bg_selected))

        res.append((eListboxPythonMultiContent.TYPE_PROGRESS, S(10) + ox, S(161) + oy, S(150),
                   S(4), progress_pct, 1, fg_color, fg_color, bg_prog_color, bg_prog_color))
        return res

    # --- STYLE 3: FULL GRID ---
    def buildGridListEntry(self, row_idx, chunk):
        res = [None]
        bg_normal, active_color = self.getColors()
        fg_color, bg_prog_color = self.getProgColors()
        S = self.S

        for i, item in enumerate(chunk):
            service = item[0]
            name = item[1]
            num = item[2] if len(item) > 2 else self.getChannelNum(
                service, (row_idx * 5) + i)
            crypted = item[3] if len(item) > 3 else self.isCrypted(service)
            num_str = str(num) if num else ""

            evt = self.getEventForService(service)
            event_name, short_desc, ext_desc, progress_pct = self.getEventData(
                evt)

            is_active_col = (i == self.current_col)
            bg_selected = active_color if is_active_col else bg_normal
            x_offset = i * S(370)

            base_w, base_h = S(350), S(230)
            if is_active_col:
                ox, oy, dw, dh, glow = self.getAnimTransform(service, base_w, base_h)
                if glow > 0:
                    bg_selected = (bg_selected & 0x00FFFFFF) | (glow << 24)
            else:
                ox, oy, dw, dh = 0, 0, base_w, base_h

            res.append((eListboxPythonMultiContent.TYPE_RECT, x_offset + ox,
                       oy, dw, dh, bg_normal, bg_selected, 0, None, None, S(12), S(15)))

            img = self.getListImage(
                service, name, event_name, short_desc, ext_desc, S(330), S(150))
            if img:
                res.append((eListboxPythonMultiContent.TYPE_PIXMAP_ALPHABLEND,
                           x_offset + S(10) + ox, S(10) + oy, S(330), S(150), img, None, None, 0, S(10), S(15)))

            # Channel Number badge
            if num_str:
                badge_w = max(S(36), S(14) + len(num_str) * S(10))
                res.append((eListboxPythonMultiContent.TYPE_RECT, x_offset + S(16) + ox, S(16) + oy, badge_w, S(24),
                           0xDD111822, 0xDD111822, 0, None, None, S(6), S(15)))
                res.append((eListboxPythonMultiContent.TYPE_TEXT, x_offset + S(16) + ox, S(16) + oy, badge_w, S(24), 2,
                           RT_HALIGN_CENTER | RT_VALIGN_CENTER, num_str, 0xFFD700, 0xFFFFFF))

            # Encryption symbol badge (18x18 px)
            if crypted:
                res.append((eListboxPythonMultiContent.TYPE_RECT, x_offset + S(308) + ox, S(15) + oy, S(26), S(24),
                           0xDD111822, 0xDD111822, 0, None, None, S(6), S(15)))
                lock_img = get_crypt_icon()
                if lock_img:
                    res.append((eListboxPythonMultiContent.TYPE_PIXMAP_ALPHABLEND,
                               x_offset + S(312) + ox, S(18) + oy, S(18), S(18), lock_img, None, None, 0, 0, S(15)))
                else:
                    res.append((eListboxPythonMultiContent.TYPE_TEXT, x_offset + S(308) + ox, S(15) + oy, S(26), S(24), 2,
                               RT_HALIGN_CENTER | RT_VALIGN_CENTER, "$", 0xFFA500, 0xFFD700))

            res.append((eListboxPythonMultiContent.TYPE_TEXT, x_offset + S(10) + ox, S(165) + oy, S(330), S(26), 0,
                       RT_HALIGN_LEFT | RT_VALIGN_CENTER, name, 0xFFFFFF, 0xFFFFFF, bg_normal, bg_selected))
            res.append((eListboxPythonMultiContent.TYPE_TEXT, x_offset + S(10) + ox, S(195) + oy, S(260), S(20), 1,
                       RT_HALIGN_LEFT | RT_VALIGN_CENTER, event_name, 0x5BC0DE, 0xFFFFFF, bg_normal, bg_selected))
            res.append((eListboxPythonMultiContent.TYPE_TEXT, x_offset + S(280) + ox, S(195) + oy, S(60), S(20), 1, RT_HALIGN_RIGHT |
                       RT_VALIGN_CENTER, f"%{progress_pct}", 0x5BC0DE, 0xFFFFFF, bg_normal, bg_selected))

            res.append((eListboxPythonMultiContent.TYPE_PROGRESS, x_offset + S(10) + ox,
                       S(220) + oy, S(330), S(4), progress_pct, 1, fg_color, fg_color, bg_prog_color, bg_prog_color))
        return res

    # --- STYLE 4: HORIZONTAL CAROUSEL ---
    def buildHorizontalListEntry(self, center_idx, service, name, *args):
        res = [None]
        bg_normal, active_color = self.getColors()
        fg_color, bg_prog_color = self.getProgColors()
        S = self.S
        res.append((eListboxPythonMultiContent.TYPE_TEXT, 0, 0, S(1860), S(320), 0,
                   RT_HALIGN_LEFT, "", 0xFF000000, 0xFF000000, 0xFF000000, 0xFF000000))

        total_channels = len(self.flat_list)
        if total_channels == 0:
            return res

        for offset in range(-3, 4):
            target_idx = (center_idx + offset) % total_channels
            item = self.flat_list[target_idx]
            tservice = item[0]
            tname = item[1]
            tnum = item[2] if len(item) > 2 else self.getChannelNum(
                tservice, target_idx)
            tcrypted = item[3] if len(item) > 3 else self.isCrypted(tservice)
            tnum_str = str(tnum) if tnum else ""

            evt = self.getEventForService(tservice)
            tevent_name, short_desc, ext_desc, tpct = self.getEventData(evt)
            is_center = (offset == 0)

            if is_center:
                x = S(765)
                w, h, y = S(330), S(280), S(20)
                bg = active_color
                picon_w, picon_h = S(310), S(170)
                font_title, font_event = 0, 1
                ox, oy, dw, dh, glow = self.getAnimTransform(tservice, w, h)
                if glow > 0:
                    bg = (bg & 0x00FFFFFF) | (glow << 24)
            else:
                x = {-3: 0, -2: S(255), -1: S(510),
                     1: S(1110), 2: S(1365), 3: S(1620)}[offset]
                w, h, y = S(240), S(200), S(100)
                bg = bg_normal
                picon_w, picon_h = S(220), S(120)
                font_title, font_event = 2, 3
                ox, oy, dw, dh = 0, 0, w, h

            res.append((eListboxPythonMultiContent.TYPE_RECT, x + ox,
                       y + oy, dw, dh, bg, bg, 0, None, None, S(12), S(15)))

            img = self.getListImage(
                tservice, tname, tevent_name, short_desc, ext_desc, picon_w, picon_h)
            if img:
                res.append((eListboxPythonMultiContent.TYPE_PIXMAP_ALPHABLEND,
                           x + S(10) + ox, y + S(10) + oy, picon_w, picon_h, img, None, None, 0, S(10), S(15)))

            # Channel Number Badge
            if tnum_str:
                badge_w = max(S(34), S(12) + len(tnum_str) * S(9))
                res.append((eListboxPythonMultiContent.TYPE_RECT, x + S(16) + ox, y + S(16) + oy, badge_w, S(22),
                           0xDD111822, 0xDD111822, 0, None, None, S(5), S(15)))
                res.append((eListboxPythonMultiContent.TYPE_TEXT, x + S(16) + ox, y + S(16) + oy, badge_w, S(22), 3,
                           RT_HALIGN_CENTER | RT_VALIGN_CENTER, tnum_str, 0xFFD700, 0xFFFFFF))

            # Encryption Symbol Badge (18x18 px)
            if tcrypted:
                badge_x = x + picon_w - S(20)
                res.append((eListboxPythonMultiContent.TYPE_RECT, badge_x + ox, y + S(14) + oy, S(26), S(24),
                           0xDD111822, 0xDD111822, 0, None, None, S(5), S(15)))
                lock_img = get_crypt_icon()
                if lock_img:
                    res.append((eListboxPythonMultiContent.TYPE_PIXMAP_ALPHABLEND,
                               badge_x + S(4) + ox, y + S(17) + oy, S(18), S(18), lock_img, None, None, 0, 0, S(15)))
                else:
                    res.append((eListboxPythonMultiContent.TYPE_TEXT, badge_x + ox, y + S(14) + oy, S(26), S(24), 3,
                               RT_HALIGN_CENTER | RT_VALIGN_CENTER, "$", 0xFFA500, 0xFFD700))

            if is_center:
                res.append((eListboxPythonMultiContent.TYPE_TEXT, x + S(15) + ox, y + S(190) + oy, w - S(30), S(30),
                           font_title, RT_HALIGN_LEFT | RT_VALIGN_CENTER, tname, 0xFFFFFF, 0xFFFFFF, bg, bg))
                res.append((eListboxPythonMultiContent.TYPE_TEXT, x + S(15) + ox, y + S(225) + oy, w - S(90), S(26), font_event,
                           RT_HALIGN_LEFT | RT_VALIGN_CENTER, tevent_name, 0x5BC0DE, 0xFFFFFF, bg, bg))
                res.append((eListboxPythonMultiContent.TYPE_TEXT, x + w - S(75) + ox, y + S(225) + oy, S(60), S(26), font_event,
                           RT_HALIGN_RIGHT | RT_VALIGN_CENTER, f"%{tpct}", 0x5BC0DE, 0xFFFFFF, bg, bg))

                res.append((eListboxPythonMultiContent.TYPE_PROGRESS, x + S(15) + ox, y +
                           S(260) + oy, w - S(30), S(5), tpct, 1, fg_color, fg_color, bg_prog_color, bg_prog_color))
            else:
                res.append((eListboxPythonMultiContent.TYPE_TEXT, x + S(10), y + S(140), w - S(20), S(24),
                           font_title, RT_HALIGN_LEFT | RT_VALIGN_CENTER, tname, 0xFFFFFF, 0xFFFFFF, bg, bg))
                res.append((eListboxPythonMultiContent.TYPE_TEXT, x + S(10), y + S(165), w - S(60), S(20), font_event,
                           RT_HALIGN_LEFT | RT_VALIGN_CENTER, tevent_name, 0x5BC0DE, 0xFFFFFF, bg, bg))
                res.append((eListboxPythonMultiContent.TYPE_TEXT, x + w - S(50), y + S(165), S(40), S(20), font_event,
                           RT_HALIGN_RIGHT | RT_VALIGN_CENTER, f"%{tpct}", 0x5BC0DE, 0xFFFFFF, bg, bg))

                res.append((eListboxPythonMultiContent.TYPE_PROGRESS, x + S(10), y +
                           S(190), w - S(20), S(4), tpct, 1, fg_color, fg_color, bg_prog_color, bg_prog_color))

        return res
