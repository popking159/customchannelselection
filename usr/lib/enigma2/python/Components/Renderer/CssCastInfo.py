#!/usr/bin/python
###################################
# # __author__ = "Lululla"      # #
# # __copyright__ = "AGP Team"  # #
# # __created_by__ = "MNASR"    # #
###################################

from datetime import datetime
from json import load as json_load
from os import makedirs
from os.path import exists, getsize, join

from enigma import eLabel, eTimer  # pyright: ignore[reportMissingImports]
from Plugins.Extensions.CustomChannelSelection.api_config import cfg

from Components.Renderer.Renderer import Renderer

from .Css_lib import (
    build_search_title,
    clean_search_title,
    should_skip_title,
    smart_capitalize_title,
)
from .Css_Utils import get_imovie_folder

# =========================================================
# CONFIGURABLE DEBUG FLAG
# Set to True to enable logging. Log file: /tmp/csslog/CssCastInfo.log
# =========================================================
DEBUG = True


def safe_log(msg, level="INFO"):
    if DEBUG or level in ["ERROR", "WARNING"]:
        try:
            log_dir = "/tmp/csslog"
            if not exists(log_dir):
                makedirs(log_dir)
            with open(join(log_dir, "CssCastInfo.log"), "a") as f:
                f.write("{} [{}] {}\n".format(datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"), level.upper(), msg))
        except Exception:
            pass


class CssCastInfo(Renderer):
    GUI_WIDGET = eLabel

    def __init__(self):
        Renderer.__init__(self)
        self._custom_storage_path = None
        self.cast_index = 0
        self.display_mode = "full"  # "full", "name", "character"

        self.last_event = None
        self.current_json = ""
        self.retry_count = 0
        self.max_retries = 6
        self.retry_interval = 3000

        self.timer = eTimer()
        self.timer.callback.append(self._load_or_retry)

    @property
    def storage_path(self):
        if self._custom_storage_path:
            return self._custom_storage_path
        return get_imovie_folder(trailing_slash=True)

    @storage_path.setter
    def storage_path(self, value):
        self._custom_storage_path = str(value) if value else None

    def applySkin(self, desktop, parent):
        attribs = []
        for attrib, value in self.skinAttributes:
            if attrib == "path":
                self.storage_path = str(value)
                if not self.storage_path.endswith("/"):
                    self.storage_path += "/"
            elif attrib == "cast":
                try:
                    self.cast_index = int(value)
                except Exception:
                    self.cast_index = 0
            elif attrib == "display":
                self.display_mode = str(value).strip().lower()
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

        if not cfg.show_cast_info.value:
            self.instance.hide()
            return

        if what is None or (what and what[0] == self.CHANGED_CLEAR):
            self.last_event = None
            self.current_json = ""
            self.retry_count = 0
            if self.timer.isActive():
                self.timer.stop()
            self.text = ""
            self.instance.setText("")
            self.instance.hide()
            return

        self.event = getattr(self.source, "event", None)
        if not self.event:
            self.last_event = None
            if self.timer.isActive():
                self.timer.stop()
            self.text = ""
            self.instance.setText("")
            self.instance.hide()
            return

        name = self.event.getEventName()
        begin = self.event.getBeginTime()
        if not name or begin is None:
            self.last_event = None
            if self.timer.isActive():
                self.timer.stop()
            self.text = ""
            self.instance.setText("")
            self.instance.hide()
            return

        current_event_hash = name + str(begin)
        if current_event_hash != self.last_event:
            self.last_event = current_event_hash
            if self.timer.isActive():
                self.timer.stop()
            self.text = ""
            self.instance.setText("")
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
                safe_log(f"CssCastInfo skipping title: original='{name}' | matched='{skip_word}'", "INFO")
                return

            self.current_json = join(
                self.storage_path, f"{clean_title}.json")
            self.retry_count = 0
            self._load_or_retry()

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
                self.text = ""
                self.instance.setText("")
                self.instance.hide()
                return

            cast_item = cast_list[self.cast_index]
            actor_name = str(cast_item.get("name") or "").strip()
            character_name = str(cast_item.get("character") or "").strip()

            if not actor_name and not character_name:
                self.text = ""
                self.instance.setText("")
                self.instance.hide()
                return

            if self.display_mode == "name":
                out_text = actor_name
            elif self.display_mode == "character":
                out_text = character_name
            else:
                if actor_name and character_name:
                    out_text = f"{actor_name} as {character_name}"
                else:
                    out_text = actor_name or character_name

            self.text = out_text
            self.instance.setText(out_text)
            self.instance.show()

        except Exception as e:
            safe_log(f"CssCastInfo load error: {e!s}", "ERROR")
            self._retry_later()

    def _retry_later(self):
        self.retry_count += 1
        if self.retry_count < self.max_retries:
            if self.timer.isActive():
                self.timer.stop()
            self.timer.start(self.retry_interval, True)
        else:
            self.text = ""
            self.instance.setText("")
            self.instance.hide()
