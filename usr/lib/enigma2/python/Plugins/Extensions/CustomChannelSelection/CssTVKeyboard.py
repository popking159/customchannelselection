#!/usr/bin/python
# -*- coding: utf-8 -*-
import os

from enigma import (  # type: ignore
    RT_HALIGN_CENTER,
    RT_VALIGN_CENTER,
    eListboxPythonMultiContent,
    eTimer,
    gFont,
)
from Screens.Screen import Screen
from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.MenuList import MenuList

from . import _
from .res_utils import get_adapted_skin, scale_coord, is_wqhd


def get_theme_color_hex():
    try:
        from .api_config import cfg
        return int(cfg.highlight_color.value, 16)
    except Exception:
        try:
            from Components.config import config
            return int(config.plugins.Css.highlight_color.value, 16)
        except Exception:
            return 0x43A047


def get_keyboard_style():
    try:
        from .api_config import cfg
        return cfg.keyboard_style.value
    except Exception:
        try:
            from Components.config import config
            return config.plugins.Css.keyboard_style.value
        except Exception:
            return "android_3d"


KEYS_NORMAL = [
    "1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "-", "=",
    "q", "w", "e", "r", "t", "y", "u", "i", "o", "p", "[", "]",
    "a", "s", "d", "f", "g", "h", "j", "k", "l", ";", "'", "\\",
    "`", "z", "x", "c", "v", "b", "n", "m", ",", ".", "/", "@",
    "SHIFT", "SPACE", "CLEAR", "BACK", "EXIT", "OK"
]

KEYS_SHIFT = [
    "!", "@", "#", "$", "%", "^", "&", "*", "(", ")", "_", "+",
    "Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P", "{", "}",
    "A", "S", "D", "F", "G", "H", "J", "K", "L", ":", '"', "|",
    "~", "Z", "X", "C", "V", "B", "N", "M", "<", ">", "?", "@",
    "SHIFT", "SPACE", "CLEAR", "BACK", "EXIT", "OK"
]

KEYS_ARABIC = [
    "1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "-", "=",
    "ض", "ص", "ث", "ق", "ف", "غ", "ع", "ه", "خ", "ح", "ج", "د",
    "ش", "س", "ي", "ب", "ل", "ا", "ت", "ن", "م", "ك", "ط", "ذ",
    "ئ", "ء", "ؤ", "ر", "لا", "ى", "ة", "و", "ز", "ظ", ",", ".",
    "SHIFT", "SPACE", "CLEAR", "BACK", "EXIT", "OK"
]

KEYCAP_PIXMAPS = {}


def get_keycap_pixmap(name):
    if name in KEYCAP_PIXMAPS:
        return KEYCAP_PIXMAPS[name]

    base_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(base_dir, "keyboard_3d", name),
        os.path.join(base_dir, "icons", name),
        "/usr/lib/enigma2/python/Plugins/Extensions/CustomChannelSelection/keyboard_3d/" + name,
        "/usr/lib/enigma2/python/Plugins/Extensions/Luka/keyboard_3d/" + name,
        "/usr/lib/enigma2/python/Plugins/Extensions/MyStreamer/keyboard_3d/" + name,
    ]

    for path in candidates:
        if os.path.exists(path):
            try:
                from Tools.LoadPixmap import LoadPixmap
                px = LoadPixmap(path)
                if px:
                    KEYCAP_PIXMAPS[name] = px
                    return px
            except Exception:
                pass
            try:
                from enigma import loadPNG  # type: ignore
                px = loadPNG(path)
                if px:
                    KEYCAP_PIXMAPS[name] = px
                    return px
            except Exception:
                pass

    KEYCAP_PIXMAPS[name] = None
    return None


def build_kbd_row(keys_slice, row_start_idx, selected_key, theme_hex, shift_mode, style="android_3d"):
    res = [keys_slice]
    x = 0
    wqhd = is_wqhd()
    h = scale_coord(76)

    for i, key in enumerate(keys_slice):
        idx = row_start_idx + i
        is_selected = (idx == selected_key)
        is_wide = key in ("SHIFT", "SPACE", "CLEAR", "BACK", "EXIT", "OK")

        if wqhd:
            w = int(196 * 4 // 3) if is_wide else int(98 * 4 // 3)
        else:
            w = 196 if is_wide else 98

        disp = "" if key == "SPACE" else key
        if key == "BACK":
            disp = "Del"
        elif key == "CLEAR":
            disp = "Clr"
        elif key == "SHIFT":
            if shift_mode == 0:
                disp = "ABC"
            elif shift_mode == 1:
                disp = "عربي"
            else:
                disp = "abc"

        pad = scale_coord(2)
        pad4 = scale_coord(4)
        pad6 = scale_coord(6)
        pad8 = scale_coord(8)

        if style == "android_3d":
            # --- Android 3D Keycap Styling ---
            fg = 0xFFFFFF if is_selected else 0xE0E0E0
            if is_selected:
                png_name = "key_wide_selected.png" if is_wide else "key_selected.png"
            else:
                if key == "SHIFT":
                    png_name = "key_wide_blue.png"
                    fg = 0xFFFFFF
                elif key == "BACK":
                    png_name = "key_wide_yellow.png"
                    fg = 0xFFFFFF
                elif key == "OK":
                    png_name = "key_wide_green.png"
                    fg = 0xFFFFFF
                elif key == "EXIT":
                    png_name = "key_wide_red.png"
                    fg = 0xFFFFFF
                elif is_wide:
                    png_name = "key_wide_normal.png"
                    fg = 0xEEEEEE
                else:
                    png_name = "key_normal.png"

            pixmap = get_keycap_pixmap(png_name)
            if pixmap:
                res.append((eListboxPythonMultiContent.TYPE_PIXMAP_ALPHABLEND,
                           x + pad, pad, w - pad4, h - pad4, pixmap))
                res.append((eListboxPythonMultiContent.TYPE_TEXT, x + pad, pad, w - pad4, h - pad8, 0,
                           RT_HALIGN_CENTER | RT_VALIGN_CENTER, disp, fg, fg, 0, 0))
            else:
                # Multi-layer 3D elevation fallback
                res.append((eListboxPythonMultiContent.TYPE_RECT, x + scale_coord(3), scale_coord(5), w - pad6, h - pad6,
                           0x000000, 0x000000, 0, None, None, scale_coord(10), scale_coord(15)))
                bevel_col = 0x141A22 if not is_selected else 0xB55400
                res.append((eListboxPythonMultiContent.TYPE_RECT, x + pad, scale_coord(3), w - pad4, h - scale_coord(5),
                           bevel_col, bevel_col, 0, None, None, scale_coord(10), scale_coord(15)))
                bg = theme_hex if is_selected else (
                    0x222C38 if not is_wide else 0x344254)
                res.append((eListboxPythonMultiContent.TYPE_RECT, x + pad, pad, w - pad4, h - scale_coord(7),
                           bg, bg, 0, None, None, scale_coord(10), scale_coord(15)))
                res.append((eListboxPythonMultiContent.TYPE_TEXT, x + pad, pad, w - pad4, h - pad8, 0,
                           RT_HALIGN_CENTER | RT_VALIGN_CENTER, disp, fg, fg, 0, 0))

        elif style == "modern_dark":
            # --- Modern Dark Glass Styling (Sleek Cyan/Neon Accent) ---
            if is_selected:
                bg = 0x0A2B42  # Deep luminous cyan background
                fg = 0xFFFFFF
                border_color = 0x00E5FF  # Glowing neon cyan outline
            else:
                if key == "SHIFT":
                    bg = 0x1A365D
                    fg = 0x90CAF9
                    border_color = 0x2A4365
                elif key == "BACK":
                    bg = 0x5C3800
                    fg = 0xFFE082
                    border_color = 0x744210
                elif key == "OK":
                    bg = 0x1C4524
                    fg = 0xA5D6A7
                    border_color = 0x22543D
                elif key == "EXIT":
                    bg = 0x5C1D1D
                    fg = 0xEF9A9A
                    border_color = 0x742A2A
                elif is_wide:
                    bg = 0x1C2533
                    fg = 0xCFD8DC
                    border_color = 0x303E4D
                else:
                    bg = 0x161E29
                    fg = 0xE0E0E0
                    border_color = 0x263342

            # Glass background card
            res.append((eListboxPythonMultiContent.TYPE_RECT, x + pad, pad, w - pad4, h - pad4,
                       bg, bg, 1, border_color, border_color, scale_coord(12), scale_coord(15)))
            # Top highlight sheen line
            res.append((eListboxPythonMultiContent.TYPE_RECT, x + pad6, pad4, w - scale_coord(12), scale_coord(2),
                       0x44FFFFFF, 0x44FFFFFF, 0, None, None, scale_coord(6), scale_coord(15)))
            # Text label
            res.append((eListboxPythonMultiContent.TYPE_TEXT, x + pad, pad, w - pad4, h - pad6, 0,
                       RT_HALIGN_CENTER | RT_VALIGN_CENTER, disp, fg, fg, 0, 0))

        else:
            # --- Classic Flat TV Keyboard Styling ---
            if is_selected:
                bg = theme_hex
                fg = 0xFFFFFF
            else:
                if key == "SHIFT":
                    bg = 0x1B5EBE
                    fg = 0xFFFFFF
                elif key == "BACK":
                    bg = 0xB58900
                    fg = 0xFFFFFF
                elif key == "OK":
                    bg = 0x1F771F
                    fg = 0xFFFFFF
                elif key == "EXIT":
                    bg = 0x9F1313
                    fg = 0xFFFFFF
                elif is_wide:
                    bg = 0x344254
                    fg = 0xEEEEEE
                else:
                    bg = 0x222C38
                    fg = 0xE0E0E0

            res.append((eListboxPythonMultiContent.TYPE_RECT, x + pad, pad, w - pad4, h - pad4,
                       bg, bg, 0, None, None, scale_coord(10), scale_coord(15)))
            res.append((eListboxPythonMultiContent.TYPE_TEXT, x + pad, pad, w - pad4, h - pad4, 0,
                       RT_HALIGN_CENTER | RT_VALIGN_CENTER, disp, fg, fg, 0, 0))

        x += w

    return res


# ==============================================================================
# KEYBOARD SKINS (Android 3D, Modern Dark Glass, Classic)
# ==============================================================================

SKIN_ANDROID_3D = """
<screen name="CssTVKeyboard" position="center,center" size="1320,680" flags="wfNoBorder" backgroundColor="transparent">
    <!-- Elevated Dark 3D Background Card -->
    <eLabel position="0,0" size="1320,680" backgroundColor="#180D1117" cornerRadius="28" zPosition="-99" />
    <eLabel position="0,0" size="1320,680" borderWidth="2" borderColor="#2E3B4E" cornerRadius="28" zPosition="-98" />

    <!-- Title & Prompt Header -->
    <widget name="header" position="72,20" size="850,48" font="Regular;36" halign="left" valign="center" foregroundColor="#ECEFF1" transparent="1" />
    <widget name="prompt" position="72,20" size="850,48" font="Regular;36" halign="left" valign="center" foregroundColor="#ECEFF1" transparent="1" />
    <widget source="global.CurrentTime" render="Label" position="924,24" size="324,40" font="Regular;26" halign="right" valign="center" transparent="1" foregroundColor="#90A4AE">
        <convert type="ClockToText">Format:%a %d.%m | %H:%M</convert>
    </widget>

    <!-- Elevated 3D Input Display Bar -->
    <eLabel position="72,75" size="1176,66" backgroundColor="#1A222C" cornerRadius="16" zPosition="1" />
    <eLabel position="72,75" size="1176,66" borderWidth="2" borderColor="#37474F" cornerRadius="16" zPosition="2" />
    <widget name="text" position="90,76" size="1140,64" font="Regular;40" halign="left" valign="center" foregroundColor="#FFD54F" backgroundColor="#1A222C" transparent="1" zPosition="3" />

    <!-- 3D Keycap Grid -->
    <widget name="list" position="72,155" size="1176,400" selectionDisabled="1" transparent="1" scrollbarMode="showNever" zPosition="4" />

    <!-- Android 3D Action Pill Buttons -->
    <eLabel position="72,580" size="270,52" backgroundColor="#9F1313" cornerRadius="14" zPosition="2" />
    <widget name="key_red" position="72,580" zPosition="3" size="270,52" font="Regular;26" halign="center" valign="center" foregroundColor="#FFFFFF" transparent="1" />

    <eLabel position="374,580" size="270,52" backgroundColor="#1F771F" cornerRadius="14" zPosition="2" />
    <widget name="key_green" position="374,580" zPosition="3" size="270,52" font="Regular;26" halign="center" valign="center" foregroundColor="#FFFFFF" transparent="1" />

    <eLabel position="676,580" size="270,52" backgroundColor="#B58900" cornerRadius="14" zPosition="2" />
    <widget name="key_yellow" position="676,580" zPosition="3" size="270,52" font="Regular;26" halign="center" valign="center" foregroundColor="#FFFFFF" transparent="1" />

    <eLabel position="978,580" size="270,52" backgroundColor="#1B5EBE" cornerRadius="14" zPosition="2" />
    <widget name="key_blue" position="978,580" zPosition="3" size="270,52" font="Regular;26" halign="center" valign="center" foregroundColor="#FFFFFF" transparent="1" />
</screen>
"""

SKIN_MODERN_DARK = """
<screen name="CssTVKeyboard" position="center,center" size="1280,680" flags="wfNoBorder" backgroundColor="transparent">
    <!-- Modern Dark Glass Card (Solid Dark Finish with Cyan Glow Border) -->
    <eLabel position="0,0" size="1280,680" backgroundColor="#150B0F15" cornerRadius="24" zPosition="-99" />
    <eLabel position="0,0" size="1280,680" borderWidth="2" borderColor="#00B0FF" cornerRadius="24" zPosition="-98" />

    <!-- Modern Header -->
    <widget name="header" position="52,20" size="860,45" font="Regular;34" halign="left" valign="center" foregroundColor="#00E5FF" transparent="1" />
    <widget name="prompt" position="52,20" size="860,45" font="Regular;34" halign="left" valign="center" foregroundColor="#00E5FF" transparent="1" />
    <widget source="global.CurrentTime" render="Label" position="910,22" size="318,40" font="Regular;26" halign="right" valign="center" transparent="1" foregroundColor="#90A4AE">
        <convert type="ClockToText">Format:%a %d.%m | %H:%M</convert>
    </widget>

    <!-- Floating Dark Glass Input Bar -->
    <eLabel position="52,75" size="1176,66" backgroundColor="#1A141D26" cornerRadius="14" zPosition="1" />
    <eLabel position="52,75" size="1176,66" borderWidth="2" borderColor="#00838F" cornerRadius="14" zPosition="2" />
    <widget name="text" position="70,76" size="1140,64" font="Regular;40" halign="left" valign="center" foregroundColor="#FFFFFF" backgroundColor="#1A141D26" transparent="1" zPosition="3" />

    <!-- Key Grid Area -->
    <widget name="list" position="52,155" size="1176,400" selectionDisabled="1" transparent="1" scrollbarMode="showNever" zPosition="4" />

    <!-- Modern Pill Action Buttons -->
    <eLabel position="52,580" size="270,50" backgroundColor="#8B0000" cornerRadius="12" zPosition="2" />
    <widget name="key_red" position="52,580" zPosition="3" size="270,50" font="Regular;26" halign="center" valign="center" foregroundColor="#FFFFFF" transparent="1" />

    <eLabel position="354,580" size="270,50" backgroundColor="#006400" cornerRadius="12" zPosition="2" />
    <widget name="key_green" position="354,580" zPosition="3" size="270,50" font="Regular;26" halign="center" valign="center" foregroundColor="#FFFFFF" transparent="1" />

    <eLabel position="656,580" size="270,50" backgroundColor="#8B6508" cornerRadius="12" zPosition="2" />
    <widget name="key_yellow" position="656,580" zPosition="3" size="270,50" font="Regular;26" halign="center" valign="center" foregroundColor="#FFFFFF" transparent="1" />

    <eLabel position="958,580" size="270,50" backgroundColor="#00468B" cornerRadius="12" zPosition="2" />
    <widget name="key_blue" position="958,580" zPosition="3" size="270,50" font="Regular;26" halign="center" valign="center" foregroundColor="#FFFFFF" transparent="1" />
</screen>
"""

SKIN_CLASSIC = """
<screen name="CssTVKeyboard" position="center,center" size="1280,680" flags="wfNoBorder" backgroundColor="transparent">
    <eLabel position="0,0" size="1280,680" backgroundColor="#CC0B0E14" zPosition="-2" />
    <eLabel position="0,0" size="1280,680" backgroundColor="#1A222C" cornerRadius="22" zPosition="-1" />
    <eLabel position="0,0" size="1280,680" borderWidth="2" borderColor="#2E3B4E" cornerRadius="22" zPosition="-1" />

    <widget name="header" position="52,22" size="1176,45" font="Regular;34" halign="left" valign="center" foregroundColor="#FFFFFF" transparent="1" />
    <widget name="prompt" position="52,22" size="1176,45" font="Regular;34" halign="left" valign="center" foregroundColor="#FFFFFF" transparent="1" />

    <eLabel position="52,75" size="1176,66" backgroundColor="#232C39" cornerRadius="14" zPosition="0" />
    <widget name="text" position="70,76" size="1140,64" font="Regular;40" halign="left" valign="center" foregroundColor="#FFD700" backgroundColor="#232C39" transparent="1" zPosition="1" />

    <widget name="list" position="52,155" size="1176,400" scrollbarMode="showNever" transparent="1" />

    <eLabel position="52,580" size="270,50" backgroundColor="#9F1313" cornerRadius="12" zPosition="1" />
    <widget name="key_red" position="52,580" zPosition="2" size="270,50" font="Regular;26" halign="center" valign="center" foregroundColor="#FFFFFF" transparent="1" />

    <eLabel position="354,580" size="270,50" backgroundColor="#1F771F" cornerRadius="12" zPosition="1" />
    <widget name="key_green" position="354,580" zPosition="2" size="270,50" font="Regular;26" halign="center" valign="center" foregroundColor="#FFFFFF" transparent="1" />

    <eLabel position="656,580" size="270,50" backgroundColor="#B58900" cornerRadius="12" zPosition="1" />
    <widget name="key_yellow" position="656,580" zPosition="2" size="270,50" font="Regular;26" halign="center" valign="center" foregroundColor="#FFFFFF" transparent="1" />

    <eLabel position="958,580" size="270,50" backgroundColor="#1B5EBE" cornerRadius="12" zPosition="1" />
    <widget name="key_blue" position="958,580" zPosition="2" size="270,50" font="Regular;26" halign="center" valign="center" foregroundColor="#FFFFFF" transparent="1" />
</screen>
"""


# ==============================================================================
# KEYBOARD SCREEN CLASS
# ==============================================================================

class CssTVKeyboard(Screen):
    skinName = ["CssTVKeyboard", "VirtualKeyBoard",
                "LukaTVKeyboard", "VirtualKeyboard"]

    def __init__(self, session, title=_("Virtual Keyboard"), text="", is_mac=False, *args, **kwargs):
        self.keyboard_style = get_keyboard_style()
        self.is_mac = is_mac

        if self.keyboard_style == "android_3d":
            raw_skin = SKIN_ANDROID_3D
        elif self.keyboard_style == "modern_dark":
            raw_skin = SKIN_MODERN_DARK
        else:
            raw_skin = SKIN_CLASSIC

        self.skin = get_adapted_skin(raw_skin)
        Screen.__init__(self, session)
        self.session = session
        self.text = text or ""
        self.title_text = _(title) if title else _("Virtual Keyboard")
        self.shift_mode = 0  # 0=Lowercase, 1=Uppercase, 2=Arabic
        self.selected_key = 0

        self["header"] = Label(self.title_text)
        self["prompt"] = Label(self.title_text)
        self["text"] = Label(self.text + " |")

        # Action Button Legends
        self["key_red"] = Label(_("Cancel"))
        self["key_green"] = Label(_("OK"))
        self["key_yellow"] = Label(_("Delete"))
        self["key_blue"] = Label(_("Language"))

        self["list"] = MenuList(
            [], enableWrapAround=False, content=eListboxPythonMultiContent)
        self["list"].l.setFont(0, gFont("Regular", scale_coord(34)))
        self["list"].l.setItemHeight(scale_coord(78))

        # Map Remote Control Actions
        self["colorActions"] = ActionMap(["ColorActions"], {
            "red": self.close_cancel,
            "green": self.save,
            "yellow": self.backspace,
            "blue": self.toggle_shift,
        }, -2)

        self["actions"] = ActionMap(["SetupActions", "DirectionActions", "NumberActions", "OkCancelActions"], {
            "ok": self.ok_clicked,
            "save": self.save,
            "cancel": self.close_cancel,
            "left": self.move_left,
            "right": self.move_right,
            "up": self.move_up,
            "down": self.move_down,
            "0": lambda: self.key_num("0"),
            "1": lambda: self.key_num("1"),
            "2": lambda: self.key_num("2"),
            "3": lambda: self.key_num("3"),
            "4": lambda: self.key_num("4"),
            "5": lambda: self.key_num("5"),
            "6": lambda: self.key_num("6"),
            "7": lambda: self.key_num("7"),
            "8": lambda: self.key_num("8"),
            "9": lambda: self.key_num("9"),
        }, -1)

        # Blinking Cursor Timer
        self.cursor_timer = eTimer()
        try:
            self.cursor_timer_conn = self.cursor_timer.timeout.connect(
                self.blink_cursor)
        except AttributeError:
            self.cursor_timer.callback.append(self.blink_cursor)
        self.cursor_timer.start(500, False)
        self.show_cursor = True

        self.onLayoutFinish.append(self.update_list)
        self.onClose.append(self.__onClose)

    def __onClose(self):
        if hasattr(self, "cursor_timer") and self.cursor_timer:
            self.cursor_timer.stop()
            self.cursor_timer = None

    def key_num(self, n):
        self.text += str(n)
        self.update_text()

    def blink_cursor(self):
        self.show_cursor = not self.show_cursor
        self.update_text()

    def update_text(self):
        cursor = " |" if self.show_cursor else "  "
        self["text"].setText(self.text + cursor)

    def update_list(self):
        theme_hex = get_theme_color_hex()

        if self.shift_mode == 0:
            keys = KEYS_NORMAL
        elif self.shift_mode == 1:
            keys = KEYS_SHIFT
        else:
            keys = KEYS_ARABIC

        list_data = []
        list_data.append(build_kbd_row(
            keys[0:12], 0, self.selected_key, theme_hex, self.shift_mode, self.keyboard_style))
        list_data.append(build_kbd_row(
            keys[12:24], 12, self.selected_key, theme_hex, self.shift_mode, self.keyboard_style))
        list_data.append(build_kbd_row(
            keys[24:36], 24, self.selected_key, theme_hex, self.shift_mode, self.keyboard_style))
        list_data.append(build_kbd_row(
            keys[36:48], 36, self.selected_key, theme_hex, self.shift_mode, self.keyboard_style))
        list_data.append(build_kbd_row(
            keys[48:54], 48, self.selected_key, theme_hex, self.shift_mode, self.keyboard_style))

        self["list"].setList(list_data)

    # --- Grid Navigation Math ---
    def move_left(self):
        self.selected_key = 53 if self.selected_key == 0 else self.selected_key - 1
        self.update_list()

    def move_right(self):
        self.selected_key = 0 if self.selected_key == 53 else self.selected_key + 1
        self.update_list()

    def move_up(self):
        if self.selected_key >= 48:
            col = self.selected_key - 48
            self.selected_key = 36 + (col * 2)
        elif self.selected_key >= 12:
            self.selected_key -= 12
        else:
            col = self.selected_key // 2
            self.selected_key = 48 + col
        self.update_list()

    def move_down(self):
        if self.selected_key < 36:
            self.selected_key += 12
        elif self.selected_key < 48:
            col = self.selected_key - 36
            self.selected_key = 48 + (col // 2)
        else:
            col = self.selected_key - 48
            self.selected_key = col * 2
        self.update_list()

    # --- Actions ---
    def toggle_shift(self):
        self.shift_mode = (self.shift_mode + 1) % 3
        self.update_list()

    def backspace(self):
        if len(self.text) > 0:
            self.text = self.text[:-1]
            self.update_text()

    def save(self):
        if self.cursor_timer:
            self.cursor_timer.stop()
        self.close(self.text)

    def close_cancel(self):
        if self.cursor_timer:
            self.cursor_timer.stop()
        self.close(None)

    def ok_clicked(self):
        if self.shift_mode == 0:
            keys = KEYS_NORMAL
        elif self.shift_mode == 1:
            keys = KEYS_SHIFT
        else:
            keys = KEYS_ARABIC

        key = keys[self.selected_key]

        if key == "EXIT":
            self.close_cancel()
        elif key == "OK":
            self.save()
        elif key == "BACK":
            self.backspace()
        elif key == "CLEAR":
            self.text = ""
            self.update_text()
        elif key == "SHIFT":
            self.toggle_shift()
        elif key == "SPACE":
            self.text += " "
            self.update_text()
        else:
            self.text += key
            self.update_text()


# Backward compatibility aliases
VirtualKeyBoard = CssTVKeyboard
LukaTVKeyboard = CssTVKeyboard
