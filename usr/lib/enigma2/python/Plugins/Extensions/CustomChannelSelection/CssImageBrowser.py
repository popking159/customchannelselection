import json
import os
import re
import shutil
import threading
from datetime import datetime

from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from enigma import eEPGCache, ePicLoad, eTimer  # type: ignore
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen
from .res_utils import get_adapted_skin

try:
    from urllib.parse import quote
    from urllib.request import Request, urlopen
except ImportError:
    from urllib import quote

    from urllib2 import Request, urlopen  # type: ignore

from Components.config import config

from .api_config import cfg

try:
    from Components.Renderer.Css_lib import (
        build_search_title,
        clean_search_title,
        quoteEventName,
        smart_capitalize_title,
        split_title_and_year,
    )
except ImportError:
    def build_search_title(t, s, f): return t
    def clean_search_title(t): return t
    def smart_capitalize_title(t): return t
    def split_title_and_year(t): return t, ""
    def quoteEventName(t): return quote(t)

try:
    lng = config.osd.language.value[:-3]
except Exception:
    lng = 'en'

# =========================================================================================
# DEVELOPMENT LOGGER
# =========================================================================================
LOG_DIR = "/var/volatile/tmp/csslog/Css_download"
LOG_FILE = os.path.join(LOG_DIR, "CssBrowser.log")


def write_log(msg):
    try:
        if not os.path.exists(LOG_DIR):
            os.makedirs(LOG_DIR)
        with open(LOG_FILE, "a") as f:
            f.write("[{}] {}\n".format(
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"), msg))
    except Exception:
        pass


# Helper functions identical to the Renderer Thread Logic
def _extract_year(description):
    try:
        year_matches = re.findall(r"19\d{2}|20\d{2}", description)
        return year_matches[0] if year_matches else ""
    except Exception:
        return ""


def checkType(shortdesc, fulldesc):
    fd = ""
    if shortdesc and shortdesc.strip():
        fd = shortdesc.splitlines()[0]
    elif fulldesc and fulldesc.strip():
        fd = fulldesc.splitlines()[0]

    text = "{} {}".format(shortdesc or "", fulldesc or "").lower()
    tv_patterns = [
        r'\bseason\s*\d+\b', r'\bs\d+\s*e\d+\b', r'\bepisode\s*\d+\b',
        r'\bep\.?\s*\d+\b', r'\bج\s*\d+\b', r'\bح\s*\d+\b'
    ]
    movie_patterns = [
        r'\bfilm\b', r'\bmovie\b', r'\bcinema\b', r'\bفيلم\b'
    ]

    srch = "multi"
    for pattern in tv_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            return "tv", fd
    for pattern in movie_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            return "movie", fd
    return srch, fd


class CssImageBrowserScreen(Screen):
    skin = """
        <screen name="CssImageBrowserScreen" position="center,center" size="1200,800" title="Image Browser" flags="wfNoBorder" backgroundColor="#232c39">
            <widget name="title_label" position="20,20" size="1160,50" font="Regular;30" halign="center" valign="center" foregroundColor="#FF6D00" backgroundColor="#232c39" transparent="1" />
            <widget name="event_label" position="20,70" size="1160,40" font="Regular;24" halign="center" valign="center" backgroundColor="#232c39" transparent="1" />
            <widget name="preview_image" position="300,130" size="600,450" alphatest="blend" zPosition="1" backgroundColor="#232c39" transparent="1" />
            <widget name="info_label" position="20,600" size="1160,40" font="Regular;24" halign="center" valign="center" foregroundColor="#00c8ff" backgroundColor="#232c39" transparent="1" />

            <widget name="key_red" position="30,710" size="200,60" font="Regular;26" halign="center" valign="center" backgroundColor="#232c39" transparent="1" />
            <eLabel position="30,770" size="200,10" backgroundColor="red" cornerRadius="5" />

            <widget name="key_green" position="250,710" size="200,60" font="Regular;26" halign="center" valign="center" backgroundColor="#232c39" transparent="1" />
            <eLabel position="250,770" size="200,10" backgroundColor="green" cornerRadius="5" />

            <widget name="key_yellow" position="470,710" size="200,60" font="Regular;26" halign="center" valign="center" backgroundColor="#232c39" transparent="1" />
            <eLabel position="470,770" size="200,10" backgroundColor="yellow" cornerRadius="5" />

            <widget name="key_blue" position="690,710" size="200,60" font="Regular;26" halign="center" valign="center" backgroundColor="#232c39" transparent="1" />
            <eLabel position="690,770" size="200,10" backgroundColor="blue" cornerRadius="5" />
        </screen>
    """

    def __init__(self, session, service, rtype):
        self.skin = get_adapted_skin(self.skin, color="#FF6D00")
        Screen.__init__(self, session)
        self.service = service
        self.rtype = rtype
        self.current_event_idx = 0
        self.current_img_idx = 0
        self.image_paths = []
        self.download_done = False
        self.error_msg = ""
        self.events = []
        self.save_title = ""

        self["title_label"] = Label(f"{self.rtype} Downloader")
        self["event_label"] = Label("Loading...")
        self["info_label"] = Label("Navigate events, then press OK to Search")
        self["preview_image"] = Pixmap()

        self["key_red"] = Label("Cancel")
        self["key_green"] = Label("Save Image")
        self["key_yellow"] = Label("Prev Event")
        self["key_blue"] = Label("Next Event")

        self["actions"] = ActionMap(["SetupActions", "ColorActions", "DirectionActions", "CssActions"], {
            "red": self.close,
            "cancel": self.close,
            "green": self.saveImage,
            "ok": self.start_fetch,
            "yellow": self.prevEvent,
            "blue": self.nextEvent,
            "left": self.prevImage,
            "right": self.nextImage,
            "nextBouq": self.nextRtype,  # Channel Up button
            "prevBouq": self.prevRtype,  # Channel Down button
        }, -1)

        self.timer = eTimer()
        self.timer.callback.append(self.check_download)
        self.onLayoutFinish.append(self.load_events)

    def load_events(self):
        if not self.service:
            self["event_label"].setText("No Channel Selected")
            return
        epgcache = eEPGCache.getInstance()
        evts = epgcache.lookupEvent(
            ['IBDCTESX', (self.service.toString(), 0, -1, 1440)])
        if evts:
            self.events = sorted(evts, key=lambda x: x[1])
        if not self.events:
            self["event_label"].setText("No EPG Data")
            return
        self.load_current_event()

    def load_current_event(self):
        self.current_event_idx = max(self.current_event_idx, 0)
        if self.current_event_idx >= len(self.events):
            self.current_event_idx = len(self.events) - 1

        evt = self.events[self.current_event_idx]
        event_name = evt[4] or ""
        self["event_label"].setText(event_name)

        # Reset view state awaiting search
        self.image_paths = []
        self["preview_image"].hide()
        self["info_label"].setText("Navigate events, then press OK to Search")

    def nextRtype(self):
        self.changeRtype(1)

    def prevRtype(self):
        self.changeRtype(-1)

    def changeRtype(self, direction):
        # Define the available render types
        rtypes = ["Poster", "Backdrop", "Logo"]

        try:
            current_idx = rtypes.index(self.rtype)
        except ValueError:
            current_idx = 0

        # Cycle to the next or previous type
        new_idx = (current_idx + direction) % len(rtypes)
        self.rtype = rtypes[new_idx]

        # Update the UI to reflect the change
        self["title_label"].setText(f"{self.rtype} Downloader")
        self["info_label"].setText(
            f"Switched to {self.rtype}. Press OK to Search")

        # Clear the current preview so it doesn't show old images
        self.image_paths = []
        self["preview_image"].hide()

    def prevEvent(self):
        if self.current_event_idx > 0:
            self.current_event_idx -= 1
            self.load_current_event()

    def nextEvent(self):
        if self.current_event_idx < len(self.events) - 1:
            self.current_event_idx += 1
            self.load_current_event()

    def prevImage(self):
        if self.image_paths and self.current_img_idx > 0:
            self.current_img_idx -= 1
            self.update_preview()

    def nextImage(self):
        if self.image_paths and self.current_img_idx < len(self.image_paths) - 1:
            self.current_img_idx += 1
            self.update_preview()

    def start_fetch(self):
        self["info_label"].setText("Searching TMDB...")
        self["preview_image"].hide()
        self.download_done = False
        self.image_paths = []
        self.current_img_idx = 0
        self.error_msg = ""
        self.thread = threading.Thread(target=self.fetch_thread)
        self.thread.daemon = True
        self.thread.start()
        self.timer.start(200, False)

    def check_download(self):
        if self.download_done:
            self.timer.stop()
            if self.error_msg:
                self["info_label"].setText(self.error_msg)
            else:
                self.update_preview()

    def update_preview(self):
        if not self.image_paths:
            return
        path = self.image_paths[self.current_img_idx]
        self["info_label"].setText(
            f"Image {self.current_img_idx + 1}/{len(self.image_paths)} (< / >) - Press GREEN to Save")

        picload = ePicLoad()
        picload.setPara((600, 450, 1, 1, False, 1, "#00000000"))
        if picload.startDecode(path, 0, 0, False) == 0:
            ptr = picload.getData()
            if ptr:
                self["preview_image"].instance.setPixmap(ptr)
                self["preview_image"].show()

    def fetch_thread(self):
        try:
            write_log("==========================================")
            write_log(f"Starting {self.rtype} Search...")

            api_key = cfg.tmdb_api.value
            if not api_key:
                self.error_msg = "No TMDB API Key Configured"
                write_log(self.error_msg)
                self.download_done = True
                return

            # --- 1. SAFETY CHECK: Ensure EPG exists ---
            if getattr(self, "events", None) is None or not self.events or self.current_event_idx >= len(self.events):
                self.error_msg = "No EPG data available to search."
                write_log(self.error_msg)
                self.download_done = True
                return

            # --- 2. SAFE TUPLE EXTRACTION ---
            evt = self.events[self.current_event_idx]
            tuple_len = len(evt)

            # Safely grab the fields without assuming a fixed tuple length
            event_name = evt[4] if tuple_len > 4 else (
                evt[3] if tuple_len > 3 else "")
            ext_desc = evt[5] if tuple_len > 5 else ""
            short_desc = evt[6] if tuple_len > 6 else ""

            event_name = event_name or ""
            short_desc = short_desc or ""
            ext_desc = ext_desc or ""
            # --------------------------------

            # 1. Clean Title
            try:
                clean_input_title = build_search_title(
                    event_name, short_desc, ext_desc)
                clean_input_title = smart_capitalize_title(clean_input_title)
            except Exception:
                clean_input_title = smart_capitalize_title(
                    clean_search_title(event_name))

            # 2. Split Year
            try:
                split_title, forced_year = split_title_and_year(
                    clean_input_title)
            except Exception:
                split_title, forced_year = clean_input_title, ""

            title_safe = re.sub(
                r"\s*[\(\[]\s*(?:19|20)\d{2}\s*[\)\]]\s*", " ", split_title)
            title_safe = re.sub(r"(?<!^)\s+(?:19|20)\d{2}\s*$", "", title_safe)
            title_safe = re.sub(r"\s+", " ", title_safe).strip()

            write_log(f"Final Event Name (title_safe): '{title_safe}'")

            # 3. Check Type & Year
            srch, fd = checkType(short_desc, ext_desc)
            desc_year = _extract_year(fd)
            year = forced_year or desc_year

            # 4. Construct Exact URL
            url = f"https://api.themoviedb.org/3/search/{srch}?api_key={api_key}&query={quoteEventName(title_safe)}"
            if year and srch in ("movie", "multi"):
                url += f"&year={year}"

            write_log(f"Search Link: {url}")

            req = Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            data = json.loads(urlopen(req, timeout=5).read().decode('utf-8'))

            if not data.get("results"):
                self.error_msg = f"No results found on TMDB for '{title_safe}'"
                write_log(self.error_msg)
                self.download_done = True
                return

            # Filter valid movie/tv results (drop "person" profiles, etc.)
            valid_results = []
            for r in data.get("results", []):
                m_type = str(r.get("media_type", srch if srch !=
                             "multi" else "movie")).lower()
                if m_type == "serie":
                    m_type = "tv"
                if m_type in ("movie", "tv"):
                    r["media_type"] = m_type
                    valid_results.append(r)

            if not valid_results:
                self.error_msg = f"No movie/tv results found on TMDB for '{title_safe}'"
                write_log(self.error_msg)
                self.download_done = True
                return

            # Take Best/First Valid Result
            res = valid_results[0]
            media_type = res["media_type"]
            item_id = res.get("id")

            write_log(f"Matched item_id: {item_id} | media_type: {media_type}")

            # 5. Fetch Images with Priority Languages
            img_url = f"https://api.themoviedb.org/3/{media_type}/{item_id}/images?api_key={api_key}"
            img_url += "&include_image_language=en,ar,fr,de,null"

            write_log(f"Images Link: {img_url}")

            req_img = Request(img_url, headers={'User-Agent': 'Mozilla/5.0'})
            img_data = json.loads(
                urlopen(req_img, timeout=5).read().decode('utf-8'))

            key_map = {"Poster": "posters",
                       "Backdrop": "backdrops", "Logo": "logos"}
            images = img_data.get(key_map[self.rtype], [])

            if not images:
                self.error_msg = f"No {self.rtype}s found for '{title_safe}'"
                write_log(self.error_msg)
                self.download_done = True
                return

            # Log language distribution
            lang_counts = {}
            for img in images:
                lang = img.get("iso_639_1")
                lang_key = lang if lang else "null"
                lang_counts[lang_key] = lang_counts.get(lang_key, 0) + 1

            write_log(f"Total {self.rtype}s found per language: {lang_counts}")

            # Sort explicitly by language priority: English -> Arabic -> French -> German -> Null
            lang_priority = ["en", "ar", "fr", "de", "null"]

            def get_lang_rank(img):
                lang = img.get("iso_639_1")
                lang_key = lang if lang else "null"
                try:
                    return lang_priority.index(lang_key)
                except ValueError:
                    return 99

            images.sort(key=get_lang_rank)
            images = images[:10]

            tmp_folder = "/tmp/Css_download/" + self.rtype
            if not os.path.exists(tmp_folder):
                os.makedirs(tmp_folder)

            ext = ".png" if self.rtype == "Logo" else ".jpg"
            paths = []

            # 6. Apply Exact Same Resolutions as the Renderer Downloaders
            res_prefix = "w185" if self.rtype == "Poster" else "w780" if self.rtype == "Backdrop" else "w500"

            for i, img in enumerate(images):
                file_path = os.path.join(tmp_folder, f"img_{i}{ext}")
                dl_url = "https://image.tmdb.org/t/p/{}{}".format(
                    res_prefix, img["file_path"])

                with open(file_path, "wb") as f:
                    f.write(urlopen(Request(dl_url, headers={
                            'User-Agent': 'Mozilla/5.0'}), timeout=5).read())
                paths.append(file_path)

            self.image_paths = paths
            self.save_title = title_safe
            self.error_msg = ""
            self.download_done = True
            write_log(f"Successfully downloaded {len(paths)} images to cache.")

        except Exception as e:
            self.error_msg = "Error: " + str(e)
            write_log(self.error_msg)
            self.download_done = True

    def saveImage(self):
        if not self.image_paths or self.current_img_idx >= len(self.image_paths):
            return

        src = self.image_paths[self.current_img_idx]
        ext = ".png" if self.rtype == "Logo" else ".jpg"

        try:
            from Components.Renderer.Css_Utils import (
                get_backdrop_folder,
                get_logo_folder,
                get_poster_folder,
            )
            poster_dir = get_poster_folder(trailing_slash=True)
            backdrop_dir = get_backdrop_folder(trailing_slash=True)
            logo_dir = get_logo_folder(trailing_slash=True)
        except ImportError:
            poster_dir = "/media/hdd/poster/"
            backdrop_dir = "/media/hdd/backdrop/"
            logo_dir = "/media/hdd/logo/"

        if self.rtype == "Poster":
            dest_dir = poster_dir
        elif self.rtype == "Backdrop":
            dest_dir = backdrop_dir
        else:
            dest_dir = logo_dir

        if not os.path.exists(dest_dir):
            os.makedirs(dest_dir)

        dest = os.path.join(dest_dir, self.save_title + ext)

        shutil.copy2(src, dest)
        write_log(f"User saved selected image to: {dest}")
        self.session.open(
            MessageBox, f"Saved successfully to:\n{dest}", MessageBox.TYPE_INFO)
