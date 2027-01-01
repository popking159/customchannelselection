#!/usr/bin/python
###################################
# # __author__ = "Lululla"      # #
# # __copyright__ = "AGP Team"  # #
# # __modified_by__ = "MNASR"   # #
###################################

# Standard library
import threading
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from os import makedirs, remove
from os.path import exists, getsize, join
from queue import Queue
from re import compile, sub
from threading import Lock, Thread
from time import sleep, time
from traceback import format_exc, print_exc

import NavigationInstance

# Enigma2 specific imports
from enigma import (  # pyright: ignore[reportMissingImports]
    eEPGCache,
    ePixmap,
    ePoint,
    eSize,
    eTimer,
    loadJPG,
)

# Local imports
from Plugins.Extensions.CustomChannelSelection.api_config import ApiKeyManager, cfg
from ServiceReference import ServiceReference

from Components.Renderer.CssbDownloadThread import CssbDownloadThread
from Components.Renderer.Renderer import Renderer
from Components.Sources.CurrentService import CurrentService
from Components.Sources.Event import Event
from Components.Sources.EventInfo import EventInfo
from Components.Sources.ServiceEvent import ServiceEvent

from .Css_lib import (
    build_search_title,
    clean_search_title,
    should_skip_title,
    smart_capitalize_title,
)
from .Css_Utils import (
    check_disk_space,
    create_secure_log_dir,
    delete_old_files_if_low_disk_space,
    get_backdrop_folder,
    validate_media_path,
)

# =========================================================
# CONFIGURABLE DEBUG FLAG
# Set to True to enable logging. Log file: /tmp/csslog/CssBackdrop.log
# =========================================================
DEBUG = True


def safe_log(msg, level="INFO"):
    if DEBUG or level in ["ERROR", "WARNING"]:
        try:
            log_dir = "/tmp/csslog"
            if not exists(log_dir):
                makedirs(log_dir)
            with open(join(log_dir, "CssBackdrop.log"), "a") as f:
                f.write("{} [{}] {}\n".format(datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"), level.upper(), msg))
        except Exception:
            pass


secure_log_dir = create_secure_log_dir()

# Constants and global variables
epgcache = eEPGCache.getInstance()
epgcache.load()
pdb = Queue()
api_key_manager = ApiKeyManager()

extensions = ['.jpg']
autobouquet_file = None
abdb = dict()
SCAN_TIME = "02:00"


def get_search_title(title, shortdesc="", fulldesc=""):
    try:
        result = build_search_title(
            title or "", shortdesc or "", fulldesc or "")
        return smart_capitalize_title(result)
    except Exception:
        return smart_capitalize_title(clean_search_title(title or ""))


global global_cssb_auto_db
CssbDB = None
db_lock = Lock()
global_cssb_auto_db = None


class CssBackdrop(Renderer):
    GUI_WIDGET = ePixmap

    def __init__(self):
        Renderer.__init__(self)

        self._stop_event = threading.Event()
        self._active_event = threading.Event()
        self._active_event.set()
        self.backdrop_cache = {}
        self.queued_backdrops = set()
        self._custom_storage_path = None
        self.extensions = extensions
        self.providers = {}
        self.nxts = 0
        self.prime = False
        self.display_type = ""

        self.canal = [None] * 6
        self.oldCanal = None
        self.pstcanal = None
        self.pstrNm = None
        self.backrNm = None
        self.backdrop_refresh_count = 0
        self.backdrop_refresh_max = 20
        self.backdrop_refresh_delay = 300

        self.adsl = True

        if len(self.backdrop_cache) > 50:
            self.backdrop_cache.clear()

        self.show_timer = eTimer()
        self.show_timer.callback.append(self.refreshBackdrop)

        self.providers = api_key_manager.get_active_providers()

        # FIX: Restored the correct Backdrop thread variables!
        self.backdrop_db = CssbDB
        self.backdrop_auto_db = global_cssb_auto_db
        # Add these to the end of __init__
        self.anim_timer = eTimer()
        try:
            self.anim_timer_conn = self.anim_timer.timeout.connect(
                self.animate_show)
        except AttributeError:
            self.anim_timer.callback.append(self.animate_show)
        self.anim_step = 0
        self.orig_pos = None
        safe_log("CssBackdrop Renderer initialized", "INFO")

    @property
    def storage_path(self):
        if self._custom_storage_path:
            return self._custom_storage_path
        return get_backdrop_folder(trailing_slash=True)

    @storage_path.setter
    def storage_path(self, value):
        self._custom_storage_path = str(value) if value else None

    def applySkin(self, desktop, parent):
        attribs = []
        self.prime = False
        self.display_type = "normal"
        for attrib, value in self.skinAttributes:
            if attrib == "nexts":
                try:
                    self.nxts = int(value)
                except Exception:
                    self.nxts = 0
            elif attrib == "display":
                # Intercept the display attribute completely so it doesn't crash ePixmap
                self.display_type = value
                if value == "prime":
                    self.prime = True
            elif attrib == "path":
                self.storage_path = str(value)
                try:
                    if not exists(self.storage_path):
                        makedirs(self.storage_path, exist_ok=True)
                except Exception as e:
                    safe_log(
                        f"Failed to create backdrop path {self.storage_path}: {e!s}", "ERROR")
            else:
                attribs.append((attrib, value))

        self.skinAttributes = attribs

        # --- NEW: Capture exact skin position ---
        ret = Renderer.applySkin(self, desktop, parent)
        if self.instance:
            self.orig_pos = self.instance.position()
            self.orig_size = self.instance.size()
        return ret

    def changed(self, what):
        if not self.instance:
            return

        if not cfg.show_backdrop.value:
            self.instance.hide()
            return

        if what[0] not in (self.CHANGED_DEFAULT, self.CHANGED_ALL, self.CHANGED_SPECIFIC, self.CHANGED_CLEAR):
            if self.instance:
                self.instance.hide()
            return

        source = self.source
        source_type = type(source)
        servicetype = None
        service = None
        try:
            if source_type is ServiceEvent:
                service = source.getCurrentService()
                servicetype = "ServiceEvent"
            elif source_type is CurrentService:
                service = source.getCurrentServiceRef()
                servicetype = "CurrentService"
            elif source_type is EventInfo:
                service = NavigationInstance.instance.getCurrentlyPlayingServiceReference()
                servicetype = "EventInfo"
            elif source_type is Event:
                servicetype = "Event"

                if self.nxts or self.prime:
                    service = NavigationInstance.instance.getCurrentlyPlayingServiceReference()
                else:
                    if getattr(source, "event", None) is None:
                        self.oldCanal = None
                        if self.instance:
                            self.instance.hide()
                        return

                    event = source.event
                    bt = event.getBeginTime()
                    if bt is not None:
                        self.canal[1] = bt

                    event_name = sub(
                        r"[\u0000-\u001F\u007F-\u009F]", "", event.getEventName() or "")
                    if not event_name:
                        self.oldCanal = None
                        if self.instance:
                            self.instance.hide()
                        return

                    self.canal[2] = event_name
                    self.canal[3] = event.getExtendedDescription()
                    self.canal[4] = event.getShortDescription()
                    self.canal[5] = event_name
            else:
                servicetype = None

            if service is not None:
                service_str = service.toString()

                # FIX: Always pull 24 hours of EPG so nexts=2, nexts=3, and prime all work perfectly
                events = epgcache.lookupEvent(
                    ['IBDCTESX', (service_str, -1, -1, 1440)])

                if not events:
                    self.oldCanal = None
                    if self.instance:
                        self.instance.hide()
                    return

                events = sorted(
                    events, key=lambda x: x[1] if x[1] is not None else 0)

                target_idx = self.nxts
                if self.prime:
                    import time
                    now = time.time()
                    t = time.localtime(now)
                    prime_ts = time.mktime(
                        (t.tm_year, t.tm_mon, t.tm_mday, 20, 30, 0, t.tm_wday, t.tm_yday, t.tm_isdst))

                    # If 20:30 today is more than 4 hours in the past, calculate for tomorrow
                    if now > prime_ts + (4 * 3600):
                        prime_ts += 86400

                    found_idx = -1
                    for idx, evt in enumerate(events):
                        if evt[1] is not None and evt[1] >= prime_ts:
                            found_idx = idx
                            break
                    if found_idx == -1:
                        found_idx = len(events) - 1

                    target_idx = found_idx + self.nxts

                if len(events) <= target_idx:
                    self.oldCanal = None
                    if self.instance:
                        self.instance.hide()
                    return

                service_name = ServiceReference(service).getServiceName().replace(
                    '\xc2\x86', '').replace('\xc2\x87', '')

                self.canal = [None] * 6
                self.canal[0] = service_name
                self.canal[1] = events[target_idx][1]
                self.canal[2] = events[target_idx][4]
                self.canal[3] = events[target_idx][5]
                self.canal[4] = events[target_idx][6]
                self.canal[5] = self.canal[2]

                try:
                    if not autobouquet_file and service_name not in abdb:
                        abdb[service_name] = service_str
                except Exception:
                    pass

            if not servicetype or not self.canal[5]:
                self.oldCanal = None
                if self.instance:
                    self.instance.hide()
                return

            curCanal = f"{self.canal[1]}-{self.canal[2]}"
            if curCanal == self.oldCanal:
                return

            if self.instance:
                self.instance.hide()

            self.oldCanal = curCanal
            self.pstcanal = get_search_title(
                self.canal[5], self.canal[4], self.canal[3])
            if not self.pstcanal:
                return

            skip_title, skip_word = should_skip_title(self.pstcanal)
            if skip_title:
                return

            if self.pstcanal in self.backdrop_cache:
                cached_path = self.backdrop_cache[self.pstcanal]
                if checkBackdropExistence(cached_path):
                    self.showBackdrop(cached_path)
                    return

            backdrop_path = join(self.storage_path, f"{self.pstcanal}.jpg")
            self.backrNm = backdrop_path
            self.backdrop_refresh_count = 0

            if checkBackdropExistence(backdrop_path):
                if not self.showBackdrop(backdrop_path):
                    try:
                        self.show_timer.start(
                            self.backdrop_refresh_delay, True)
                    except Exception:
                        pass
            else:
                pdb.put(self.canal[:])
                self.runBackdropThread()
                try:
                    self.show_timer.start(self.backdrop_refresh_delay, True)
                except Exception:
                    pass

        except Exception as e:
            safe_log(f"Error in changed: {e!s}", "ERROR")
            if self.instance:
                self.instance.hide()
            return

    def generateBackdropPath(self):
        if len(self.canal) > 5 and self.canal[5]:
            self.pstcanal = get_search_title(
                self.canal[5], self.canal[4], self.canal[3])
            return join(self.storage_path, str(self.pstcanal) + ".jpg")
        return None

    def runBackdropThread(self):
        Thread(target=self.waitBackdrop, daemon=True).start()

    def showBackdrop(self, backdrop_path=None):
        if not self.instance:
            return False

        if not backdrop_path and self.backrNm:
            backdrop_path = self.backrNm

        if not backdrop_path or not checkBackdropExistence(backdrop_path):
            self.instance.hide()
            return False

        self.backrNm = backdrop_path

        try:
            pixmap = loadJPG(backdrop_path)
            if pixmap:
                self.instance.hide()
                self.instance.setPixmap(pixmap)
                self.instance.setScale(1)

                # --- START UNIFIED ANIMATION ---
                self.anim_step = 0
                if cfg.anim_style.value != "none":
                    self.animate_show()  # Setup frame 0 invisibly
                    self.anim_step = 0  # Reset step counter
                    self.anim_timer.start(25, False)
                else:
                    # Snaps to default if disabled
                    if getattr(self, "orig_pos", None):
                        self.instance.move(self.orig_pos)
                    if getattr(self, "orig_size", None):
                        self.instance.resize(self.orig_size)
                    try:
                        self.instance.setOpacity(255)
                    except Exception:
                        pass
                # -------------------------------

                self.instance.show()
                return True
        except Exception as e:
            safe_log(f"Backdrop load failed | file='{backdrop_path}' | error='{e!s}'", "WARNING")

        self.instance.hide()
        return False

    def refreshBackdrop(self):
        if not self.backrNm:
            return

        if self.showBackdrop(self.backrNm):
            self.backdrop_refresh_count = 0
            return

        self.backdrop_refresh_count += 1

        if self.backdrop_refresh_count < self.backdrop_refresh_max:
            try:
                self.show_timer.start(self.backdrop_refresh_delay, True)
            except Exception:
                pass
        else:
            safe_log(f"Backdrop refresh stopped | file='{self.backrNm}'", "INFO")
            self.backdrop_refresh_count = 0

    def waitBackdrop(self):
        if not self.instance or not self.canal[5]:
            return

        pstcanal = get_search_title(
            self.canal[5], self.canal[4], self.canal[3])
        backdrop_path = join(self.storage_path, "%s.jpg" % pstcanal)

        self.backrNm = backdrop_path
        self.backdrop_refresh_count = 0

        try:
            self.show_timer.start(self.backdrop_refresh_delay, True)
        except Exception:
            pass

    def animate_show(self):
        if not self.instance:
            self.anim_timer.stop()
            return

        total_steps = int(cfg.anim_speed.value)
        style = cfg.anim_style.value
        self.anim_step += 1

        if not getattr(self, "orig_pos", None) or not getattr(self, "orig_size", None):
            self.anim_timer.stop()
            return

        # 1. Calculate Ease-Out Progress (0.0 to 1.0)
        # Progress starts fast and smoothly decelerates
        p = float(self.anim_step) / total_steps
        p = p * (2 - p)
        p = min(p, 1.0)

        o_x, o_y = self.orig_pos.x(), self.orig_pos.y()
        o_w, o_h = self.orig_size.width(), self.orig_size.height()

        # Starting state defaults (matches original)
        s_x, s_y, s_w, s_h = o_x, o_y, o_w, o_h
        offset = 150  # Increased slide distance to make it very noticeable

        # 2. Apply Style Logic
        if style == "bottom_top":
            s_y = o_y + offset
        elif style == "top_bottom":
            s_y = o_y - offset
        elif style == "left_right":
            s_x = o_x - offset
        elif style == "right_left":
            s_x = o_x + offset
        elif style == "center_out":
            s_w, s_h = int(o_w * 0.2), int(o_h * 0.2)
            s_x, s_y = o_x + int((o_w - s_w)/2), o_y + int((o_h - s_h)/2)
        elif style == "top_right_enlarge":
            s_w, s_h = int(o_w * 0.2), int(o_h * 0.2)
            s_x, s_y = o_x + o_w - s_w, o_y
        elif style == "bottom_left_enlarge":
            s_w, s_h = int(o_w * 0.2), int(o_h * 0.2)
            s_x, s_y = o_x, o_y + o_h - s_h

        # 3. Interpolate Current Frame
        c_x = int(s_x + (o_x - s_x) * p)
        c_y = int(s_y + (o_y - s_y) * p)
        c_w = int(s_w + (o_w - s_w) * p)
        c_h = int(s_h + (o_h - s_h) * p)

        self.instance.move(ePoint(c_x, c_y))

        # Only invoke resize if a Zoom effect is used (saves CPU)
        if s_w != o_w or s_h != o_h:
            self.instance.resize(eSize(c_w, c_h))

        # 4. Opacity Fade
        try:
            self.instance.setOpacity(int(255 * p))
        except Exception:
            pass

        # 5. Cleanup on Finish
        if self.anim_step >= total_steps:
            self.anim_timer.stop()
            self.instance.move(ePoint(o_x, o_y))
            self.instance.resize(eSize(o_w, o_h))
            try:
                self.instance.setOpacity(255)
            except Exception:
                pass

    def check_valid_backdrop(self, path):
        try:
            if not exists(path):
                return False

            if getsize(path) < 1024:
                remove(path)
                return False

            with open(path, 'rb') as f:
                header = f.read(2)
                if header != b'\xFF\xD8':
                    remove(path)
                    return False
            return True
        except Exception as e:
            safe_log(f"Backdrop validation error: {e!s}", "ERROR")
            return False


class BackdropDB(CssbDownloadThread):
    def __init__(self, providers=None):
        super().__init__()
        self.providers = {}
        self.backdrop_cache = {}
        self.provider_engines = []
        self.pstcanal = None
        self.logdbg = None
        self.extensions = extensions
        self.queued_backdrops = set()
        self.executor = ThreadPoolExecutor(max_workers=1)
        safe_log("BackdropDB executor configured | max_workers='1'", "INFO")
        self.service_pattern = compile(
            r'^#SERVICE (\d+):([^:]+:[^:]+:[^:]+:[^:]+:[^:]+:[^:]+)')
        self.providers = api_key_manager.get_active_providers()
        self.provider_engines = self.build_providers()

    def build_providers(self):
        provider_mapping = {
            "tmdb": self.search_tmdb,
            "fanart": self.search_fanart,
            "thetvdb": self.search_tvdb,
            "elcinema": self.search_elcinema,
            "google": self.search_google,
            "omdb": self.search_omdb,
            "imdb": self.search_imdb,
            "programmetv": self.search_programmetv_google,
            "molotov": self.search_molotov_google,
        }
        return [(name, func) for name, func in provider_mapping.items() if self.providers.get(name, False)]

    def run(self):
        while True:
            canal = pdb.get()
            self.process_canal(canal)
            pdb.task_done()

    def process_canal(self, canal):
        self.executor.submit(self._process_canal_task, canal)

    def _process_canal_task(self, canal):
        try:
            self.pstcanal = get_search_title(canal[5], canal[4], canal[3])
            if not self.pstcanal:
                safe_log(f"Invalid channel name: {canal[0]}", "ERROR")
                return

            skip_title, skip_word = should_skip_title(self.pstcanal)
            if skip_title:
                safe_log(
                    f"Skipping title: original='{canal[2]}' | final_search_title='{self.pstcanal}' | matched_exclusion='{skip_word}' | channel='{canal[0]}'", "DEBUG")
                return

            backdrop_path = join(get_backdrop_folder(), f"{self.pstcanal}.jpg")

            with Lock():
                self.queued_backdrops.add(self.pstcanal)

            try:
                if self.check_valid_backdrop(backdrop_path):
                    return

                safe_log(
                    f"Starting download: original='{canal[2]}'  | final_search_title='{self.pstcanal}' | channel='{canal[0]}'", "INFO")

                sorted_providers = sorted(
                    self.provider_engines, key=lambda x: self.providers.get(x[0], 0), reverse=True)

                for provider_name, provider_func in sorted_providers:
                    try:
                        api_key = api_key_manager.get_api_key(provider_name)
                        if not api_key and provider_name in ["tmdb", "fanart", "omdb", "thetvdb"]:
                            safe_log(
                                f"Missing API key for {provider_name}", "WARNING")
                            continue

                        result = provider_func(
                            dwn_backdrop=backdrop_path,
                            title=self.pstcanal,
                            shortdesc=canal[4],
                            fulldesc=canal[3],
                            channel=canal[0],
                            api_key=api_key,
                            original_title=canal[2]
                        )

                        if result and self.check_valid_backdrop(backdrop_path):
                            safe_log(
                                f"Download successful with {provider_name}", "INFO")
                            break

                    except Exception as e:
                        safe_log(
                            f"Error with {provider_name}: {e!s}", "ERROR")
                        continue

            finally:
                with Lock():
                    self.queued_backdrops.discard(self.pstcanal)

        except Exception as e:
            safe_log(
                f"Critical error in _process_canal_task: {e!s}", "ERROR")
            safe_log(format_exc(), "ERROR")

    def check_valid_backdrop(self, path):
        try:
            if not exists(path):
                return False
            if getsize(path) < 1024:
                remove(path)
                return False
            with open(path, 'rb') as f:
                header = f.read(2)
                if header != b'\xFF\xD8':
                    remove(path)
                    return False
            return True
        except Exception as e:
            safe_log(f"backdrop validation error: {e!s}", "ERROR")
            return False

    def mark_failed_attempt(self, canal_name):
        safe_log(f"Failed attempt for {canal_name}", "DEBUG")


class BackdropAutoDB(CssbDownloadThread):
    _instance = None

    def __init__(self, providers=None, max_backdrops=1000):
        super().__init__()
        self._stop_event = threading.Event()
        self._active_event = threading.Event()
        self._scan_lock = Lock()
        self.backdrop_download_count = 0
        self.max_backdrops = max_backdrops
        self.min_disk_space = 100
        self.max_backdrop_age = 30
        self.last_scan = 0

        self.abdb = OrderedDict()
        self.service_queue = []
        self.processed_titles = OrderedDict()
        self.provider_engines = []

        self.providers = {}
        self.pstcanal = None
        self.extensions = extensions
        self.backdrop_folder = "/tmp/backdrops"
        if not exists(self.backdrop_folder):
            makedirs(self.backdrop_folder, mode=0o700)
        self.scheduled_hour = 0
        self.scheduled_minute = 0
        self.last_scheduled_run = None
        self.daemon = True
        self.force_immediate = False
        self.active = False
        self._active_event.set()

        if not cfg.bkddown.value:
            return

        if not any(api_key_manager.get_active_providers().values()):
            return

        self.active = True
        self.providers = api_key_manager.get_active_providers()
        self.backdrop_folder = self._init_backdrop_folder()
        self.provider_engines = self.build_providers()
        safe_log(
            "BackdropAutoDB: Automatic downloads ENABLED in configuration", "DEBUG")
        try:
            scan_time = cfg.bscan_time.value
            self.scheduled_hour = int(scan_time[0])
            self.scheduled_minute = int(scan_time[1])
            safe_log(
                f"Configured time: {self.scheduled_hour:02d}:{self.scheduled_minute:02d}", "DEBUG")
        except Exception as e:
            safe_log("Error parsing scan time: " + str(e), "ERROR")

        safe_log("=== INITIALIZATION COMPLETE ===", "INFO")
        safe_log("=== READY ===", "INFO")

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def build_providers(self):
        active_providers = api_key_manager.get_active_providers()
        valid_providers = []
        provider_mapping = {
            "tmdb": self.search_tmdb,
            "fanart": self.search_fanart,
            "thetvdb": self.search_tvdb,
            "elcinema": self.search_elcinema,
            "google": self.search_google,
            "omdb": self.search_omdb,
            "imdb": self.search_imdb,
            "programmetv": self.search_programmetv_google,
            "molotov": self.search_molotov_google,
        }
        for name, func in provider_mapping.items():
            if active_providers.get(name, False):
                if name in ["tmdb", "fanart", "omdb"]:
                    key = api_key_manager.get_api_key(name)
                    if not key:
                        safe_log(f"Invalid API key for {name}", "ERROR")
                        continue
                valid_providers.append((name, func))

        safe_log(
            f"Active providers: {[p[0] for p in valid_providers]}", "DEBUG")
        return valid_providers

    @property
    def active(self):
        return self._active_event.is_set()

    @active.setter
    def active(self, value):
        if value:
            self._active_event.set()
        else:
            self._active_event.clear()

    def start(self):
        if not self.is_alive():
            self.active = True
            super().start()

    def run(self):
        safe_log("BackdropAutoDB THREAD STARTED", "INFO")
        try:
            while not self._stop_event.is_set():
                if self.force_immediate:
                    safe_log("FORCED IMMEDIATE SCAN!", "DEBUG")
                    self._execute_scheduled_scan()
                    self.force_immediate = False
                    continue

                now = datetime.now()
                next_run = self._calculate_next_run(now)
                safe_log(f"Scheduled for: {next_run}", "DEBUG")

                while datetime.now() < next_run and not self._stop_event.is_set():
                    remaining = (next_run - datetime.now()).total_seconds()
                    for _ in range(int(min(remaining, 1))):
                        if self._stop_event.is_set() or self.force_immediate:
                            break
                        sleep(1)

                    if self.force_immediate:
                        safe_log("Interrupt waiting for manual scan", "DEBUG")
                        break

                if not self._stop_event.is_set():
                    safe_log("=== SCHEDULED SCAN START ===", "DEBUG")
                    self._execute_scheduled_scan()

        except Exception as e:
            safe_log(f"ERROR: {e!s}", "ERROR")
            safe_log(format_exc(), "ERROR")
        finally:
            safe_log("BackdropAutoDB STOPPED", "INFO")

    def _execute_immediate_scan(self):
        with self._scan_lock:
            safe_log("Starting immediate scan", "DEBUG")
            self._full_scan()
            self._process_services()
            self.force_immediate = False
            self._stop_event.set()
            self._stop_event.clear()

    def _calculate_next_run(self, current_time):
        if self.force_immediate:
            return current_time - timedelta(seconds=1)

        next_run = datetime(
            year=current_time.year,
            month=current_time.month,
            day=current_time.day,
            hour=self.scheduled_hour,
            minute=self.scheduled_minute,
            second=0
        )
        if next_run <= current_time:
            next_run += timedelta(days=1)

        safe_log(
            f"Next scan: {next_run.strftime('%Y-%m-%d %H:%M:%S')}", "DEBUG")
        return next_run

    def _execute_scheduled_scan(self):
        with self._scan_lock:
            if self.active:
                safe_log("Starting scheduled scan", "DEBUG")
                self._full_scan()
                self._process_services()
                self.last_scan = time()
                safe_log("Scheduled scan completed", "DEBUG")

    def stop(self):
        self.active = False
        self._active_event.set()
        if self.is_alive():
            self.join(timeout=2.0)
        safe_log("BackdropAutoDB fully stopped", "DEBUG")

    def _cleanup(self):
        self.active = False
        safe_log("BackdropAutoDB stopped gracefully", "INFO")

    def _full_scan(self):
        safe_log("Starting full service scan", "INFO")
        self.service_queue = self._load_services()
        safe_log(
            f"Scan completed, found {len(self.service_queue)} services", "INFO")

    def _load_services(self):
        services = OrderedDict()
        fav_path = "/etc/enigma2/userbouquet.favourites.tv"
        bouquets = [fav_path] if exists(fav_path) else []

        main_path = "/etc/enigma2/bouquets.tv"
        if exists(main_path):
            try:
                with open(main_path, "r") as f:
                    bouquets += [
                        "/etc/enigma2/" + line.split("\"")[1]
                        for line in f
                        if line.startswith("#SERVICE") and "FROM BOUQUET" in line
                    ]
            except Exception as e:
                safe_log(f"Error reading bouquets.tv: {e!s}", "ERROR")

        for bouquet in bouquets:
            if exists(bouquet):
                try:
                    with open(bouquet, "r", encoding="utf-8", errors="ignore") as f:
                        for line in f:
                            line = line.strip()
                            if line.startswith("#SERVICE") and "FROM BOUQUET" not in line:
                                service_ref = line[9:]
                                if self._is_valid_service(service_ref):
                                    services[service_ref] = None
                                    self.abdb[service_ref] = service_ref
                except Exception as e:
                    safe_log(
                        f"Error reading bouquet {bouquet}: {e!s}", "ERROR")

        return list(services.keys())

    def _is_valid_service(self, sref):
        parts = sref.split(':')
        if len(parts) < 6:
            return False
        return parts[3:6] != ["0", "0", "0"]

    def _process_services(self):
        for service_ref in self.abdb.values():
            try:
                events = epgcache.lookupEvent(
                    ['IBDCTESX', (service_ref, 0, -1, 1440)])
                if not events:
                    safe_log(
                        f"No EPG data for service: {service_ref}", "DEBUG")
                    continue

                for evt in events:
                    canal = self._prepare_canal_data(service_ref, evt)
                    if canal:
                        self._download_backdrop(canal)

            except Exception as e:
                safe_log(
                    f"Error processing service {service_ref}: {e!s}", "ERROR")
                print_exc()

    def _prepare_canal_data(self, service_ref, event):
        try:
            service_name = ServiceReference(service_ref).getServiceName()
            service_name = service_name.replace(
                "\xc2\x86", "").replace("\xc2\x87", "")
            raw_title = event[4] or ""
            event_name = raw_title.strip()
            if not event_name:
                return None

            clean_title = get_search_title(event_name, event[6], event[5])
            safe_log(
                f"Processing event: {event_name} -> {clean_title}", "DEBUG")

            return [
                service_name,
                event[1],
                event_name,
                event[5],
                event[6],
                clean_title,
            ]
        except Exception as e:
            safe_log(f"Failed to parse event: {e!s}", "ERROR")
            return None

    def _download_backdrop(self, canal):
        try:
            if not self._pre_download_checks(canal):
                return
            downloaded = False
            for provider_name, provider_func in self.provider_engines:
                if self._try_provider(provider_name, provider_func, canal):
                    downloaded = True
                    break
            if not downloaded:
                safe_log(f"Download failed for: {self.pstcanal}", "ERROR")
        except Exception as e:
            safe_log(f"Critical error: {e!s}", "ERROR")
            print_exc()

    def _pre_download_checks(self, canal):
        if not canal or len(canal) < 6:
            return False

        self.pstcanal = get_search_title(canal[5] or "", canal[4], canal[3])
        if not self.pstcanal:
            return False

        skip_title, skip_word = should_skip_title(self.pstcanal)
        if skip_title:
            safe_log(
                f"Skipping auto-download: original='{canal[2]}' | final_search_title='{self.pstcanal}' | matched_exclusion='{skip_word}' | channel='{canal[0]}'", "INFO")
            return False

        if self.backdrop_download_count >= self.max_backdrops:
            return False

        if not self._check_storage():
            safe_log("Download skipped due to insufficient storage", "INFO")
            return False

        if not check_disk_space(get_backdrop_folder(), 10):
            safe_log("Not enough space to download", "WARNING")
            return False

        return True

    def _try_provider(self, provider_name, provider_func, canal):
        try:
            api_key = api_key_manager.get_api_key(provider_name)
            backdrop_path = join(get_backdrop_folder(), f"{self.pstcanal}.jpg")
            result = provider_func(
                dwn_backdrop=backdrop_path,
                title=self.pstcanal,
                shortdesc=canal[4],
                fulldesc=canal[3],
                channel=canal[0],
                api_key=api_key,
                original_title=canal[2]
            )
            if result:
                safe_log(f"{provider_name} returned URL: {result}", "DEBUG")
                if self._validate_download(backdrop_path):
                    return True
            else:
                safe_log(f"{provider_name} returned no results", "DEBUG")

        except Exception as e:
            safe_log(f"Error with {provider_name}: {e!s}", "ERROR")

        return False

    def _validate_download(self, backdrop_path):
        if checkBackdropExistence(backdrop_path) and getsize(backdrop_path) > 1024:
            self.backdrop_download_count += 1
            return True
        return False

    def _init_backdrop_folder(self):
        try:
            return validate_media_path(
                get_backdrop_folder(),
                media_type="backdrops",
                min_space_mb=self.min_disk_space
            )
        except Exception as e:
            safe_log(f"backdrops folder init failed: {e!s}", "ERROR")
            fallback = "/tmp/backdrops"
            try:
                if not exists(fallback):
                    makedirs(fallback, mode=0o700)
            except BaseException:
                pass
            return fallback

    def _check_storage(self):
        try:
            self.backdrop_folder = self._init_backdrop_folder()
            if check_disk_space(self.backdrop_folder, self.min_disk_space):
                return True

            safe_log("Low disk space detected, running cleanup...", "INFO")
            delete_old_files_if_low_disk_space(
                self.backdrop_folder,
                min_free_space_mb=self.min_disk_space,
                max_age_days=self.max_backdrop_age
            )

            return check_disk_space(self.backdrop_folder, self.min_disk_space)

        except Exception as e:
            safe_log(f"Storage check failed: {e!s}", "ERROR")
            return False


def checkBackdropExistence(backdrop_path):
    return exists(backdrop_path)


def is_valid_backdrop(backdrop_path):
    return exists(backdrop_path) and getsize(backdrop_path) > 100


# download on requests
if any(api_key_manager.get_active_providers().values()):
    safe_log("Starting BackdropDB with active providers", "DEBUG")
    with db_lock:
        if CssbDB is None or not CssbDB.is_alive():
            CssbDB = BackdropDB()
            CssbDB.daemon = True
            CssbDB.start()
            safe_log("BackdropDB started with PID: %s" % CssbDB.ident, "DEBUG")
else:
    safe_log("BackdropDB not started - no active providers", "DEBUG")


# automatic download
if cfg.bkddown.value:
    safe_log("Starting BackdropAutoDB...", "DEBUG")

    if global_cssb_auto_db:
        global_cssb_auto_db.stop()
        global_cssb_auto_db = None

    global_cssb_auto_db = BackdropAutoDB()
    global_cssb_auto_db.daemon = True
    global_cssb_auto_db.start()
    safe_log("BackdropAutoDB ACTIVE", "DEBUG")
