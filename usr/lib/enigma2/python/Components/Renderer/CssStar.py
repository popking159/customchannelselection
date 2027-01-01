#!/usr/bin/python
###################################
# # __author__ = "Lululla"      # #
# # __copyright__ = "AGP Team"  # #
# # __modified_by__ = "MNASR"   # #
###################################
"""
CSS Star renderer - cache only mode
Reads rating from cached JSON in IMOVIE_FOLDER and renders one-widget stars.
Supports ChannelSelection, infobar now/next, and EPG-style screens.
"""

from datetime import datetime
from json import load as json_load
from os import makedirs, remove
from os.path import exists, getsize
from re import sub
from threading import Lock

import NavigationInstance
import urllib3
from enigma import (  # pyright: ignore[reportMissingImports]
    eEPGCache,
    eSlider,
    eTimer,
    loadJPG,
    loadPNG,
)
from Plugins.Extensions.CustomChannelSelection.api_config import cfg
from ServiceReference import ServiceReference

from Components.Renderer.Renderer import Renderer
from Components.Sources.CurrentService import CurrentService
from Components.Sources.Event import Event
from Components.Sources.EventInfo import EventInfo
from Components.Sources.ServiceEvent import ServiceEvent
from Components.VariableValue import VariableValue

from .Css_lib import (
    build_search_title,
    clean_search_title,
    should_skip_title,
    smart_capitalize_title,
)
from .Css_Utils import get_imovie_folder

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

epgcache = eEPGCache.getInstance()
epgcache.load()

# =================================================================
# CONFIGURABLE DEBUG FLAG
# Set to True to enable logging. Log file: /tmp/csslog/CssStar.log
# =================================================================
DEBUG = True


def safe_log(msg, level="INFO"):
    """Dedicated logger that writes directly to /tmp/csslog/CssStar.log"""
    if DEBUG or level == "ERROR":
        try:
            with open("/tmp/csslog/CssStar.log", "a") as f:
                f.write("{} [{}] {}\n".format(datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"), level.upper(), msg))
        except Exception:
            pass


class CssStar(VariableValue, Renderer):
    GUI_WIDGET = eSlider
    sources = ["Service", "ServiceEvent"]

    def __init__(self):
        Renderer.__init__(self)
        VariableValue.__init__(self)

        self.lock = Lock()
        self.__start = 0
        self.__end = 100
        self.epgcache = eEPGCache.getInstance()

        self.pxmp = None
        self.szX = 200
        self.szY = 20

        self._custom_storage_path = None
        self.pending_info_file = ""
        self.pending_title = ""
        self.retry_count = 0
        self.max_retries = 6
        self.retry_interval_ms = 5000

        self.nxts = 0
        self.canal = [None] * 6
        self.oldCanal = None
        self.last_channel = None

        self.adsl = True

        self._json_timer = eTimer()
        self._json_timer.callback.append(self._retry_json_read)

        safe_log("CssStar Renderer initialized")

    @property
    def storage_path(self):
        if self._custom_storage_path:
            return self._custom_storage_path
        return get_imovie_folder(trailing_slash=True)

    @storage_path.setter
    def storage_path(self, value):
        self._custom_storage_path = str(value) if value else None

    def get_search_title(self, title, shortdesc="", fulldesc=""):
        try:
            result = build_search_title(
                title or "", shortdesc or "", fulldesc or "")
            return smart_capitalize_title(result)
        except Exception:
            return smart_capitalize_title(clean_search_title(title or ""))

    def _get_skin_star_background(self):
        # Hardcoded to the plugin folder
        return "/usr/lib/enigma2/python/Plugins/Extensions/CustomChannelSelection/stars/star_back.png"

    def _get_skin_filled_pixmap(self):
        # Respect absolute paths explicitly declared in the skin XML
        if getattr(self, "pxmp", None) and str(self.pxmp).startswith("/"):
            return self.pxmp

        # Otherwise, force the hardcoded plugin folder path
        return "/usr/lib/enigma2/python/Plugins/Extensions/CustomChannelSelection/stars/star.png"

    def _hide_star(self):
        try:
            if self.instance:
                self.instance.hide()
        except Exception:
            pass

    def _reset_star(self):
        try:
            if self.instance:
                self.instance.setRange(0, 100)
                self.instance.setValue(0)
                self.instance.hide()
        except Exception:
            pass

    def applySkin(self, desktop, screen):
        attribs = []
        for attrib, value in self.skinAttributes:
            if attrib == 'size':
                self.szX = int(value.split(',')[0])
                self.szY = int(value.split(',')[1])
                attribs.append((attrib, value))
            elif attrib == 'pixmap':
                self.pxmp = value
            elif attrib == 'nexts':
                try:
                    self.nxts = int(value)
                except Exception:
                    self.nxts = 0
            elif attrib == 'path':
                self.storage_path = str(value)
                try:
                    if not exists(self.storage_path):
                        makedirs(self.storage_path, exist_ok=True)
                except Exception as e:
                    safe_log(f"Failed to create star path {self.storage_path}: {e!s}", "ERROR")
            else:
                attribs.append((attrib, value))

        self.skinAttributes = attribs
        return Renderer.applySkin(self, desktop, screen)

    def _strip_control(self, value):
        try:
            return sub(r"[\u0000-\u001F\u007F-\u009F]", "", str(value or ""))
        except Exception:
            return str(value or "")

    def _strip_service_name(self, service):
        try:
            return ServiceReference(service).getServiceName().replace('\xc2\x86', '').replace('\xc2\x87', '')
        except Exception:
            return ""

    def _resolve_event_from_source(self):
        source = self.source
        source_type = type(source)
        service = None

        if self.nxts == 0 and getattr(source, "event", None) is not None:
            event = source.event
            self.canal = [None] * 6
            self.canal[1] = event.getBeginTime()
            self.canal[2] = self._strip_control(event.getEventName())
            self.canal[3] = event.getExtendedDescription()
            self.canal[4] = event.getShortDescription()
            self.canal[5] = self.canal[2]
            return True

        if source_type is ServiceEvent:
            service = source.getCurrentService()
        elif source_type is CurrentService:
            service = source.getCurrentServiceRef()
        elif source_type is EventInfo or source_type is Event:
            service = NavigationInstance.instance.getCurrentlyPlayingServiceReference()

        if service is None:
            return False

        service_str = service.toString()

        if self.nxts == 1:
            events = self.epgcache.lookupEvent(
                ['IBDCTESX', (service_str, 1, -1, -1)])
            idx = 0
        elif self.nxts > 1:
            events = self.epgcache.lookupEvent(
                ['IBDCTESX', (service_str, -1, -1, 1440)])
            idx = self.nxts
        else:
            events = self.epgcache.lookupEvent(
                ['IBDCTESX', (service_str, 0, -1, -1)])
            idx = 0

        if not events or len(events) <= idx:
            return False

        evt = events[idx]
        self.canal = [None] * 6
        self.canal[0] = self._strip_service_name(service)
        self.canal[1] = evt[1]
        self.canal[2] = self._strip_control(evt[4])
        self.canal[3] = evt[5]
        self.canal[4] = evt[6]
        self.canal[5] = self.canal[2]
        return True

    def changed(self, what):
        if what[0] == self.CHANGED_CLEAR:
            if self._json_timer.isActive():
                self._json_timer.stop()
            self.oldCanal = None
            self.pending_info_file = ""
            self.pending_title = ""
            self._reset_star()
            return

        if not cfg.show_stars.value:
            if self._json_timer.isActive():
                self._json_timer.stop()
            self.oldCanal = None
            self.pending_info_file = ""
            self.pending_title = ""
            self._reset_star()
            return

        self.infos()

    def infos(self):
        try:
            if not self._resolve_event_from_source() or not self.canal[5]:
                safe_log("CssStar infos: no usable event")
                self.oldCanal = None
                self._hide_star()
                return

            curCanal = "%s-%s-%s" % (self.nxts, self.canal[1], self.canal[2])
            if curCanal == self.oldCanal:
                return

            self.oldCanal = curCanal
            self.last_channel = self.canal[2]
            self._reset_star()
            self.pending_title = self.get_search_title(
                self.canal[5], self.canal[4], self.canal[3])

            skip_title, skip_word = should_skip_title(self.pending_title)
            if skip_title:
                safe_log(f"CssStar skipping title: original='{self.canal[2]}' | matched='{skip_word}'")
                self._hide_star()
                return

            base = self.storage_path if str(self.storage_path).endswith(
                "/") else str(self.storage_path) + "/"
            self.pending_info_file = f"{base}{self.pending_title}.json"
            self.retry_count = 0

            self._start_json_retry()

        except Exception as e:
            safe_log(f"CssStar infos error: {e!s}", "ERROR")
            self.oldCanal = None

    def _start_json_retry(self):
        if self._json_timer.isActive():
            self._json_timer.stop()
        self._json_timer.start(100, True)

    def _retry_json_read(self):
        try:
            if not self.instance:
                safe_log("CssStar retry aborted: widget not ready")
                return

            current_title = self.canal[2] if self.canal and len(
                self.canal) > 2 else self.last_channel
            if not current_title:
                safe_log("CssStar retry waiting: no current title yet")
                self.retry_count += 1
                if self.retry_count < self.max_retries:
                    self._json_timer.start(self.retry_interval_ms, True)
                else:
                    self._hide_star()
                return

            info_file = self.pending_info_file
            if not info_file:
                safe_log("CssStar retry aborted: no pending file")
                self._hide_star()
                return

            if exists(info_file):
                try:
                    if getsize(info_file) > 0:
                        with open(info_file, "r") as f:
                            data = json_load(f)
                        safe_log(
                            f"CssStar loaded cached json | file='{info_file}'")
                        self.process_data(data)
                        return
                    else:
                        safe_log(
                            f"CssStar JSON file is empty (0 bytes): {info_file}")
                except Exception as e:
                    safe_log(f"CssStar invalid json, removing: {info_file} | error={e!s}", "WARNING")
                    try:
                        remove(info_file)
                    except Exception:
                        pass

            self._hide_star()
            self.retry_count += 1
            if self.retry_count < self.max_retries:
                safe_log(f"CssStar waiting for json | try='{self.retry_count}/{self.max_retries}' | file='{info_file}'")
                self._json_timer.start(self.retry_interval_ms, True)
            else:
                safe_log(
                    f"CssStar json not found after retries | file='{info_file}'")
                self._hide_star()

        except Exception as e:
            safe_log(f"CssStar _retry_json_read error: {e!s}", "ERROR")
            self._hide_star()

    def process_data(self, data):
        try:
            self._delayed_ui_update(data)
        except Exception as e:
            safe_log(f"CssStar process_data error: {e!s}", "ERROR")

    def _load_image_robustly(self, path):
        """Safely loads an image, handling PNG/JPG differences for older boxes"""
        if not path or not exists(path):
            safe_log(f"Image missing or invalid path: {path}", "ERROR")
            return None

        if path.lower().endswith(".png"):
            return loadPNG(path)
        return loadJPG(path)

    def _delayed_ui_update(self, data):
        try:
            if not self.instance:
                return

            current_title = self.canal[2] if self.canal and len(
                self.canal) > 2 else self.last_channel
            if not current_title or current_title != self.last_channel:
                return

            rating = data.get('vote_average', 0)

            if not rating and data.get('imdbRating') not in (None, '', 'N/A'):
                try:
                    rating = float(data.get('imdbRating'))
                except Exception:
                    rating = 0

            try:
                rtng = min(int(float(rating) * 10), 100) if rating else 0
            except Exception:
                rtng = 0

            if rtng <= 0:
                safe_log(f"CssStar no usable rating | title='{self.pending_title}'")
                self._hide_star()
                return

            rtng = min(rtng, 100)

            filled_pix = self._get_skin_filled_pixmap()
            background_pix = self._get_skin_star_background()

            img_fill = self._load_image_robustly(filled_pix)
            img_bg = self._load_image_robustly(background_pix)

            # If the fill image is missing entirely, abort to prevent drawing a white box
            if not img_fill:
                safe_log(
                    "Aborting star drawing because filled pixmap is missing", "ERROR")
                self._hide_star()
                return

            with self.lock:
                self.instance.setRange(0, 100)

                # --- FIX: Force OpenBH to honor transparency ---
                if hasattr(self.instance, "setTransparent"):
                    try:
                        self.instance.setTransparent(True)
                    except Exception:
                        pass

                # Apply explicit alphatest blend modes (1 = BLEND)
                if hasattr(self.instance, "setAlphatest"):
                    try:
                        self.instance.setAlphatest(1) # ALPHATEST_BLEND
                    except Exception:
                        try:
                            self.instance.setAlphatest(2)
                        except Exception:
                            pass

                self.instance.setPixmap(img_fill)

                # Some OpenATV/Enigma2 cores support setBackgroundPixmap on eSlider, some don't
                if img_bg and hasattr(self.instance, "setBackgroundPixmap"):
                    try:
                        self.instance.setBackgroundPixmap(img_bg)
                    except Exception:
                        pass

                self.instance.setValue(rtng)
                self.instance.show()

        except Exception as e:
            safe_log(f"CssStar UI update skipped: {e!s}", "ERROR")

    def postWidgetCreate(self, instance):
        if self.instance is not None:
            self.instance.setRange(self.__start, self.__end)

    def setRange(self, range):
        (self.__start, self.__end) = range
        if self.instance is not None:
            self.instance.setRange(self.__start, self.__end)

    def getRange(self):
        return self.__start, self.__end
