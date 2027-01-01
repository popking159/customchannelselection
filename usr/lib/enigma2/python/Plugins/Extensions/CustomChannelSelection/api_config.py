import os
from time import localtime, mktime

from Components.config import (
    ConfigClock,
    ConfigInteger,
    ConfigOnOff,
    ConfigSelection,
    ConfigSubsection,
    ConfigText,
    ConfigYesNo,
    config,
    configfile,
)


def calcTime(hours, minutes):
    now_time = localtime()
    return mktime((now_time.tm_year, now_time.tm_mon, now_time.tm_mday, hours, minutes, 0, now_time.tm_wday, now_time.tm_yday, now_time.tm_isdst))


# Initialize the CSS Config Subsection
config.plugins.Css = ConfigSubsection()

# API Toggles
config.plugins.Css.actapi = ConfigOnOff(default=True)
config.plugins.Css.tmdb = ConfigOnOff(default=True)
config.plugins.Css.load_tmdb_api = ConfigYesNo(default=False)

# TMDB API Key
config.plugins.Css.tmdb_api = ConfigText(
    default="3c3efcf47c3577558812bb9d64019d65", visible_width=50, fixed_size=False)

# UI List Toggles
config.plugins.Css.resolution_mode = ConfigSelection(
    default="auto",
    choices=[
        ("auto", "Auto Detect (Desktop Resolution)"),
        ("fhd", "Full HD (1920x1080)"),
        ("wqhd", "WQHD (2560x1440)")
    ]
)
config.plugins.Css.keyboard_style = ConfigSelection(
    default="android_3d",
    choices=[
        ("android_3d", "Android 3D"),
        ("modern_dark", "Modern Dark Glass"),
        ("classic", "Classic TV Keyboard")
    ]
)
config.plugins.Css.list_image = ConfigSelection(
    default="picon", choices=[("picon", "Picons"), ("backdrop", "Backdrops")])
config.plugins.Css.info_panel = ConfigOnOff(default=True)

# Highlight Color & Transparency
config.plugins.Css.highlight_color = ConfigSelection(
    default="0x43A047",
    choices=[
        ("0x43A047", "Green (Default)"),
        ("0x2962FF", "Blue"),
        ("0xD50000", "Red"),
        ("0xFF6D00", "Orange"),
        ("0xAA00FF", "Purple"),
        ("0x00BFA5", "Cyan"),
        ("0xC51162", "Pink"),
        ("0x607D8B", "Blue Grey"),
        ("0xFFD600", "Gold"),
        ("0xD500F9", "Magenta")
    ]
)

config.plugins.Css.highlight_alpha = ConfigSelection(
    default="0x00000000",
    choices=[
        ("0x00000000", "Opaque (0%)"),
        ("0x1A000000", "Slightly Transparent (10%)"),
        ("0x33000000", "Transparent (20%)"),
        ("0x4D000000", "Very Transparent (30%)")
    ]
)

# Progress Bar Colors (Foreground - Neon/Light)
config.plugins.Css.progress_fg_color = ConfigSelection(
    default="0xFF2A61",
    choices=[
        ("0xFF2A61", "Neon Pink (Default)"),
        ("0x00E5FF", "Neon Cyan"),
        ("0x39FF14", "Neon Green"),
        ("0xFFFF00", "Neon Yellow"),
        ("0xFF6D00", "Neon Orange"),
        ("0xD500F9", "Bright Magenta"),
        ("0xAA00FF", "Electric Purple"),
        ("0x2979FF", "Electric Blue"),
        ("0xB2FF59", "Lime Light"),
        ("0xFFFFFF", "Pure White")
    ]
)

# Progress Bar Colors (Background - Dark)
config.plugins.Css.progress_bg_color = ConfigSelection(
    default="0x9E9E9E",
    choices=[
        ("0x9E9E9E", "Grey (Default)"),
        ("0x424242", "Dark Grey"),
        ("0x212121", "Charcoal"),
        ("0x1A237E", "Dark Navy"),
        ("0xB71C1C", "Deep Red"),
        ("0x1B5E20", "Dark Green"),
        ("0x4A148C", "Deep Purple"),
        ("0x37474F", "Slate"),
        ("0x3E2723", "Dark Brown"),
        ("0x000000", "Black")
    ]
)

# CSS Renderer Engine Toggles
config.plugins.Css.show_backdrop = ConfigOnOff(default=True)
config.plugins.Css.show_poster = ConfigOnOff(default=True)
config.plugins.Css.show_logo = ConfigOnOff(default=True)
config.plugins.Css.show_company = ConfigOnOff(default=True)
config.plugins.Css.show_genre = ConfigOnOff(default=True)
config.plugins.Css.show_stars = ConfigOnOff(default=True)
config.plugins.Css.show_cast = ConfigOnOff(default=True)
config.plugins.Css.show_cast_info = ConfigOnOff(default=True)
config.plugins.Css.info_display_mode = ConfigOnOff(default=True)
config.plugins.Css.info_parental_mode = ConfigOnOff(default=True)

# Background Downloading & Cache
config.plugins.Css.data_path = ConfigText(
    default="", visible_width=50, fixed_size=False)
config.plugins.Css.cache = ConfigOnOff(default=False)
config.plugins.Css.pstdown = ConfigOnOff(default=False)
config.plugins.Css.bkddown = ConfigOnOff(default=False)
config.plugins.Css.pscan_time = ConfigClock(default=calcTime(0, 0))  # 00:00
config.plugins.Css.bscan_time = ConfigClock(default=calcTime(2, 0))  # 02:00

# --- DOWNLOAD SIZE CONFIGURATION ---
config.plugins.Css.download_poster_size = ConfigSelection(default="w500", choices=[
    ("w185", "Small (w185)"),
    ("w342", "Medium (w342)"),
    ("w500", "Large (w500)"),
    ("w780", "Extra Large (w780)"),
    ("original", "Original (Maximum Quality)")
])

config.plugins.Css.download_backdrop_size = ConfigSelection(default="w780", choices=[
    ("w300", "Small (w300)"),
    ("w780", "Medium (w780)"),
    ("w1280", "Large (HD 720p)"),
    ("w1920", "Extra Large (HD 1080p)"),
    ("original", "Original (Maximum Quality)")
])

# --- NEW ANIMATION SETTINGS ---
config.plugins.Css.anim_style = ConfigSelection(default="left_right", choices=[
    ("none", "None (Disabled / Instant)"),
    ("flip", "Flip (3D Card Flip)"),
    ("left_right", "Slide In (Left to Right)"),
    ("right_left", "Slide In (Right to Left)"),
    ("bottom_top", "Slide In (Bottom to Top)"),
    ("top_bottom", "Slide In (Top to Bottom)"),
    ("center_out", "Zoom (Center Pop Out)"),
    ("pulse", "Pulse (Glow Highlight)")
])

config.plugins.Css.anim_speed = ConfigSelection(default="20", choices=[
    ("10", "Very Fast (0.25s)"),
    ("20", "Fast (0.5s)"),
    ("40", "Normal (1.0s)"),
    ("60", "Slow (1.5s)")
])
# ------------------------------
# --- INFOBAR OVERLAYS ---
config.plugins.Css.infobar_poster = ConfigOnOff(default=False)
config.plugins.Css.infobar_poster_size = ConfigSelection(
    default="200,300", choices=[
        ("100,150", "Mini (100x150)"),
        ("150,225", "Small (150x225)"),
        ("200,300", "Normal (200x300)"),
        ("250,375", "Large (250x375)")
    ])
config.plugins.Css.infobar_poster_x = ConfigInteger(
    default=50, limits=(0, 1920))
config.plugins.Css.infobar_poster_y = ConfigInteger(
    default=400, limits=(0, 1080))
config.plugins.Css.infobar_poster_radius = ConfigInteger(
    default=15, limits=(0, 100))  # <-- NEW

config.plugins.Css.infobar_backdrop = ConfigOnOff(default=False)
config.plugins.Css.infobar_backdrop_size = ConfigSelection(
    default="400,225", choices=[
        ("200,112", "Mini (200x112)"),
        ("300,168", "Small (300x168)"),
        ("400,225", "Normal (400x225)"),
        ("500,281", "Large (500x281)")
    ])
config.plugins.Css.infobar_backdrop_x = ConfigInteger(
    default=1450, limits=(0, 1920))
config.plugins.Css.infobar_backdrop_y = ConfigInteger(
    default=400, limits=(0, 1080))
config.plugins.Css.infobar_backdrop_radius = ConfigInteger(
    default=15, limits=(0, 100))  # <-- NEW
# ------------------------
cfg = config.plugins.Css


class ApiKeyManager:
    """Loads API keys from the plugin directory or falls back to defaults."""

    def __init__(self):
        self.tmdb_key_file = "/usr/lib/enigma2/python/Plugins/Extensions/CustomChannelSelection/tmdb_key"
        self.default_key = "3c3efcf47c3577558812bb9d64019d65"
        self.load_all_keys()

    def load_all_keys(self):
        try:
            if os.path.exists(self.tmdb_key_file):
                with open(self.tmdb_key_file, "r") as f:
                    key_value = f.read().strip()
                if key_value:
                    cfg.tmdb_api.value = key_value
                    return
        except Exception as e:
            print(f"[ApiKeyManager] Error reading tmdb_key: {e!s}")

        if not cfg.tmdb_api.value:
            cfg.tmdb_api.value = self.default_key

    def handle_load_key(self, api):
        """Loads the key from /tmp and saves it directly to the dedicated plugin file."""
        tmp_file = f"/tmp/{api}key.txt"
        try:
            if os.path.exists(tmp_file):
                with open(tmp_file, "r") as f:
                    key_value = f.read().strip()
                if key_value:
                    cfg.tmdb_api.value = key_value
                    cfg.tmdb_api.save()
                    with open(self.tmdb_key_file, "w") as out_f:
                        out_f.write(key_value)
                    return True
        except Exception:
            pass
        return False

    def get_active_providers(self):
        return {"tmdb": bool(cfg.tmdb.value) and bool(cfg.tmdb_api.value)}

    def get_api_key(self, provider):
        if provider == "tmdb":
            return cfg.tmdb_api.value
        return None


configfile.load()
