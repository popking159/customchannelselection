import base64
import os
import re

from Components.ActionMap import ActionMap
from Components.config import (
    ConfigNothing,
    ConfigOnOff,
    ConfigSelection,
    ConfigSubsection,
    NoSave,
    config,
    configfile,
    getConfigListEntry,
)
from Components.ConfigList import ConfigListScreen
from Components.Label import Label
from Components.MenuList import MenuList
from Components.Pixmap import Pixmap
from Components.Sources.ServiceEvent import ServiceEvent
from enigma import (  # type: ignore
    RT_HALIGN_LEFT,
    RT_VALIGN_CENTER,
    eEPGCache,
    eListboxPythonMultiContent,
    ePicLoad,
    ePoint,
    eServiceCenter,
    eServiceReference,
    eSize,
    eTimer,
    gFont,
    gRGB,
    iServiceInformation,
)
from Screens.ChoiceBox import ChoiceBox
from Screens.InfoBar import InfoBar
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen
from skin import loadSkin

from Plugins.Plugin import PluginDescriptor

from . import _
from .api_config import ApiKeyManager, cfg
from .channelinfo import CustomChannelInfoScreen
from .Css_Substitute import CssTitleSubstituteScreen
from .CssImageBrowser import CssImageBrowserScreen
from .CssInfoBar import init_infobar_overlay, recreate_overlay
from .CssTVKeyboard import CssTVKeyboard
from .CustomChannelList import CustomChannelList
from .res_utils import get_adapted_skin, is_wqhd, scale_coord
from .skin_data import (
    CSS_SKINS_XML,
    CSSAboutScreen_skin,
    CSSSetup_skin,
    CustomBouquetSelectionScreen_skin,
    CustomZapOverlay_skin,
    css_event_info_1,
    css_event_info_2,
    css_event_info_3,
    css_event_info_4,
)

# --- SubsSupportPro Integration ---
try:
    from Plugins.Extensions.SubsSupportPro.e2_utils import getFps
    from Plugins.Extensions.SubsSupportPro.subtitles import (
        ALL_LANGUAGES_ENCODINGS,
        ENCODINGS,
        PARSERS,
        E2SubsSeeker,
        SubsLoader,
        SubsProSearch,
        SubsScreen,
        initSubsProSettings,
    )
    from Plugins.Extensions.SubsSupportPro.subtitlesdvb import (
        SubsEngineDVB,
        SubsProControllerDVB,
    )
    SubsSupportPro = True
except ImportError:
    SubsSupportPro = False

# 1. Import embedded assets
try:
    from .qrimage import plugin_png_base64, qr1_base64, qr2_base64, qr3_base64
except ImportError:
    qr1_base64 = qr2_base64 = qr3_base64 = plugin_png_base64 = ""


version = "2.3.0"


# =========================================================================
# MONKEY PATCH: Safely upgrade native ServiceEvent to accept fast live events
# =========================================================================
if not hasattr(ServiceEvent, "_original_event_getter"):
    ServiceEvent._original_event_getter = ServiceEvent.event.fget

    def _fast_event_getter(self):
        # If we injected a fast live event, use it instantly!
        if getattr(self, "fast_evt", None) is not None:
            return self.fast_evt
        # Otherwise, fall back to normal Enigma2 behavior
        return self._original_event_getter()

    ServiceEvent.event = property(_fast_event_getter)


plugin_path = "/usr/lib/enigma2/python/Plugins/Extensions/CustomChannelSelection/"

# 2. Recreate plugin.png dynamically from base64
icon_path = os.path.join(plugin_path, "plugin.png")
if not os.path.exists(icon_path) and plugin_png_base64:
    try:
        with open(icon_path, "wb") as f:
            f.write(base64.b64decode(plugin_png_base64))
    except Exception:
        pass

# 3. Load global skin data (colors/fonts) to a temp file for Enigma2
if CSS_SKINS_XML:
    tmp_skin_path = "/tmp/.cssskins_tmp.xml"
    try:
        with open(tmp_skin_path, "w") as f:
            f.write(CSS_SKINS_XML)
        loadSkin(tmp_skin_path)
    except Exception:
        pass

config.plugins.CustomChannelSelection = ConfigSubsection()
config.plugins.CustomChannelSelection.list_style = ConfigSelection(default="simple", choices=[
    ("simple", "Simple List (Default)"),
    ("vertical", "Vertical List (Square Cells)"),
    ("grid", "Full Grid (5x4)"),
    ("horizontal", "Horizontal Carousel")
])
config.plugins.CustomChannelSelection.simple_style = ConfigSelection(default="1", choices=[
    ("1", "Style 1"),
    ("2", "Style 2"),
    ("3", "Style 3"),
    ("4", "Style 4")
])
config.plugins.CustomChannelSelection.vertical_style = ConfigSelection(default="1", choices=[
    ("1", "Style 1"),
    ("2", "Style 2")
])
config.plugins.CustomChannelSelection.epginfo_style = ConfigSelection(default="1", choices=[
    ("1", "Style 1"),
    ("2", "Style 2")
])
config.plugins.CustomChannelSelection.csseventinfo_style = ConfigSelection(default="1", choices=[
    ("1", "Style 1"),
    ("2", "Style 2"),
    ("3", "Style 3"),
    ("4", "Style 4")
])
config.plugins.CustomChannelSelection.exit_on_select = ConfigOnOff(
    default=False)
config.plugins.CustomChannelSelection.keyboard_style = cfg.keyboard_style
exit_on_selected = config.plugins.CustomChannelSelection.exit_on_select.value
api_manager = ApiKeyManager()


def get_css_skin(screen_name):
    try:
        content = CSS_SKINS_XML
        match = re.search(
            r'(<screen name="' + screen_name + r'".*?</screen>)', content, re.DOTALL)
        if match:
            skin_str = match.group(1)

            if not cfg.info_panel.value:
                skin_str = re.sub(
                    r'<!--\s*Right Information Panel\s*-->.*?(?=</screen>)', '', skin_str, flags=re.DOTALL)

            if not cfg.show_company.value:
                skin_str = re.sub(
                    r'<!--\s*Start company logo\s*-->.*?<!--\s*End company logo\s*-->', '', skin_str, flags=re.DOTALL)

            return get_adapted_skin(skin_str)
    except Exception as e:
        print("[CustomChannelSelection] Failed to parse embedded XML:", e)
    fallback = '<screen name="' + screen_name + '" position="0,0" size="1920,1080" flags="wfNoBorder"><widget name="channel_list" position="0,0" size="1920,1080" /></screen>'
    return get_adapted_skin(fallback)


# =========================================================================================
# CSS EVENT INFO SCREEN
# =========================================================================================
class CssEventInfoScreenBase(Screen):
    def __init__(self, session, service):
        Screen.__init__(self, session)
        self.service = service

        self["ServiceEvent"] = ServiceEvent()

        self["key_red"] = Label("Close")
        self["key_green"] = Label("SubsSupportPro Search")

        self["actions"] = ActionMap(["SetupActions", "ColorActions"], {
            "cancel": self.close,
            "red": self.close,
            "green": self.searchSubsPro,
        }, -1)

        self.onLayoutFinish.append(self.on_layout_ready)

    def on_layout_ready(self):
        # 1. Check if the hotkey passed us a fast live event
        fast_evt = getattr(self.session.nav, "fast_hotkey_evt", None)

        if fast_evt:
            # 2. Inject it using our Monkey Patch from earlier!
            self["ServiceEvent"].fast_evt = fast_evt

            # Clean up the memory so it doesn't get stuck for the next channel
            self.session.nav.fast_hotkey_evt = None

        # 3. Call standard newService
        self["ServiceEvent"].newService(self.service)

    def searchSubsPro(self):
        if not SubsSupportPro:
            self.session.open(
                MessageBox, "SubsSupportPro is not installed on this receiver!", MessageBox.TYPE_ERROR)
            return

        info = eServiceCenter.getInstance().info(self.service)
        evt = info.getEvent(self.service) if info else None
        if not evt:
            epgcache = eEPGCache.getInstance()
            evt = epgcache.lookupEventTime(self.service, -1, 0)

        search_title = ""
        tmdb_title = ""

        if evt:
            event_name = evt.getEventName() or ""
            short_desc = evt.getShortDescription() or ""
            ext_desc = evt.getExtendedDescription() or ""

            try:
                from Components.Renderer.Css_lib import (
                    build_search_title,
                    clean_search_title,
                    smart_capitalize_title,
                )
                try:
                    res = build_search_title(event_name, short_desc, ext_desc)
                    search_title = smart_capitalize_title(res)
                except Exception:
                    search_title = smart_capitalize_title(
                        clean_search_title(event_name))
            except ImportError:
                search_title = event_name

            print("[SubsDebug] 1. Resolved local search_title:", search_title)

            # --- FETCH TMDB TITLE FROM CSSINFOEVENTS JSON ---
            if search_title:
                try:
                    import json

                    from Components.Renderer.Css_Utils import get_imovie_folder

                    json_path = os.path.join(
                        get_imovie_folder(), search_title + ".json")
                    print("[SubsDebug] 2. Checking JSON path:", json_path)

                    if os.path.exists(json_path):
                        print("[SubsDebug] 3. JSON file EXISTS. Reading...")
                        with open(json_path, 'r') as f:
                            data = json.load(f)
                            tmdb_title = data.get("original_title") or data.get(
                                "original_name") or data.get("title") or data.get("name") or ""
                        print("[SubsDebug] 4. Extracted tmdb_title:", tmdb_title)
                    else:
                        print("[SubsDebug] 3. JSON file NOT FOUND.")
                except Exception as e:
                    print("[SubsDebug] ERROR reading JSON:", e)
            # ------------------------------------------------

            if search_title or tmdb_title:
                titles_to_search = []
                if tmdb_title:
                    titles_to_search.append(tmdb_title)
                if search_title and search_title not in titles_to_search:
                    titles_to_search.append(search_title)

                print(
                    "[SubsDebug] 5. Final titles sent to SubsSupportPro:", titles_to_search)
                self.close({"action": "search_subs",
                           "titles": titles_to_search})
            else:
                self.session.open(
                    MessageBox, "No Event Title found for this channel.", MessageBox.TYPE_INFO)
        else:
            self.session.open(
                MessageBox, "No EPG data available for this channel.", MessageBox.TYPE_INFO)


# =========================================================================================
# ZAPPING OVERLAY SCREEN
# =========================================================================================
class CustomZapOverlay(Screen):
    skin = get_adapted_skin(CustomZapOverlay_skin)

    def __init__(self, session, initial_number):
        self.skin = get_adapted_skin(CustomZapOverlay_skin)
        Screen.__init__(self, session)
        self.number = str(initial_number)
        self["number"] = Label(self.number)

        self.timer = eTimer()
        try:
            self.timer_conn = self.timer.timeout.connect(self.zap)
        except AttributeError:
            self.timer.callback.append(self.zap)

        self["actions"] = ActionMap(["NumberActions"], {
            "0": self.key0, "1": self.key1, "2": self.key2, "3": self.key3,
            "4": self.key4, "5": self.key5, "6": self.key6, "7": self.key7,
            "8": self.key8, "9": self.key9
        }, -1)

        self.onLayoutFinish.append(self.startTimer)

    def startTimer(self):
        self.timer.start(1500, True)

    def key(self, num):
        if len(self.number) < 4:
            self.number += str(num)
            self["number"].setText(self.number)
            self.timer.start(1500, True)

    def key0(self): self.key(0)
    def key1(self): self.key(1)
    def key2(self): self.key(2)
    def key3(self): self.key(3)
    def key4(self): self.key(4)
    def key5(self): self.key(5)
    def key6(self): self.key(6)
    def key7(self): self.key(7)
    def key8(self): self.key(8)
    def key9(self): self.key(9)

    def zap(self):
        self.close(self.number)


# =========================================================================================
# DEDICATED BOUQUET SELECTION SCREEN
# =========================================================================================
class CustomBouquetSelectionScreen(Screen):
    skin = get_adapted_skin(CustomBouquetSelectionScreen_skin)

    def __init__(self, session, bouquets, current_bouquet=None):
        self.skin = get_adapted_skin(CustomBouquetSelectionScreen_skin)
        Screen.__init__(self, session)
        self.bouquets = bouquets
        self.current_bouquet = current_bouquet

        self.scale = 4.0 / 3.0 if is_wqhd() else 1.0
        self.S = lambda v: int(round(v * self.scale))
        S = self.S

        self["list"] = MenuList([], enableWrapAround=True,
                                content=eListboxPythonMultiContent)
        self["list"].l.setFont(0, gFont("Regular", S(26)))
        self["list"].l.setItemHeight(S(55))

        self.updateList()

        self["actions"] = ActionMap(["SetupActions", "OkCancelActions"], {
            "ok": self.ok,
            "cancel": self.cancel
        }, -1)

        # Add a layout finish trigger to set the initial selection
        self.onLayoutFinish.append(self.setInitialSelection)

    def setInitialSelection(self):
        if self.current_bouquet:
            target_str = self.current_bouquet.toString()
            for i, b in enumerate(self.bouquets):
                if b[1].toString() == target_str:
                    self["list"].moveToIndex(i)
                    break

    def getColors(self):
        try:
            alpha_val = int(cfg.highlight_alpha.value, 16)
            base_color = int(cfg.highlight_color.value, 16)
            bg_normal = 0x1A222C | alpha_val
            bg_selected = base_color | alpha_val
        except Exception:
            bg_normal = 0x1A222C
            bg_selected = 0x43A047
        return bg_normal, bg_selected

    def buildBouquetEntry(self, name, ref):
        res = [(name, ref)]
        bg_normal, bg_selected = self.getColors()
        S = self.S

        res.append((eListboxPythonMultiContent.TYPE_RECT, 0, 0, S(700),
                   S(50), bg_normal, bg_selected, 0, None, None, S(12), S(15)))
        res.append((eListboxPythonMultiContent.TYPE_TEXT, S(20), 0, S(660), S(50), 0, RT_HALIGN_LEFT |
                   RT_VALIGN_CENTER, name, 0xFFFFFF, 0xFFFFFF, bg_normal, bg_selected))
        return res

    def updateList(self):
        list_data = []
        for b in self.bouquets:
            list_data.append(self.buildBouquetEntry(b[0], b[1]))
        self["list"].l.setList(list_data)

    def ok(self):
        current = self["list"].getCurrent()
        if current:
            self.close(current[0])
        else:
            self.close(None)

    def cancel(self):
        self.close(None)


# =========================================================================================
# ABOUT / INFO SCREEN
# =========================================================================================
class CustomChannelSelectionAboutScreen(Screen):
    skin = get_adapted_skin(CSSAboutScreen_skin)

    def __init__(self, session):
        self.skin = get_adapted_skin(CSSAboutScreen_skin)
        Screen.__init__(self, session)
        self["title_label"] = Label(
            f"Custom Channel Selection v{version}")
        self["author_label"] = Label("Developed by: Mohammed Nasr")
        self["desc_label"] = Label(
            "Support the development by scanning one of the contact/donation links below.")

        self["qr1_img"] = Pixmap()
        self["qr1_label"] = Label("InstaPay")

        self["qr2_img"] = Pixmap()
        self["qr2_label"] = Label("Vodafone Cash")

        self["qr3_img"] = Pixmap()
        self["qr3_label"] = Label("PayPal")

        self["key_red"] = Label("Close")

        self["actions"] = ActionMap(["SetupActions", "ColorActions"], {
            "cancel": self.close,
            "red": self.close,
            "ok": self.close,
        }, -1)

        self.onLayoutFinish.append(self.load_qr_codes)

    def load_qr_codes(self):
        self.decode_and_show(qr1_base64, "qr1_img", "/tmp/qr1_tmp.jpg")
        self.decode_and_show(qr2_base64, "qr2_img", "/tmp/qr2_tmp.jpg")
        self.decode_and_show(qr3_base64, "qr3_img", "/tmp/qr3_tmp.jpg")

    def decode_and_show(self, b64_string, widget_name, tmp_path):
        if not b64_string:
            return

        try:
            with open(tmp_path, "wb") as f:
                f.write(base64.b64decode(b64_string))

            picload = ePicLoad()
            picload.setPara((200, 200, 1, 1, False, 1, "#00000000"))
            if picload.startDecode(tmp_path, 0, 0, False) == 0:
                ptr = picload.getData()
                if ptr:
                    self[widget_name].instance.setPixmap(ptr)
                    self[widget_name].show()

            if os.path.exists(tmp_path):
                os.remove(tmp_path)

        except Exception as e:
            print("[AboutScreen] Error loading QR code:", str(e))

# =========================================================================================
# CONFIGURATION SETUP SCREEN
# =========================================================================================


class CustomChannelSelectionSetup(Screen, ConfigListScreen):
    skin = get_adapted_skin(CSSSetup_skin)

    def __init__(self, session, service=None):
        self.skin = get_adapted_skin(CSSSetup_skin)
        Screen.__init__(self, session)
        self.selected_service = service
        self.list = []
        ConfigListScreen.__init__(self, self.list)

        self.createSetup()

        self["title_label"] = Label(f"Custom Channel Selection Setup v{version}")
        self["key_red"] = Label(_("Cancel"))
        self["key_green"] = Label(_("Save"))
        self["key_yellow"] = Label(_("Substitutions"))
        self["key_blue"] = Label(_("Renderers"))
        self["key_epg"] = Label(_("EPG: Sub"))
        self["key_info"] = Label(_("INFO: About"))
        self["key_menu"] = Label(_("MENU: Close"))
        self["version"] = Label(f"v{version}")

        # --- NEW PREVIEW WIDGET ---
        self["preview"] = Pixmap()
        self["preview"].hide()
        # --------------------------

        self["actions"] = ActionMap(["SetupActions", "ColorActions", "EPGSelectActions", "InfobarActions"], {
            "red": self.cancel,
            "green": self.save,
            "yellow": self.openTitleSubstitution,
            "blue": self.openRenderers,
            "save": self.save,
            "cancel": self.cancel,
            "ok": self.keyOK,
            "left": self.keyLeft,
            "right": self.keyRight,
            "epg": self.openTitleSubstitution,
            "info": self.openAbout,
            "menu": self.cancel,
        }, -2)

        # Hook into navigation to update preview
        self.onLayoutFinish.append(self.updatePreview)
        self["config"].onSelectionChanged.append(self.updatePreview)

    # --- NEW PREVIEW METHODS ---
    def updatePreview(self):
        current = self["config"].getCurrent()
        if not current or len(current) < 2:
            self["preview"].hide()
            return

        item = current[1]
        img_name = None

        # --- PREVIEW MAPPING FOR ALL STYLES ---
        if item == config.plugins.CustomChannelSelection.list_style:
            img_name = f"list_{item.value}.png"
        elif item == config.plugins.CustomChannelSelection.simple_style:
            img_name = f"simple_{item.value}.png"
        elif item == config.plugins.CustomChannelSelection.vertical_style:
            img_name = f"vertical_{item.value}.png"
        elif item == config.plugins.CustomChannelSelection.epginfo_style:
            img_name = f"epginfo_{item.value}.png"
        elif item == config.plugins.CustomChannelSelection.csseventinfo_style:
            img_name = f"csseventinfo_{item.value}.png"
        # --------------------------------------

        if img_name:
            img_path = os.path.join(plugin_path, "images", img_name)
            if os.path.exists(img_path):
                self.showPreview(img_path)
            else:
                self["preview"].hide()
        else:
            self["preview"].hide()

    def showPreview(self, path):
        if not self["preview"].instance:
            return
        picload = ePicLoad()
        try:
            sz = self["preview"].instance.size()
            w, h = sz.width(), sz.height()
        except Exception:
            w, h = 380, 214

        picload.setPara((w, h, 1, 1, False, 1, "#00000000"))
        if picload.startDecode(path, 0, 0, False) == 0:
            ptr = picload.getData()
            if ptr:
                self["preview"].instance.setPixmap(ptr)
                self["preview"].show()
    # ---------------------------

    def createSetup(self):
        self.list = []
        self.list.append(("--- UI Layout ---", NoSave(ConfigNothing())))
        self.list.append(getConfigListEntry(
            "Screen Resolution", cfg.resolution_mode))
        self.list.append(getConfigListEntry(
            "Virtual Keyboard Style", cfg.keyboard_style))
        self.list.append(getConfigListEntry(
            "Channel List Style", config.plugins.CustomChannelSelection.list_style))
        current_style = config.plugins.CustomChannelSelection.list_style.value
        if current_style == "simple":
            self.list.append(getConfigListEntry(
                "   - Simple Layout Variant", config.plugins.CustomChannelSelection.simple_style))
        elif current_style == "vertical":
            self.list.append(getConfigListEntry(
                "   - Vertical Layout Variant", config.plugins.CustomChannelSelection.vertical_style))
        self.list.append(getConfigListEntry("EPG Info Style",
                         config.plugins.CustomChannelSelection.epginfo_style))
        self.list.append(getConfigListEntry("CSS Event Info Style",
                         config.plugins.CustomChannelSelection.csseventinfo_style))
        self.list.append(getConfigListEntry(
            "Highlight Cell Color", cfg.highlight_color))
        self.list.append(getConfigListEntry(
            "Highlight Cell Transparency", cfg.highlight_alpha))
        self.list.append(getConfigListEntry(
            "Progress Bar Foreground Color", cfg.progress_fg_color))
        self.list.append(getConfigListEntry(
            "Progress Bar Background Color", cfg.progress_bg_color))
        self.list.append(getConfigListEntry(
            "Show Information Panel (Right Side)", cfg.info_panel))
        self.list.append(getConfigListEntry(
            "List Images (Picon or Backdrop)", cfg.list_image))
        self.list.append(getConfigListEntry("Exit On Selected",
                         config.plugins.CustomChannelSelection.exit_on_select))
        self.list.append(getConfigListEntry("Animation Style", cfg.anim_style))
        self.list.append(getConfigListEntry("Animation Speed", cfg.anim_speed))

        self.list.append(
            ("--- CSS Renderer Toggles ---", NoSave(ConfigNothing())))
        self.list.append(getConfigListEntry(
            _("Media Data Folder (OK to browse, empty = Auto)"), cfg.data_path))
        self.list.append(getConfigListEntry("API KEY SETUP:", cfg.actapi))

        if cfg.actapi.value:
            self.list.append(getConfigListEntry("TMDB:", cfg.tmdb))
            if cfg.tmdb.value:
                self.list.append(getConfigListEntry(
                    "-- Load Key TMDB", cfg.load_tmdb_api))
                self.list.append(getConfigListEntry(
                    "-- Set Key TMDB", cfg.tmdb_api))

            self.list.append(
                ("--- InfoBar Overlays ---", NoSave(ConfigNothing())))

            self.list.append(getConfigListEntry(
                "Show Poster on InfoBar", cfg.infobar_poster))
            if cfg.infobar_poster.value:
                self.list.append(getConfigListEntry(
                    "   - Poster Size", cfg.infobar_poster_size))
                self.list.append(getConfigListEntry(
                    "   - Poster Position X", cfg.infobar_poster_x))
                self.list.append(getConfigListEntry(
                    "   - Poster Position Y", cfg.infobar_poster_y))
                self.list.append(getConfigListEntry(
                    "   - Poster Corner Radius", cfg.infobar_poster_radius))  # <-- NEW

            self.list.append(getConfigListEntry(
                "Show Backdrop on InfoBar", cfg.infobar_backdrop))
            if cfg.infobar_backdrop.value:
                self.list.append(getConfigListEntry(
                    "   - Backdrop Size", cfg.infobar_backdrop_size))
                self.list.append(getConfigListEntry(
                    "   - Backdrop Position X", cfg.infobar_backdrop_x))
                self.list.append(getConfigListEntry(
                    "   - Backdrop Position Y", cfg.infobar_backdrop_y))
                self.list.append(getConfigListEntry(
                    "   - Backdrop Corner Radius", cfg.infobar_backdrop_radius))  # <-- NEW

            self.list.append(
                ("------------------------------------------------------------------------", NoSave(ConfigNothing())))
            self.list.append(
                ("--- Download Settings ---", NoSave(ConfigNothing())))
            self.list.append(getConfigListEntry(
                "Download Poster Size", cfg.download_poster_size))
            self.list.append(getConfigListEntry(
                "Download Backdrop Size", cfg.download_backdrop_size))
            self.list.append(
                ("------------------------------------------------------------------------", NoSave(ConfigNothing())))
        if cfg.actapi.value:
            self.list.append(getConfigListEntry(
                "Show Backdrop", cfg.show_backdrop))
            self.list.append(getConfigListEntry(
                "Show Poster", cfg.show_poster))
            self.list.append(getConfigListEntry("Show Logo", cfg.show_logo))
            self.list.append(getConfigListEntry(
                "Show Company", cfg.show_company))
            self.list.append(getConfigListEntry("Show Genre", cfg.show_genre))
            self.list.append(getConfigListEntry("Show Stars", cfg.show_stars))
            self.list.append(getConfigListEntry("Show Cast", cfg.show_cast))
            self.list.append(getConfigListEntry(
                "Show Cast Info", cfg.show_cast_info))
            self.list.append(getConfigListEntry(
                "Detailed Info Mode", cfg.info_display_mode))
            self.list.append(getConfigListEntry(
                "Use Cache on download", cfg.cache))
            self.list.append(getConfigListEntry(
                "Automatic download of poster", cfg.pstdown))
            if cfg.pstdown.value:
                self.list.append(getConfigListEntry(
                    "Set Time (Poster Scan)", cfg.pscan_time))
            self.list.append(getConfigListEntry(
                "Automatic download of backdrop", cfg.bkddown))
            if cfg.bkddown.value:
                self.list.append(getConfigListEntry(
                    "Set Time (Backdrop Scan)", cfg.bscan_time))

        self["config"].list = self.list
        self["config"].l.setList(self.list)

    def checkLoadKey(self):
        current = self["config"].getCurrent()
        if current and len(current) > 1 and current[1] == cfg.load_tmdb_api:
            if cfg.load_tmdb_api.value:  # It was switched to ON
                loaded_key = None
                key_paths = [
                    "/tmp/tmdb_key",
                    "/usr/lib/enigma2/python/Plugins/Extensions/CustomChannelSelection/tmdb_key"
                ]

                for path in key_paths:
                    if os.path.exists(path):
                        try:
                            with open(path, "r") as f:
                                key_content = f.read().strip()
                                if key_content:
                                    loaded_key = key_content
                                    break
                        except Exception as e:
                            print(
                                f"[CustomChannelSelection] Error reading key from {path}: {e}")

                if loaded_key:
                    cfg.tmdb_api.value = loaded_key
                    self.session.open(
                        MessageBox, "TMDB API Key loaded successfully from file!", MessageBox.TYPE_INFO, timeout=3)
                else:
                    self.session.open(
                        MessageBox, "Failed to load key.\nPlease ensure 'tmdb_key' file exists in /tmp/ or the plugin folder.", MessageBox.TYPE_ERROR, timeout=5)

                # Instantly flip the toggle back to OFF so it functions as a trigger button
                cfg.load_tmdb_api.value = False

    def keyLeft(self):
        ConfigListScreen.keyLeft(self)
        self.checkLoadKey()
        self.createSetup()

    def keyRight(self):
        ConfigListScreen.keyRight(self)
        self.checkLoadKey()
        self.createSetup()

    def keyOK(self):
        current = self["config"].getCurrent()
        if current and len(current) > 1 and current[1] == cfg.data_path:
            self.handle_data_path()
            return
        self.save()

    def handle_data_path(self):
        from Screens.LocationBox import LocationBox

        cur = (getattr(cfg.data_path, "value", "") or "").strip()
        if cur and os.path.exists(cur):
            curr_dir = cur if cur.endswith("/") else cur + "/"
        elif os.path.exists("/media/hdd"):
            curr_dir = "/media/hdd/"
        elif os.path.exists("/media"):
            curr_dir = "/media/"
        else:
            curr_dir = "/"
        self.session.openWithCallback(
            self._on_data_path_selected,
            LocationBox,
            windowTitle=_("Select Media Data Folder"),
            text=_("Select folder for Poster, Backdrop, Logo & Info"),
            currDir=curr_dir,
        )

    def _on_data_path_selected(self, path):
        if path is not None:
            try:
                from Components.Renderer.Css_Utils import normalize_data_path
                norm = normalize_data_path(path)
            except Exception:
                norm = str(path).strip().rstrip("/")
            cfg.data_path.value = norm
            cfg.data_path.save()
            _refresh_storage_paths()
            self["config"].invalidateCurrent()

    def save(self):
        try:
            from Components.Renderer.Css_Utils import normalize_data_path
            cfg.data_path.value = normalize_data_path(cfg.data_path.value)
        except Exception:
            cfg.data_path.value = str(cfg.data_path.value or "").strip().rstrip("/")

        for x in self["config"].list:
            if len(x) > 1 and x[1] is not None:
                x[1].save()

        # Save to the actual api_manager storage file as backup
        if cfg.tmdb_api.value:
            try:
                with open(api_manager.tmdb_key_file, "w") as f:
                    f.write(cfg.tmdb_api.value)
            except Exception:
                pass

        config.plugins.CustomChannelSelection.save()
        try:
            config.plugins.Css.save()
        except Exception:
            pass
        _refresh_storage_paths()
        self.close(True)

    def openTitleSubstitution(self):
        self.session.open(CssTitleSubstituteScreen)

    def openRenderers(self):
        self.session.openWithCallback(self.rendererSelected, ChoiceBox, title="Select Renderer to Download", list=[
            ("Poster", "Poster"),
            ("Backdrop", "Backdrop"),
            ("Logo", "Logo")
        ])

    def rendererSelected(self, result):
        if result:
            self.session.open(CssImageBrowserScreen,
                              self.selected_service, result[1])

    def openAbout(self):
        self.session.open(CustomChannelSelectionAboutScreen)

    def cancel(self):
        for x in self["config"].list:
            if len(x) > 1 and x[1] is not None:
                x[1].cancel()
        self.close(False)


class CustomChannelSelectionScreen(Screen):
    def __init__(self, session):
        style = config.plugins.CustomChannelSelection.list_style.value

        if style == "grid":
            target_screen = "CustomChannelSelection_Grid"
        elif style == "horizontal":
            target_screen = "CustomChannelSelection_Horizontal"
        elif style == "vertical":
            sub_style = config.plugins.CustomChannelSelection.vertical_style.value
            target_screen = f"CustomChannelSelection_Vertical_{sub_style}"
        else:
            sub_style = config.plugins.CustomChannelSelection.simple_style.value
            target_screen = f"CustomChannelSelection_Simple_{sub_style}"

        self.skin = get_css_skin(target_screen)

        if cfg.info_panel.value:
            self["right_panel"] = Label()

        self["ServiceEvent"] = ServiceEvent()
        self["channel_list"] = CustomChannelList()
        self["scrollbar_track"] = Label()
        self["scrollbar_thumb"] = Label()
        self["key_red"] = Label(_("Search"))
        self["key_green"] = Label(_("EPG"))
        self["key_yellow"] = Label(_("Channel Info"))
        self["key_blue"] = Label(_("Bouquets"))
        self["key_menu"] = Label(_("MENU: Setup"))
        self["key_info"] = Label(_("INFO: About"))
        self["version_label"] = Label(f"v{version}")
        self.current_bouquet = None
        self.search_filter = ""
        self.all_bouquet_channels = []

        # Ultra-fast 50ms debounce timer to prevent CssCast from flooding the main thread
        self.pending_service = None
        self.selection_timer = eTimer()
        try:
            self.selection_timer_conn = self.selection_timer.timeout.connect(
                self.updateServiceEvent)
        except AttributeError:
            self.selection_timer.callback.append(self.updateServiceEvent)

        Screen.__init__(self, session)

        self["colorActions"] = ActionMap(["ColorActions"], {
            "red": self.openChannelSearch,
            "green": self.openEpgInfo,
            "yellow": self.openChannelInfo,
            "blue": self.openBouquetList,
        }, -2)

        self["actions"] = ActionMap([
            "CssActions", "SetupActions", "DirectionActions",
            "EPGSelectActions", "InfobarChannelSelection", "ChannelSelectBaseActions", "NumberActions",
            "InfobarAudioSelectionActions"
        ], {
            "ok": self.playService,
            "cancel": self.exitScreen,
            "up": self.moveUp,
            "down": self.moveDown,
            "left": self.moveLeft,
            "right": self.moveRight,
            "menu": self.openSetup,
            "epg": self.openEpgInfo,
            "red": self.openChannelSearch,
            "green": self.openEpgInfo,
            "info": self.openAbout,
            "yellow": self.openChannelInfo,
            "blue": self.openBouquetList,
            "showFav": self.openBouquetList,
            "showFavourites": self.openBouquetList,
            "nextBouq": self.nextBouquet,
            "prevBouq": self.prevBouquet,
            "nextBouquet": self.nextBouquet,
            "prevBouquet": self.prevBouquet,
            "audioSelection": self.openAudioSelection,
            "cssEventInfo": self.openCssEventInfo,
            "key0": self.keyNumber0, "key1": self.keyNumber1, "key2": self.keyNumber2,
            "key3": self.keyNumber3, "key4": self.keyNumber4, "key5": self.keyNumber5,
            "key6": self.keyNumber6, "key7": self.keyNumber7, "key8": self.keyNumber8, "key9": self.keyNumber9
        }, -1)

        self.onLayoutFinish.append(self.applyStyleAndLoadChannels)

    def updateServiceEvent(self):
        if self.pending_service:
            # 1. Ask our fast list for the exact live event
            evt = self["channel_list"].getEventForService(self.pending_service)

            # 2. Inject it into our monkey-patched variable!
            self["ServiceEvent"].fast_evt = evt

            # 3. Call standard newService. This satisfies CssBackdrop's strict rules,
            # provides the channel reference for Picons, and safely updates the UI!
            self["ServiceEvent"].newService(self.pending_service)

    def openCssEventInfo(self):
        clist = self["channel_list"]
        selected_service = None
        style = config.plugins.CustomChannelSelection.list_style.value

        idx = clist.instance.getCurrentIndex()
        if style == "grid":
            if 0 <= idx < len(clist.list):
                chunk = clist.list[idx][1]
                if clist.current_col < len(chunk):
                    selected_service = chunk[clist.current_col][0]
        elif style == "horizontal":
            if 0 <= idx < len(clist.flat_list):
                selected_service = clist.flat_list[idx][0]
        else:
            if 0 <= idx < len(clist.list):
                selected_service = clist.list[idx][0]

        if selected_service:
            # 1. Check which CSS Event Info style the user selected in Setup
            try:
                info_style = config.plugins.CustomChannelSelection.csseventinfo_style.value
            except Exception:
                info_style = "1"

            # 2. Map the selection to the correct class
            if info_style == "2":
                TargetScreen = CssEventInfoScreen_2
            elif info_style == "3":
                TargetScreen = CssEventInfoScreen_3
            elif info_style == "4":
                TargetScreen = CssEventInfoScreen_4
            else:
                TargetScreen = CssEventInfoScreen_1

            # 3. Open the target screen with the existing callback
            self.session.openWithCallback(
                self.onCssEventInfoClosed, TargetScreen, selected_service)

    def onCssEventInfoClosed(self, result=None):
        if isinstance(result, dict) and result.get("action") == "search_subs":
            self.close(result)

    def openAudioSelection(self):
        from .audioselection import CustomAudioSelectionScreen
        self.session.openWithCallback(
            self.onAudioSelectionClosed, CustomAudioSelectionScreen)

    def onAudioSelectionClosed(self, result=None):
        if isinstance(result, dict) and result.get("action") == "play_audio":
            self.exitScreen()

    def keyNumberGlobal(self, number):
        self.session.openWithCallback(
            self.executeZap, CustomZapOverlay, number)

    def keyNumber0(self): self.keyNumberGlobal(0)
    def keyNumber1(self): self.keyNumberGlobal(1)
    def keyNumber2(self): self.keyNumberGlobal(2)
    def keyNumber3(self): self.keyNumberGlobal(3)
    def keyNumber4(self): self.keyNumberGlobal(4)
    def keyNumber5(self): self.keyNumberGlobal(5)
    def keyNumber6(self): self.keyNumberGlobal(6)
    def keyNumber7(self): self.keyNumberGlobal(7)
    def keyNumber8(self): self.keyNumberGlobal(8)
    def keyNumber9(self): self.keyNumberGlobal(9)

    def executeZap(self, number_str):
        if number_str:
            try:
                target_num = int(number_str)
                flat = self["channel_list"].flat_list
                target_idx = -1
                for i, item in enumerate(flat):
                    if len(item) > 2 and item[2] == target_num:
                        target_idx = i
                        break
                if target_idx == -1:
                    idx = target_num - 1
                    if 0 <= idx < len(flat):
                        target_idx = idx

                if 0 <= target_idx < len(flat):
                    if config.plugins.CustomChannelSelection.list_style.value == "grid":
                        self["channel_list"].instance.moveSelectionTo(
                            target_idx // 5)
                        self["channel_list"].current_col = target_idx % 5
                    else:
                        self["channel_list"].instance.moveSelectionTo(
                            target_idx)

                    self.onSelectionChanged()
                    self.playService()
            except Exception:
                pass

    def getBouquets(self):
        serviceHandler = eServiceCenter.getInstance()
        bouquet_root = eServiceReference(
            '1:7:1:0:0:0:0:0:0:0:(type == 1) || (type == 17) || (type == 195) || (type == 25) FROM BOUQUET "bouquets.tv" ORDER BY bouquet')
        bouquets = serviceHandler.list(bouquet_root)
        bouquet_list = []
        if bouquets:
            while True:
                s = bouquets.getNext()
                if not s.valid():
                    break
                if (s.flags & eServiceReference.isDirectory):
                    info = serviceHandler.info(s)
                    if info:
                        bouquet_list.append((info.getName(s), s))
        return bouquet_list

    def openBouquetList(self):
        bouquets = self.getBouquets()
        if bouquets:
            # Pass self.current_bouquet to the selection screen
            self.session.openWithCallback(
                self.onBouquetSelected, CustomBouquetSelectionScreen, bouquets, self.current_bouquet)

    def onBouquetSelected(self, result):
        if result:
            self.current_bouquet = result[1]
            self.loadCurrentBouquetChannels()

    def nextBouquet(self):
        self.changeBouquet(1)

    def prevBouquet(self):
        self.changeBouquet(-1)

    def changeBouquet(self, direction):
        bouquets = self.getBouquets()
        if not bouquets:
            return

        current_idx = 0
        if self.current_bouquet:
            for i, b in enumerate(bouquets):
                if b[1].toString() == self.current_bouquet.toString():
                    current_idx = i
                    break

        new_idx = (current_idx + direction) % len(bouquets)
        self.current_bouquet = bouquets[new_idx][1]
        self.loadCurrentBouquetChannels()

    def applyStyleAndLoadChannels(self):
        self["channel_list"].setStyle(
            config.plugins.CustomChannelSelection.list_style.value)

        try:
            self["channel_list"].instance.selectionChanged.get().append(
                self.onSelectionChanged)
        except Exception:
            pass

        self.loadCurrentBouquetChannels()

    def openChannelSearch(self):
        self.session.openWithCallback(
            self.onSearchClosed, CssTVKeyboard, title=_("Search Channel"), text=self.search_filter or "")

    def onSearchClosed(self, result):
        if result is not None:
            self.search_filter = result.strip()
            self.applyFilterAndSetChannels()

    def applyFilterAndSetChannels(self):
        if self.search_filter:
            filter_text = self.search_filter.lower()
            channels = [
                ch for ch in self.all_bouquet_channels
                if filter_text in (ch[1] or "").lower()
            ]
        else:
            channels = list(self.all_bouquet_channels)

        self["channel_list"].setList(channels)

        if self["channel_list"].flat_list:
            if config.plugins.CustomChannelSelection.list_style.value == "grid":
                self["channel_list"].instance.moveSelectionTo(0)
                self["channel_list"].current_col = 0
            else:
                self["channel_list"].instance.moveSelectionTo(0)

        self.onSelectionChanged()
        self.update_scrollbar()

    def update_scrollbar(self):
        thumb = self.get("scrollbar_thumb")
        track = self.get("scrollbar_track")
        if not thumb or not thumb.instance:
            return

        clist = self["channel_list"]
        if not clist or not clist.instance:
            return

        style = config.plugins.CustomChannelSelection.list_style.value
        try:
            from .api_config import cfg
            theme_hex = int(cfg.highlight_color.value, 16)
        except Exception:
            theme_hex = 0x43A047

        if style == "grid":
            total = len(clist.list)
            visible = 4
            idx = clist.instance.getCurrentIndex()
            track_x, track_y, track_w, track_h = 1885, 25, 6, 980
            is_horizontal = False
        elif style == "horizontal":
            total = len(clist.flat_list)
            visible = 7
            idx = clist.instance.getCurrentIndex()
            track_x, track_y, track_w, track_h = 30, 1050, 1860, 6
            is_horizontal = True
        elif style == "vertical":
            total = len(clist.list)
            visible = 6
            idx = clist.instance.getCurrentIndex()
            track_x, track_y, track_w, track_h = 224, 15, 6, 950
            is_horizontal = False
        else:  # simple
            total = len(clist.list)
            visible = 10
            idx = clist.instance.getCurrentIndex()
            track_x, track_y, track_w, track_h = 614, 17, 6, 950
            is_horizontal = False

        if track and track.instance:
            try:
                t_pos = track.instance.position()
                t_sz = track.instance.size()
                track_x, track_y = t_pos.x(), t_pos.y()
                track_w, track_h = t_sz.width(), t_sz.height()
            except Exception:
                track_x = scale_coord(track_x)
                track_y = scale_coord(track_y)
                track_w = scale_coord(track_w)
                track_h = scale_coord(track_h)
        else:
            track_x = scale_coord(track_x)
            track_y = scale_coord(track_y)
            track_w = scale_coord(track_w)
            track_h = scale_coord(track_h)

        min_thumb = scale_coord(40)

        if total <= visible or total == 0:
            thumb.hide()
            if track and track.instance:
                track.hide()
            return

        if track and track.instance:
            track.show()

        if is_horizontal:
            thumb_width = max(min_thumb, int(track_w * (float(visible) / float(total))))
            scroll_range = track_w - thumb_width
            percent = float(idx) / float(max(1, total - 1))
            percent = min(1.0, max(0.0, percent))
            thumb_x = track_x + int(percent * scroll_range)
            thumb.instance.move(ePoint(thumb_x, track_y))
            thumb.instance.resize(eSize(thumb_width, track_h))
        else:
            thumb_height = max(min_thumb, int(track_h * (float(visible) / float(total))))
            scroll_range = track_h - thumb_height
            percent = float(idx) / float(max(1, total - 1))
            percent = min(1.0, max(0.0, percent))
            thumb_y = track_y + int(percent * scroll_range)
            thumb.instance.move(ePoint(track_x, thumb_y))
            thumb.instance.resize(eSize(track_w, thumb_height))

        try:
            thumb.instance.setBackgroundColor(gRGB(theme_hex))
        except Exception:
            pass
        thumb.show()

    def loadCurrentBouquetChannels(self):
        serviceHandler = eServiceCenter.getInstance()
        current_service = self.session.nav.getCurrentlyPlayingServiceReference()

        if getattr(self, 'current_bouquet', None) is None:
            if InfoBar.instance and InfoBar.instance.servicelist:
                self.current_bouquet = InfoBar.instance.servicelist.getRoot()
            if not self.current_bouquet:
                self.current_bouquet = eServiceReference(
                    '1:7:1:0:0:0:0:0:0:0:(type == 1) || (type == 17) || (type == 195) || (type == 25) ORDER BY name')

        channels = []
        bouquet_list = serviceHandler.list(self.current_bouquet)
        if bouquet_list:
            ch_idx = 1
            while True:
                s = bouquet_list.getNext()
                if not s.valid():
                    break
                if (s.flags & eServiceReference.isMarker) == 0:
                    info = serviceHandler.info(s)
                    ch_name = info.getName(s) if info else "Unknown"
                    num = 0
                    try:
                        num = s.getChannelNum()
                    except Exception:
                        pass
                    if not num:
                        num = ch_idx
                    crypted = False
                    if info:
                        try:
                            if hasattr(info, "isCrypted"):
                                try:
                                    if info.isCrypted():
                                        crypted = True
                                except TypeError:
                                    if info.isCrypted(s):
                                        crypted = True
                            if not crypted and hasattr(info, "getInfo"):
                                try:
                                    if info.getInfo(s, iServiceInformation.sIsCrypted) == 1:
                                        crypted = True
                                except TypeError:
                                    if info.getInfo(iServiceInformation.sIsCrypted) == 1:
                                        crypted = True
                            if not crypted and hasattr(info, "getInfoObject") and hasattr(iServiceInformation, "sCAIDs"):
                                try:
                                    caids = info.getInfoObject(s, iServiceInformation.sCAIDs)
                                    if caids:
                                        crypted = True
                                except Exception:
                                    pass
                        except Exception:
                            pass
                    self["channel_list"].crypted_cache[s.toString()] = crypted
                    channels.append((s, ch_name, num, crypted))
                    ch_idx += 1

        self.all_bouquet_channels = channels

        # Apply search filter if active
        if self.search_filter:
            filter_text = self.search_filter.lower()
            channels = [
                ch for ch in self.all_bouquet_channels
                if filter_text in (ch[1] or "").lower()
            ]

        self["channel_list"].setList(channels)

        if self["channel_list"].flat_list:
            idx = 0
            if current_service:
                current_ref_str = current_service.toString()
                for i, item in enumerate(self["channel_list"].flat_list):
                    s = item[0]
                    if s.toString() == current_ref_str:
                        idx = i
                        break

            if config.plugins.CustomChannelSelection.list_style.value == "grid":
                self["channel_list"].instance.moveSelectionTo(idx // 5)
                self["channel_list"].current_col = idx % 5
            else:
                self["channel_list"].instance.moveSelectionTo(idx)

            self.onSelectionChanged()
            self.selection_timer.start(200, True)

        self.update_scrollbar()

    def onSelectionChanged(self):
        clist = self["channel_list"]
        if not clist.instance:
            return
        selected_service = None
        style = config.plugins.CustomChannelSelection.list_style.value

        if style == "grid":
            row_idx = clist.instance.getCurrentIndex()
            if 0 <= row_idx < len(clist.list):
                chunk = clist.list[row_idx][1]
                if clist.current_col < len(chunk):
                    selected_service = chunk[clist.current_col][0]
        elif style == "horizontal":
            idx = clist.instance.getCurrentIndex()
            if 0 <= idx < len(clist.flat_list):
                selected_service = clist.flat_list[idx][0]
        else:
            idx = clist.instance.getCurrentIndex()
            if 0 <= idx < len(clist.list):
                selected_service = clist.list[idx][0]

        if selected_service:
            self.pending_service = selected_service
            # 100ms delay: Instant for single clicks, but groups rapid scrolling!
            self.selection_timer.start(100, True)

        try:
            clist.startAnimation(clist.instance.getCurrentIndex())
        except Exception:
            pass

        self.update_scrollbar()

    def exitScreen(self):
        if self.search_filter:
            self.search_filter = ""
            self.applyFilterAndSetChannels()
            return
        self.close(False)

    def moveLeft(self):
        clist = self["channel_list"]
        style = config.plugins.CustomChannelSelection.list_style.value
        if style == "horizontal":
            clist.instance.moveSelection(clist.instance.moveUp)
        elif style == "grid":
            if clist.current_col > 0:
                clist.current_col -= 1
                clist.mlist.invalidateEntry(clist.instance.getCurrentIndex())
            else:
                prev_idx = clist.instance.getCurrentIndex()
                clist.instance.moveSelection(clist.instance.moveUp)
                chunk = clist.list[clist.instance.getCurrentIndex()][1]
                clist.current_col = len(chunk) - 1
                clist.mlist.invalidateEntry(prev_idx)
                clist.mlist.invalidateEntry(clist.instance.getCurrentIndex())
            self.onSelectionChanged()
        else:
            clist.instance.moveSelection(clist.instance.pageUp)

    def moveRight(self):
        clist = self["channel_list"]
        style = config.plugins.CustomChannelSelection.list_style.value
        if style == "horizontal":
            clist.instance.moveSelection(clist.instance.moveDown)
        elif style == "grid":
            chunk = clist.list[clist.instance.getCurrentIndex()][1]
            if clist.current_col < len(chunk) - 1:
                clist.current_col += 1
                clist.mlist.invalidateEntry(clist.instance.getCurrentIndex())
            else:
                prev_idx = clist.instance.getCurrentIndex()
                clist.instance.moveSelection(clist.instance.moveDown)
                clist.current_col = 0
                clist.mlist.invalidateEntry(prev_idx)
                clist.mlist.invalidateEntry(clist.instance.getCurrentIndex())
            self.onSelectionChanged()
        else:
            clist.instance.moveSelection(clist.instance.pageDown)

    def moveUp(self):
        clist = self["channel_list"]
        style = config.plugins.CustomChannelSelection.list_style.value
        if style == "horizontal":
            clist.instance.moveSelection(clist.instance.pageUp)
            return

        prev_idx = clist.instance.getCurrentIndex()
        clist.instance.moveSelection(clist.instance.moveUp)
        if style == "grid":
            chunk = clist.list[clist.instance.getCurrentIndex()][1]
            if clist.current_col >= len(chunk):
                clist.current_col = len(chunk) - 1
            clist.mlist.invalidateEntry(prev_idx)
            clist.mlist.invalidateEntry(clist.instance.getCurrentIndex())
            self.onSelectionChanged()

    def moveDown(self):
        clist = self["channel_list"]
        style = config.plugins.CustomChannelSelection.list_style.value
        if style == "horizontal":
            clist.instance.moveSelection(clist.instance.pageDown)
            return

        prev_idx = clist.instance.getCurrentIndex()
        clist.instance.moveSelection(clist.instance.moveDown)
        if style == "grid":
            chunk = clist.list[clist.instance.getCurrentIndex()][1]
            if clist.current_col >= len(chunk):
                clist.current_col = len(chunk) - 1
            clist.mlist.invalidateEntry(prev_idx)
            clist.mlist.invalidateEntry(clist.instance.getCurrentIndex())
            self.onSelectionChanged()

    def playService(self):
        clist = self["channel_list"]
        selected_service = None
        style = config.plugins.CustomChannelSelection.list_style.value

        if style == "grid":
            row_idx = clist.instance.getCurrentIndex()
            if 0 <= row_idx < len(clist.list):
                chunk = clist.list[row_idx][1]
                if clist.current_col < len(chunk):
                    selected_service = chunk[clist.current_col][0]
        elif style == "horizontal":
            idx = clist.instance.getCurrentIndex()
            if 0 <= idx < len(clist.flat_list):
                selected_service = clist.flat_list[idx][0]
        else:
            idx = clist.instance.getCurrentIndex()
            if 0 <= idx < len(clist.list):
                selected_service = clist.list[idx][0]

        if selected_service:
            try:
                from .audioselection import ext_audio_player
                ext_audio_player.stop(self.session)
            except Exception:
                pass

            self.session.nav.playService(selected_service)
            if InfoBar.instance and InfoBar.instance.servicelist:
                InfoBar.instance.servicelist.setCurrentSelection(
                    selected_service)

            try:
                config.tv.lastservice.value = selected_service.toString()
                config.tv.lastservice.save()
                if self.current_bouquet:
                    config.tv.lastroot.value = self.current_bouquet.toString()
                    config.tv.lastroot.save()
                configfile.save()
            except Exception:
                pass

            if config.plugins.CustomChannelSelection.exit_on_select.value:
                self.exitScreen()

    def openChannelInfo(self):
        clist = self["channel_list"]
        selected_service = None
        style = config.plugins.CustomChannelSelection.list_style.value

        idx = clist.instance.getCurrentIndex()
        item = None
        if style == "grid":
            if 0 <= idx < len(clist.list):
                chunk = clist.list[idx][1]
                if clist.current_col < len(chunk):
                    item = chunk[clist.current_col]
                    selected_service = item[0]
            flat_idx = (idx * 5) + clist.current_col
        elif style == "horizontal":
            if 0 <= idx < len(clist.flat_list):
                item = clist.flat_list[idx]
                selected_service = item[0]
            flat_idx = idx
        else:
            if 0 <= idx < len(clist.list):
                item = clist.list[idx]
                selected_service = item[0]
            flat_idx = idx

        if selected_service:
            bq_name = "Unknown Bouquet"
            serviceHandler = eServiceCenter.getInstance()
            if self.current_bouquet:
                info = serviceHandler.info(self.current_bouquet)
                if info:
                    bq_name = info.getName(self.current_bouquet)

            ch_num = item[2] if (item and len(item) > 2) else (flat_idx + 1)
            self.session.open(CustomChannelInfoScreen,
                              selected_service, ch_num, bq_name)

    def openSetup(self):
        clist = self["channel_list"]
        selected_service = None
        style = config.plugins.CustomChannelSelection.list_style.value

        idx = clist.instance.getCurrentIndex()
        if style == "grid":
            if 0 <= idx < len(clist.list):
                chunk = clist.list[idx][1]
                if clist.current_col < len(chunk):
                    selected_service = chunk[clist.current_col][0]
        elif style == "horizontal":
            if 0 <= idx < len(clist.flat_list):
                selected_service = clist.flat_list[idx][0]
        else:
            if 0 <= idx < len(clist.list):
                selected_service = clist.list[idx][0]

        self.session.openWithCallback(
            self.setupClosed, CustomChannelSelectionSetup, selected_service)

    def openAbout(self):
        self.session.open(CustomChannelSelectionAboutScreen)

    def openEpgInfo(self):
        import Plugins.Extensions.CustomChannelSelection.EPGInfo as EPGInfoModules

        # Dynamically fetch the selected style class (e.g., EPGInfoScreen_1, EPGInfoScreen_2)
        style_num = config.plugins.CustomChannelSelection.epginfo_style.value
        ScreenClass = getattr(
            EPGInfoModules, f"EPGInfoScreen_{style_num}", EPGInfoModules.EPGInfoScreen_1)

        clist = self["channel_list"]
        selected_service = None
        style = config.plugins.CustomChannelSelection.list_style.value

        idx = clist.instance.getCurrentIndex()
        if style == "grid":
            if 0 <= idx < len(clist.list):
                chunk = clist.list[idx][1]
                if clist.current_col < len(chunk):
                    selected_service = chunk[clist.current_col][0]
        elif style == "horizontal":
            if 0 <= idx < len(clist.flat_list):
                selected_service = clist.flat_list[idx][0]
        else:
            if 0 <= idx < len(clist.list):
                selected_service = clist.list[idx][0]

        if selected_service:
            self.hide()
            self.session.openWithCallback(
                self.onEpgInfoClosed, ScreenClass, selected_service)

    def onEpgInfoClosed(self, result=None):
        if result is True:
            # --- NEW: User changed settings in EPGInfo, instantly re-open it! ---
            self.openEpgInfo()
        else:
            self.show()
            # --- FORCE REFRESH ---
            if getattr(self, "pending_service", None):
                self["ServiceEvent"].newService(self.pending_service)

    def setupClosed(self, changed=False):
        if changed:
            recreate_overlay()
            self.close(True)
        else:
            # --- FORCE REFRESH ---
            if getattr(self, "pending_service", None):
                self["ServiceEvent"].newService(self.pending_service)


class CssEventInfoScreen_1(CssEventInfoScreenBase):
    skin = get_adapted_skin(css_event_info_1)

    def __init__(self, session, service):
        self.skin = get_adapted_skin(css_event_info_1)
        CssEventInfoScreenBase.__init__(self, session, service)


class CssEventInfoScreen_2(CssEventInfoScreenBase):
    skin = get_adapted_skin(css_event_info_2)

    def __init__(self, session, service):
        self.skin = get_adapted_skin(css_event_info_2)
        CssEventInfoScreenBase.__init__(self, session, service)


class CssEventInfoScreen_3(CssEventInfoScreenBase):
    skin = get_adapted_skin(css_event_info_3)

    def __init__(self, session, service):
        self.skin = get_adapted_skin(css_event_info_3)
        CssEventInfoScreenBase.__init__(self, session, service)


class CssEventInfoScreen_4(CssEventInfoScreenBase):
    skin = get_adapted_skin(css_event_info_4)

    def __init__(self, session, service):
        self.skin = get_adapted_skin(css_event_info_4)
        CssEventInfoScreenBase.__init__(self, session, service)


# ------------------------------------------------
# STANDALONE LAUNCHER FOR CSS EVENT INFO (HOTKEYS)
# ------------------------------------------------


def open_css_event_info(session, **kwargs):
    # The callback that catches the action when CssEventInfoScreen closes
    def hotkey_callback(result=None):
        if isinstance(result, dict) and result.get("action") == "search_subs":
            titles = result.get("titles", [])
            if not titles and result.get("title"):
                titles = [result.get("title")]
            if SubsSupportPro:
                def on_subs_downloaded(subtitle=None):
                    if subtitle:
                        print(
                            "[CustomChannelSelection] Subtitle downloaded via Hotkey:", subtitle)
                        try:
                            settings = initSubsProSettings()
                            subsLoader = SubsLoader(
                                PARSERS, ALL_LANGUAGES_ENCODINGS + ENCODINGS[settings.encodingsGroup.getValue()])
                            subsList, subsEnc = subsLoader.load(
                                subtitle, fps=getFps(session))

                            if subsList:
                                subsScreen = session.instantiateDialog(
                                    SubsScreen, settings.external)
                                subsEngine = SubsEngineDVB(
                                    session, settings.engine, subsScreen)
                                subsEngine.setSubsList(subsList)

                                session.openWithCallback(
                                    lambda *args: session.deleteDialog(
                                        subsScreen),
                                    SubsProControllerDVB,
                                    subsEngine,
                                    config.plugins.subsSupportPro.dvb.autoSync.value,
                                    False,
                                    None,
                                    settings.external
                                )
                        except Exception as e:
                            print(
                                "[CustomChannelSelection] Failed to load Subtitle from Hotkey:", e)

                def launch_search():
                    try:
                        settings = initSubsProSettings().search
                        session.openWithCallback(
                            on_subs_downloaded,
                            SubsProSearch,
                            E2SubsSeeker(session, settings),
                            settings,
                            None,
                            titles,
                            True,
                            False
                        )
                    except Exception as e:
                        print("Error launching SubsSupportPro from Hotkey:", e)

                timer = eTimer()
                try:
                    timer.timeout.connect(launch_search)
                except AttributeError:
                    timer.callback.append(launch_search)
                timer.start(300, True)
                session.search_timer = timer

    def launch_info(result=None):
        # 1. Determine which style the user selected
        style_choice = config.plugins.CustomChannelSelection.csseventinfo_style.value

        # 2. Select the corresponding class
        if style_choice == "2":
            TargetScreen = CssEventInfoScreen_2
        elif style_choice == "3":
            TargetScreen = CssEventInfoScreen_3
        elif style_choice == "4":
            TargetScreen = CssEventInfoScreen_4
        else:
            TargetScreen = CssEventInfoScreen_1

        # Grab the channel you are currently watching
        service = session.nav.getCurrentlyPlayingServiceReference()

        # Try to instantly pull the live event from the tuner before opening the screen
        live_evt = None
        if service:
            try:
                active_service = session.nav.getCurrentService()
                if active_service:
                    info = active_service.info()
                    if info:
                        live_evt = info.getEvent(0)
            except Exception:
                pass

        # Store the fast event in a safe global location so the screen can find it!
        session.nav.fast_hotkey_evt = live_evt

        if service:
            try:
                # Open WITH callback to catch the GREEN button action using the selected screen
                session.openWithCallback(
                    hotkey_callback, TargetScreen, service)
            except Exception:
                try:
                    session.openWithCallback(hotkey_callback, TargetScreen)
                except Exception as e:
                    print("[CustomChannelSelection] Error opening TargetScreen:", e)

    launch_info()


def _refresh_storage_paths():
    try:
        from Components.Renderer.Css_Utils import refresh_media_paths
        refresh_media_paths()
    except Exception:
        pass
    try:
        from Components.Renderer.CssEMCBase import refresh_emc_paths
        refresh_emc_paths()
    except Exception:
        pass


def autostart_infobar(reason, session=None, **kwargs):
    if reason == 0 and session:
        init_infobar_overlay(session)


def main(session, **kwargs):
    def run_plugin(result=None):
        # Catch Subtitles search action
        if isinstance(result, dict) and result.get("action") == "search_subs":
            # Extract the new list of titles
            titles = result.get("titles", [])
            if not titles and result.get("title"):
                titles = [result.get("title")]
            if SubsSupportPro:
                def on_subs_downloaded(subtitle=None):
                    if subtitle:
                        print(
                            "[CustomChannelSelection] Subtitle downloaded:", subtitle)
                        try:
                            settings = initSubsProSettings()
                            subsLoader = SubsLoader(
                                PARSERS, ALL_LANGUAGES_ENCODINGS + ENCODINGS[settings.encodingsGroup.getValue()])
                            subsList, subsEnc = subsLoader.load(
                                subtitle, fps=getFps(session))

                            if subsList:
                                subsScreen = session.instantiateDialog(
                                    SubsScreen, settings.external)
                                subsEngine = SubsEngineDVB(
                                    session, settings.engine, subsScreen)
                                subsEngine.setSubsList(subsList)

                                session.openWithCallback(
                                    lambda *args: session.deleteDialog(
                                        subsScreen),
                                    SubsProControllerDVB,
                                    subsEngine,
                                    config.plugins.subsSupportPro.dvb.autoSync.value,
                                    False,
                                    None,
                                    settings.external
                                )
                        except Exception as e:
                            print(
                                "[CustomChannelSelection] Failed to load Subtitle manually:", e)

                def launch_search():
                    try:
                        settings = initSubsProSettings().search
                        session.openWithCallback(
                            on_subs_downloaded,
                            SubsProSearch,
                            E2SubsSeeker(session, settings),
                            settings,
                            None,
                            titles,  # <--- Pass the full list of titles here!
                            True,
                            False
                        )
                    except Exception as e:
                        print("Error launching SubsSupportPro:", e)

                timer = eTimer()
                try:
                    timer.timeout.connect(launch_search)
                except AttributeError:
                    timer.callback.append(launch_search)
                timer.start(300, True)
                session.search_timer = timer
            return

        if result is True:
            session.openWithCallback(run_plugin, CustomChannelSelectionScreen)

    session.openWithCallback(run_plugin, CustomChannelSelectionScreen)


# ------------------------------------------------
# PLUGIN REGISTRATION
# ------------------------------------------------
def Plugins(**kwargs):
    return [
        # 1. Autostart with infobar
        PluginDescriptor(
            name="CSS InfoBar Autostart",
            description="Initialize InfoBar Overlays",
            where=PluginDescriptor.WHERE_SESSIONSTART,
            fnc=autostart_infobar
        ),
        # 2. Main Plugin entry
        PluginDescriptor(
            name="Custom Channel Selection",
            description="Custom Channel Selection Style",
            where=[PluginDescriptor.WHERE_PLUGINMENU,
                   PluginDescriptor.WHERE_EXTENSIONSMENU],
            icon="plugin.png",
            fnc=main
        ),
        # 3. Hotkey entry for CSS Event Info
        PluginDescriptor(
            name="CSS Event Info",
            description="Show Advanced CSS Event Info",
            where=[PluginDescriptor.WHERE_EXTENSIONSMENU,
                   PluginDescriptor.WHERE_EVENTINFO],
            fnc=open_css_event_info
        )
    ]
