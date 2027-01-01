from Components.ServiceEventTracker import ServiceEventTracker
from Components.Sources.ServiceEvent import ServiceEvent
from enigma import eTimer, iPlayableService  # type: ignore
from Screens.InfoBar import InfoBar
from Screens.Screen import Screen
from .res_utils import get_adapted_skin

from .api_config import cfg

poster_overlay = None
backdrop_overlay = None
current_session = None

# =========================================================
# 1. POSTER OVERLAY
# =========================================================


class CssInfoBarPosterOverlay(Screen):
    def __init__(self, session):
        Screen.__init__(self, session)
        self["ServiceEvent"] = ServiceEvent()

        self.__event_tracker = ServiceEventTracker(screen=self, eventmap={
            iPlayableService.evStart: self.refresh,
            iPlayableService.evUpdatedEventInfo: self.refresh
        })

        p_size = cfg.infobar_poster_size.value
        p_x = cfg.infobar_poster_x.value
        p_y = cfg.infobar_poster_y.value
        p_radius = cfg.infobar_poster_radius.value  # <-- NEW

        # Injecting {pr} into cornerRadius
        self.skin = get_adapted_skin(f'''
            <screen name="CssInfoBarPosterOverlay" position="{p_x},{p_y}" size="{p_size}" flags="wfNoBorder" backgroundColor="#ff000000" zPosition="15">
                <widget source="ServiceEvent" render="CssPoster" position="0,0" size="{p_size}" alphatest="blend" transparent="1" cornerRadius="{p_radius}"/>
            </screen>
        ''')

    def refresh(self):
        service = self.session.nav.getCurrentlyPlayingServiceReference()
        if service:
            self["ServiceEvent"].newService(service)

# =========================================================
# 2. BACKDROP OVERLAY
# =========================================================


class CssInfoBarBackdropOverlay(Screen):
    def __init__(self, session):
        Screen.__init__(self, session)
        self["ServiceEvent"] = ServiceEvent()

        self.__event_tracker = ServiceEventTracker(screen=self, eventmap={
            iPlayableService.evStart: self.refresh,
            iPlayableService.evUpdatedEventInfo: self.refresh
        })

        b_size = cfg.infobar_backdrop_size.value
        b_x = cfg.infobar_backdrop_x.value
        b_y = cfg.infobar_backdrop_y.value
        b_radius = cfg.infobar_backdrop_radius.value  # <-- NEW

        # Injecting {br} into cornerRadius
        self.skin = get_adapted_skin(f'''
            <screen name="CssInfoBarBackdropOverlay" position="{b_x},{b_y}" size="{b_size}" flags="wfNoBorder" backgroundColor="#ff000000" zPosition="15">
                <widget source="ServiceEvent" render="CssBackdrop" position="0,0" size="{b_size}" alphatest="blend" transparent="1" cornerRadius="{b_radius}"/>
            </screen>
        ''')

    def refresh(self):
        service = self.session.nav.getCurrentlyPlayingServiceReference()
        if service:
            self["ServiceEvent"].newService(service)


# =========================================================
# 100% SAFE INFOBAR HOOKING
# =========================================================
def show_overlay():
    try:
        if cfg.infobar_poster.value and poster_overlay:
            poster_overlay.show()
            poster_overlay.refresh()  # Triggers animation when pressing OK

        if cfg.infobar_backdrop.value and backdrop_overlay:
            backdrop_overlay.show()
            backdrop_overlay.refresh()  # Triggers animation when pressing OK
    except Exception as e:
        print("[CssInfoBar] Error in show_overlay:", e)


def hide_overlay():
    try:
        if poster_overlay:
            poster_overlay.hide()

        if backdrop_overlay:
            backdrop_overlay.hide()
    except Exception as e:
        print("[CssInfoBar] Error in hide_overlay:", e)


class OverlayHook:
    def __init__(self, session):
        self.session = session
        self.timer = eTimer()
        try:
            self.timer_conn = self.timer.timeout.connect(self.check_infobar)
        except AttributeError:
            self.timer.callback.append(self.check_infobar)
        self.timer.start(1000, False)

    def check_infobar(self):
        if InfoBar.instance:
            if not hasattr(InfoBar.instance, "css_hooked"):
                InfoBar.instance.onShow.append(show_overlay)
                InfoBar.instance.onHide.append(hide_overlay)
                InfoBar.instance.css_hooked = True
                self.timer.stop()


hook_instance = None


def init_infobar_overlay(session):
    global poster_overlay, backdrop_overlay, current_session, hook_instance
    current_session = session

    if poster_overlay is None:
        poster_overlay = session.instantiateDialog(CssInfoBarPosterOverlay)
        poster_overlay.hide()

    if backdrop_overlay is None:
        backdrop_overlay = session.instantiateDialog(CssInfoBarBackdropOverlay)
        backdrop_overlay.hide()

    # Start the background hooker
    if hook_instance is None:
        hook_instance = OverlayHook(session)


def recreate_overlay():
    global poster_overlay, backdrop_overlay
    if poster_overlay:
        poster_overlay.close()
        poster_overlay = None

    if backdrop_overlay:
        backdrop_overlay.close()
        backdrop_overlay = None

    if current_session:
        poster_overlay = current_session.instantiateDialog(
            CssInfoBarPosterOverlay)
        poster_overlay.hide()

        backdrop_overlay = current_session.instantiateDialog(
            CssInfoBarBackdropOverlay)
        backdrop_overlay.hide()
