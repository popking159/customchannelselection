#!/usr/bin/python
###################################
# # __author__ = "Lululla"      # #
# # __copyright__ = "AGP Team"  # #
# # __created_by__ = "MNASR"    # #
###################################

import urllib.request
from datetime import datetime
from json import load as json_load
from os import makedirs
from os.path import exists, getsize, join
from threading import Thread

from enigma import ePixmap, eTimer, loadJPG  # pyright: ignore[reportMissingImports]

# Enigma2 safely loads PNGs using loadPNG (required for transparent logos)
try:
    from enigma import loadPNG  # pyright: ignore[reportMissingImports]
except ImportError:
    loadPNG = loadJPG

from Plugins.Extensions.CustomChannelSelection.api_config import cfg

from Components.Renderer.Renderer import Renderer

from .Css_lib import (
    build_search_title,
    clean_search_title,
    should_skip_title,
    smart_capitalize_title,
)
from .Css_Utils import get_company_folder, get_imovie_folder

# =========================================================
# CONFIGURABLE DEBUG FLAG
# Set to True to enable logging. Log file: /tmp/csslog/CssCompany.log
# =========================================================
DEBUG = True


def safe_log(msg, level="INFO"):
    if DEBUG or level in ["ERROR", "WARNING"]:
        try:
            log_dir = "/tmp/csslog"
            if not exists(log_dir):
                makedirs(log_dir)
            with open(join(log_dir, "CssCompany.log"), "a") as f:
                f.write("{} [{}] {}\n".format(datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"), level.upper(), msg))
        except Exception:
            pass


class CssCompany(Renderer):
    GUI_WIDGET = ePixmap

    def __init__(self):
        Renderer.__init__(self)
        self._custom_storage_path = None
        self._custom_logo_path = None
        self.company_index = 0

        self.last_event = None
        self.current_image = ""
        self.current_json = ""
        self.retry_count = 0
        self.max_retries = 6
        self.retry_interval = 5000

        self.timer = eTimer()
        self.timer.callback.append(self._retry_show_or_reload)

        if not exists(self.logo_path):
            try:
                makedirs(self.logo_path, exist_ok=True)
            except Exception:
                pass
        safe_log("CssCompany Renderer initialized", "INFO")

    @property
    def storage_path(self):
        if self._custom_storage_path:
            return self._custom_storage_path
        return get_imovie_folder(trailing_slash=True)

    @storage_path.setter
    def storage_path(self, value):
        self._custom_storage_path = str(value) if value else None

    @property
    def logo_path(self):
        if self._custom_logo_path:
            return self._custom_logo_path
        return get_company_folder()

    @logo_path.setter
    def logo_path(self, value):
        self._custom_logo_path = str(value) if value else None

    def applySkin(self, desktop, parent):
        attribs = []
        for attrib, value in self.skinAttributes:
            if attrib == "path":
                self.storage_path = str(value)
                if not self.storage_path.endswith("/"):
                    self.storage_path += "/"
            elif attrib == "logopath":
                self.logo_path = str(value)
                if not exists(self.logo_path):
                    try:
                        makedirs(self.logo_path, exist_ok=True)
                    except Exception:
                        pass
            elif attrib == "company":
                try:
                    self.company_index = int(value)
                except Exception:
                    self.company_index = 0
            else:
                attribs.append((attrib, value))

        self.skinAttributes = attribs
        return Renderer.applySkin(self, desktop, parent)

    def get_search_title(self, title, shortdesc="", fulldesc=""):
        try:
            result = build_search_title(
                title or "", shortdesc or "", fulldesc or "")
            return smart_capitalize_title(result)
        except Exception:
            return smart_capitalize_title(clean_search_title(title or ""))

    def changed(self, what):
        if not self.instance:
            return

        if not cfg.show_company.value:
            self.instance.hide()
            return

        if what is None or (what and what[0] == self.CHANGED_CLEAR):
            self.last_event = None
            self.current_image = ""
            self.current_json = ""
            self.retry_count = 0
            if self.timer.isActive():
                self.timer.stop()
            self.instance.hide()
            return

        self.event = getattr(self.source, "event", None)
        if not self.event:
            self.last_event = None
            if self.timer.isActive():
                self.timer.stop()
            self.instance.hide()
            return

        name = self.event.getEventName()
        begin = self.event.getBeginTime()
        if not name or begin is None:
            self.last_event = None
            if self.timer.isActive():
                self.timer.stop()
            self.instance.hide()
            return

        current_event_hash = name + str(begin)
        if current_event_hash != self.last_event:
            self.last_event = current_event_hash
            if self.timer.isActive():
                self.timer.stop()
            self.instance.hide()

            short_desc = self.event.getShortDescription() or ""
            ext_desc = self.event.getExtendedDescription() or ""

            clean_title = self.get_search_title(
                name.replace('\xc2\x86', '').replace('\xc2\x87', ''),
                short_desc,
                ext_desc
            )

            skip_title, skip_word = should_skip_title(clean_title)
            if skip_title:
                safe_log(f"CssCompany skipping title: original='{name}' | matched='{skip_word}'", "DEBUG")
                self.instance.hide()
                return

            self.current_json = join(
                self.storage_path, f"{clean_title}.json")
            self.retry_count = 0
            self._load_or_retry()

    def _safe_filename(self, text):
        try:
            name = str(text or "").strip()
            if not name:
                return ""
            for ch in ['/', '\\', ':', '*', '?', '"', '<', '>', '|', "'"]:
                name = name.replace(
                    ch, "_" if ch in ['/', '\\', ':', '*', '|'] else "")
            return " ".join(name.split())
        except Exception:
            return ""

    def _load_or_retry(self):
        try:
            if not exists(self.current_json) or getsize(self.current_json) <= 0:
                self._retry_later()
                return

            with open(self.current_json, "r") as f:
                data = json_load(f)

            raw_companies_list = data.get("production_companies") or []

            companies_list = [
                c for c in raw_companies_list if c.get("logo_path")]

            if len(companies_list) <= self.company_index:
                self.instance.hide()
                return

            company_item = companies_list[self.company_index]
            logo_path = str(company_item.get("logo_path") or "").strip()
            if not logo_path or logo_path.lower() == "none":
                self.instance.hide()
                return

            company_name = str(company_item.get("name") or "").strip()
            safe_company = self._safe_filename(company_name)
            if not safe_company:
                self.instance.hide()
                return

            ext = ".png" if logo_path.lower().endswith(".png") else ".jpg"
            self.current_image = join(
                self.logo_path, "%s%s" % (safe_company, ext))

            if exists(self.current_image) and getsize(self.current_image) > 100:
                self._show_image(self.current_image)
                return

            image_url = "https://image.tmdb.org/t/p/w300%s" % logo_path
            Thread(target=self._download_image, args=(
                image_url, self.current_image), daemon=True).start()

        except Exception as e:
            safe_log(f"CssCompany load error: {e!s}", "ERROR")
            self._retry_later()

    def _retry_later(self):
        self.retry_count += 1
        if self.retry_count < self.max_retries:
            if self.timer.isActive():
                self.timer.stop()
            self.timer.start(self.retry_interval, True)
        else:
            self.instance.hide()

    def _retry_show_or_reload(self):
        self._load_or_retry()

    def _download_image(self, url, image_file):
        try:
            req = urllib.request.Request(
                url, headers={'User-Agent': 'Mozilla/5.0'})
            data = urllib.request.urlopen(req, timeout=10).read()
            with open(image_file, "wb") as f:
                f.write(data)
            self.retry_count = 0
            self.timer.start(100, True)
        except Exception as e:
            safe_log(f"CssCompany image download error: {e!s}", "ERROR")
            self._retry_later()

    def _show_image(self, image_file):
        try:
            if exists(image_file) and getsize(image_file) > 100:
                if image_file.lower().endswith('.png'):
                    pix = loadPNG(image_file)
                else:
                    pix = loadJPG(image_file)

                if pix:
                    self.instance.setPixmap(pix)
                    self.instance.setScale(1)
                    self.instance.show()
                else:
                    self.instance.hide()
            else:
                self.instance.hide()
        except Exception as e:
            safe_log(f"CssCompany show image error: {e!s}", "ERROR")
            self.instance.hide()
