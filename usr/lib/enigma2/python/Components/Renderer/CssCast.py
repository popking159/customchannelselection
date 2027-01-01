#!/usr/bin/python
###################################
# # __author__ = "Lululla"      # #
# # __copyright__ = "AGP Team"  # #
# # __created_by__ = "MNASR"    # #
###################################

from datetime import datetime
from json import load as json_load
from os import makedirs, remove
from os.path import exists, getsize, join
from threading import Thread

from enigma import ePixmap, eTimer, loadJPG  # pyright: ignore[reportMissingImports]
from Plugins.Extensions.CustomChannelSelection.api_config import cfg

from Components.Renderer.Renderer import Renderer

from .Css_lib import (
    build_search_title,
    clean_search_title,
    should_skip_title,
    smart_capitalize_title,
)
from .Css_Requests import request_agent
from .Css_Utils import get_cast_folder, get_imovie_folder

# =========================================================
# CONFIGURABLE DEBUG FLAG
# Set to True to enable logging. Log file: /tmp/csslog/CssCast.log
# =========================================================
DEBUG = True


def safe_log(msg, level="INFO"):
    if DEBUG or level in ["ERROR", "WARNING"]:
        try:
            log_dir = "/tmp/csslog"
            if not exists(log_dir):
                makedirs(log_dir)
            with open(join(log_dir, "CssCast.log"), "a") as f:
                f.write("{} [{}] {}\n".format(datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"), level.upper(), msg))
        except Exception:
            pass


class CssCast(Renderer):
    GUI_WIDGET = ePixmap

    def __init__(self):
        Renderer.__init__(self)
        self._custom_storage_path = None
        self._custom_cast_path = None
        self.cast_index = 0

        self.last_event = None
        self.current_image = ""
        self.current_json = ""
        self.retry_count = 0
        self.max_retries = 6
        self.retry_interval = 5000

        self.timer = eTimer()
        self.timer.callback.append(self._retry_show_or_reload)

        if not exists(self.cast_path):
            try:
                makedirs(self.cast_path, exist_ok=True)
            except Exception:
                pass
        safe_log("CssCast Renderer initialized", "INFO")

    @property
    def storage_path(self):
        if self._custom_storage_path:
            return self._custom_storage_path
        return get_imovie_folder(trailing_slash=True)

    @storage_path.setter
    def storage_path(self, value):
        self._custom_storage_path = str(value) if value else None

    @property
    def cast_path(self):
        if self._custom_cast_path:
            return self._custom_cast_path
        return get_cast_folder()

    @cast_path.setter
    def cast_path(self, value):
        self._custom_cast_path = str(value) if value else None

    def applySkin(self, desktop, parent):
        attribs = []
        for attrib, value in self.skinAttributes:
            if attrib == "path":
                self.storage_path = str(value)
                if not self.storage_path.endswith("/"):
                    self.storage_path += "/"
            elif attrib == "castpath":
                self.cast_path = str(value)
                if not exists(self.cast_path):
                    try:
                        makedirs(self.cast_path, exist_ok=True)
                    except Exception:
                        pass
            elif attrib == "cast":
                try:
                    self.cast_index = int(value)
                except Exception:
                    self.cast_index = 0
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

        if not cfg.show_cast.value:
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
                safe_log(f"CssCast skipping title: original='{name}' | matched='{skip_word}'", "DEBUG")
                self.instance.hide()
                return

            self.current_json = join(
                self.storage_path, f"{clean_title}.json")
            self.retry_count = 0
            self._load_or_retry()

    def _safe_actor_filename(self, actor_name):
        try:
            name = str(actor_name or "").strip()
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

            cast_list = ((data.get("credits") or {}).get(
                "cast")) or data.get("cast") or []
            if len(cast_list) <= self.cast_index:
                self.instance.hide()
                return

            cast_item = cast_list[self.cast_index]
            profile_path = str(cast_item.get("profile_path") or "").strip()
            if not profile_path:
                self.instance.hide()
                return

            actor_name = str(cast_item.get("name") or "").strip()
            safe_actor = self._safe_actor_filename(actor_name)
            if not safe_actor:
                self.instance.hide()
                return

            self.current_image = join(self.cast_path, "%s.jpg" % safe_actor)

            if exists(self.current_image) and getsize(self.current_image) > 1000:
                self._show_image(self.current_image)
                return

            image_url = "https://image.tmdb.org/t/p/w185%s" % profile_path
            Thread(target=self._download_image, args=(
                image_url, self.current_image), daemon=True).start()

        except Exception as e:
            safe_log(f"CssCast load error: {e!s}", "ERROR")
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
            success, msg = request_agent.atomic_download(url, image_file)
            if success and request_agent.validate_image(image_file):
                self.retry_count = 0
                self.timer.start(100, True)
            else:
                raise ValueError(f"Cast image download failed or corrupted: {msg}")

        except Exception as e:
            safe_log(f"CssCast image download error: {e!s}", "ERROR")
            if exists(image_file):
                try:
                    remove(image_file)
                except Exception:
                    pass
            self._retry_later()

    def _show_image(self, image_file):
        try:
            if exists(image_file) and getsize(image_file) > 1000:
                self.instance.setPixmap(loadJPG(image_file))
                self.instance.setScale(1)
                self.instance.show()
            else:
                self.instance.hide()
        except Exception:
            self.instance.hide()
