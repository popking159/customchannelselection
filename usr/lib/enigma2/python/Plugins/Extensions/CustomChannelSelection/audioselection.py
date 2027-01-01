import datetime
import os
import signal
import subprocess

from Components.ActionMap import ActionMap
from Components.config import config
from Components.Label import Label
from Components.MenuList import MenuList
from enigma import (  # type: ignore
    RT_HALIGN_LEFT,
    RT_VALIGN_CENTER,
    eListboxPythonMultiContent,
    eTimer,
    gFont,
    iPlayableService,
)
from Screens.ChoiceBox import ChoiceBox
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen
from .res_utils import get_adapted_skin, scale_coord

from .api_config import cfg


def audio_log(msg):
    try:
        with open("/tmp/ext_audio.log", "a") as f:
            f.write("[{}] [ExtAudio] {}\n".format(
                datetime.datetime.now().strftime('%H:%M:%S'), msg))
    except Exception:
        pass

# --- EMBEDDED ALSA HELPER ---


def detect_alsa_device():
    if os.path.exists("/etc/asound.conf"):
        return "default"
    if os.path.exists("/proc/asound/card0"):
        return "hw:0,0"
    return "default"

# --- EMBEDDED FFMPEG WRAPPER ---


def clamp(value, minv, maxv):
    return max(minv, min(maxv, value))


def get_boxtype():
    try:
        with open("/proc/stb/info/boxtype", "r") as f:
            return f.read().strip()
    except Exception:
        return ""


def use_new_adelay_syntax():
    bt = get_boxtype()
    return bt in ("novaler4kse", "novaler4kpro")


def build_ffmpeg_cmd(url, delay_sec=0, volume_level=None, track_index=None):
    alsa_device = detect_alsa_device()
    input_part = f"-i '{url}'"
    filters = []

    # If delay_sec is > 0, we delay the audio stream
    if delay_sec is not None and delay_sec > 0:
        delay_sec = clamp(delay_sec, 0, 60)
        delay_ms = int(delay_sec * 1000)
        if use_new_adelay_syntax():
            filters.append(f"adelay=delays={delay_ms}|{delay_ms}:all=1")
        else:
            filters.append(f"adelay={delay_ms}|{delay_ms}")

    if volume_level is not None:
        vol_norm = clamp(int(volume_level), 1, 100)
        vol_factor = 0.2 + (vol_norm - 1) * (1.8 / 99.0)
        filters.append(f"volume={vol_factor:.2f}")

    af_part = ""
    if filters:
        filter_str = ",".join(filters)
        af_part = f'-af "{filter_str}"'

    # If delay_sec is < 0, we use -ss to trim the start of the audio stream
    ss_part = ""
    if delay_sec is not None and delay_sec < 0:
        trim_sec = clamp(abs(delay_sec), 0, 60)
        ss_part = f"-ss {trim_sec}"

    map_part = ""
    if track_index is not None and track_index >= 0:
        map_part = f"-map 0:a:{int(track_index)}"

    parts = [
        "ffmpeg",
        ss_part,
        input_part,
        af_part,
        map_part,
        "-vn",
        "-f alsa",
        alsa_device,
    ]
    return " ".join(p for p in parts if p.strip())


# --- TRANSPARENT OVERLAY COUNTER SCREEN (NUMBERS ONLY) ---
class TimeShiftCounterScreen(Screen):
    def __init__(self, session, total_seconds):
        self.skin = get_adapted_skin("""
        <screen position="center,center" size="250,120" flags="wfNoBorder" backgroundColor="transparent">
            <widget name="counter_label" position="0,0" size="250,120" font="Regular;70" halign="center" valign="center" foregroundColor="#ffffff" backgroundColor="transparent" transparent="1" zPosition="1"/>
        </screen>
        """)
        Screen.__init__(self, session)
        self.session = session
        self.remaining = float(total_seconds)

        self["counter_label"] = Label(f"{self.remaining:.1f}")
        self.timer = eTimer()
        try:
            self.timer_conn = self.timer.timeout.connect(self.onTick)
        except AttributeError:
            self.timer.callback.append(self.onTick)
        self.onShow.append(self.startTimer)

    def startTimer(self):
        self.timer.start(100, False)

    def onTick(self):
        self.remaining -= 0.1
        if self.remaining <= 0.05:
            self.timer.stop()
            self.close()
        else:
            self["counter_label"].setText(f"{self.remaining:.1f}")


# --- EXTERNAL AUDIO ENGINE ---
class ExternalAudioManager:
    process = None
    current_url = None
    nav_hooked = False
    ignore_nav = False
    reset_nav_timer = None

    session = None
    ts_delay = 0.0
    ts_retry_count = 0
    ts_timer = None
    ts_pause_timer = None
    start_ts_delayed_timer = None
    restart_defer_timer = None
    play_defer_timer = None

    @classmethod
    def attach(cls, session):
        if not cls.nav_hooked and session:
            session.nav.event.append(cls.on_nav_event)
            cls.nav_hooked = True

    @classmethod
    def on_nav_event(cls, event):
        if cls.ignore_nav:
            return
        if event in (iPlayableService.evEnd, iPlayableService.evStopped):
            audio_log(
                "Enigma2 event evEnd/evStopped detected. Zapping or stopping detected.")
            cls.stop(restart_service=False)

    @classmethod
    def get_streams(cls):
        # 1. Embed Fox FM streams directly
        streams = [
            {"display_name": "Fox FM1", "url": "http://foxfm.xyz/1"},
            {"display_name": "Fox FM2", "url": "http://foxfm.xyz/2"},
            {"display_name": "Fox FM3", "url": "http://foxfm.xyz/3"},
            {"display_name": "Fox FM4", "url": "http://foxfm.xyz/4"},
            {"display_name": "Fox FM5", "url": "http://foxfm.xyz/5"},
            {"display_name": "Fox FM6", "url": "http://foxfm.xyz/6"},
            {"display_name": "Fox FM7", "url": "http://foxfm.xyz/7"},
            {"display_name": "Fox FM8", "url": "http://foxfm.xyz/8"},
            {"display_name": "Fox FM9", "url": "http://foxfm.xyz/9"}
        ]

        txt_path = "/etc/enigma2/external_audio.txt"

        # 2. Create the file with Nogoom FM if it doesn't exist
        if not os.path.exists(txt_path):
            try:
                with open(txt_path, "w") as f:
                    f.write(
                        "Nogoom FM|https://audio.nrpstream.com/listen/nogoumfm/radio.mp3\n")
            except Exception as e:
                audio_log(
                    f"Failed to create default external_audio.txt: {e}")

        # 3. Read custom streams from the file and append them
        if os.path.exists(txt_path):
            try:
                with open(txt_path, "r") as f:
                    for line in f:
                        line = line.strip()
                        # Ignore empty lines and comments
                        if line and not line.startswith("#") and "|" in line:
                            parts = line.split("|", 1)
                            if len(parts) == 2:
                                streams.append({
                                    "display_name": parts[0].strip(),
                                    "url": parts[1].strip()
                                })
            except Exception as e:
                audio_log(f"Error reading external_audio.txt: {e}")

        return streams

    @classmethod
    def play(cls, url, session=None, delay=0.0):
        audio_log(f"play() invoked. URL: {url}, Delay: {delay}")
        cls.stop(session, restart_service=False)
        cls.current_url = url
        cls.session = session
        cls.ts_retry_count = 0

        # Separate Audio Delay (Negative) vs Video TimeShift Delay (Positive)
        cls.audio_delay_to_ffmpeg = 0.0
        if delay > 0:
            cls.ts_delay = delay
        elif delay < 0:
            cls.ts_delay = 0.0
            cls.audio_delay_to_ffmpeg = abs(delay)
        else:
            cls.ts_delay = 0.0

        # Defer execution by 300ms to allow UI screen to close completely
        cls.play_defer_timer = eTimer()
        try:
            cls.play_defer_timer_conn = cls.play_defer_timer.timeout.connect(
                cls._play_deferred)
        except AttributeError:
            cls.play_defer_timer.callback.append(cls._play_deferred)
        cls.play_defer_timer.start(300, True)

    @classmethod
    def _play_deferred(cls):
        audio_log("Executing deferred playback routines...")
        restarted_service = False

        if cls.ts_delay <= 0.0 and cls.session:
            try:
                current_playing = cls.session.nav.getCurrentService()
                if current_playing:
                    ts = current_playing.timeshift()
                    if ts and ts.isTimeshiftEnabled():
                        audio_log(
                            "Stopping residual TimeShift buffer as new delay is 0.0")
                        ts.stopTimeshift()
            except Exception as e:
                audio_log(f"Error stopping residual timeshift: {e}")

        if cls.session and os.path.exists('/dev/dvb/adapter0/audio0'):
            audio_log("Hardware audio0 found. Executing mute hack...")
            cls.ignore_nav = True
            last_service = cls.session.nav.getCurrentlyPlayingServiceReference()
            if last_service:
                cls.session.nav.stopService()
                try:
                    os.rename('/dev/dvb/adapter0/audio0',
                              '/dev/dvb/adapter0/audio10')
                    audio_log("Successfully renamed audio0 to audio10")
                except Exception as e:
                    audio_log(f"Rename failed: {e}")
                cls.session.nav.playService(last_service)
                restarted_service = True
                audio_log("Service restarted for mute hack")

                cls.reset_nav_timer = eTimer()
                try:
                    cls.reset_nav_timer_conn = cls.reset_nav_timer.timeout.connect(
                        cls.reset_ignore)
                except AttributeError:
                    cls.reset_nav_timer.callback.append(cls.reset_ignore)
                cls.reset_nav_timer.start(3000, True)

        try:
            vol_level = config.plugins.CustomChannelSelection.volLevel.value if hasattr(
                config.plugins.CustomChannelSelection, "volLevel") else 100
        except Exception:
            vol_level = 100

        cmd = build_ffmpeg_cmd(
            cls.current_url, delay_sec=cls.audio_delay_to_ffmpeg, volume_level=vol_level)
        audio_log(f"Final Command: {cmd}")

        try:
            cmd_with_log = cmd + " > /tmp/ext_audio_sys.log 2>&1"
            cls.process = subprocess.Popen(
                cmd_with_log,
                shell=True,
                preexec_fn=os.setsid if hasattr(os, 'setsid') else None,
            )
            audio_log(
                f"Subprocess started successfully with PID: {cls.process.pid}")
        except Exception as e:
            audio_log(f"Error starting process: {e}")

        if cls.session and cls.ts_delay > 0.0:
            audio_log(f"Scheduling TimeShift for {cls.ts_delay}s")
            cls.start_ts_delayed_timer = eTimer()
            try:
                cls.start_ts_delayed_timer_conn = cls.start_ts_delayed_timer.timeout.connect(
                    cls.applyTimeShiftSilentRetry)
            except AttributeError:
                cls.start_ts_delayed_timer.callback.append(
                    cls.applyTimeShiftSilentRetry)
            wait_time = 1000 if restarted_service else 100
            cls.start_ts_delayed_timer.start(wait_time, True)
        else:
            audio_log("No TimeShift scheduled.")

    @classmethod
    def _retry_ts(cls):
        cls.ts_retry_count += 1
        if cls.ts_retry_count <= 25:
            cls.start_ts_delayed_timer = eTimer()
            try:
                cls.start_ts_delayed_timer_conn = cls.start_ts_delayed_timer.timeout.connect(
                    cls.applyTimeShiftSilentRetry)
            except AttributeError:
                cls.start_ts_delayed_timer.callback.append(
                    cls.applyTimeShiftSilentRetry)
            cls.start_ts_delayed_timer.start(250, True)
        else:
            audio_log("TimeShift auto-start failed after 25 retries.")

    @classmethod
    def applyTimeShiftSilentRetry(cls):
        if not cls.session:
            return

        service = cls.session.nav.getCurrentService()
        if not service:
            return cls._retry_ts()

        ts = service.timeshift()
        if not ts:
            return cls._retry_ts()

        if cls.ts_delay <= 0.0:
            if ts.isTimeshiftEnabled():
                ts.stopTimeshift()
            return

        if not ts.isTimeshiftEnabled():
            audio_log("Starting TimeShift...")
            ts.startTimeshift()
            ts.activateTimeshift()

            cls.ts_pause_timer = eTimer()
            try:
                cls.ts_pause_timer_conn = cls.ts_pause_timer.timeout.connect(
                    cls.doPauseAndWait)
            except AttributeError:
                cls.ts_pause_timer.callback.append(cls.doPauseAndWait)
            cls.ts_pause_timer.start(250, True)
        else:
            cls.doPauseAndWait()

    @classmethod
    def doPauseAndWait(cls):
        if not cls.session:
            return

        service = cls.session.nav.getCurrentService()
        pauseable = service and service.pause()

        if not pauseable:
            audio_log("Service not pauseable yet, retrying...")
            return cls._retry_ts()

        cls.ts_retry_count = 0
        audio_log("Freezing video stream...")
        pauseable.pause()

        compensated_delay = cls.ts_delay + 0.5
        try:
            cls.session.open(TimeShiftCounterScreen, compensated_delay)
        except Exception as e:
            audio_log(f"TimeShift Overlay Error: {e}")

        cls.ts_timer = eTimer()
        try:
            cls.ts_timer_conn = cls.ts_timer.timeout.connect(
                cls.unpauseVideoNative)
        except AttributeError:
            cls.ts_timer.callback.append(cls.unpauseVideoNative)
        cls.ts_timer.start(int(compensated_delay * 1000), True)

    @classmethod
    def unpauseVideoNative(cls):
        audio_log("Unpausing video stream...")
        if not cls.session:
            return
        service = cls.session.nav.getCurrentService()
        pauseable = service and service.pause()
        if pauseable:
            pauseable.unpause()

    @classmethod
    def reset_ignore(cls):
        cls.ignore_nav = False

    @classmethod
    def stop(cls, session=None, restart_service=False):
        audio_log("Stopping external audio...")
        if getattr(cls, 'start_ts_delayed_timer', None):
            cls.start_ts_delayed_timer.stop()
        if getattr(cls, 'ts_pause_timer', None):
            cls.ts_pause_timer.stop()
        if getattr(cls, 'ts_timer', None):
            cls.ts_timer.stop()
        if getattr(cls, 'restart_defer_timer', None):
            cls.restart_defer_timer.stop()

        if cls.process:
            try:
                if hasattr(os, 'killpg'):
                    os.killpg(os.getpgid(cls.process.pid), signal.SIGTERM)
                else:
                    cls.process.terminate()
                cls.process.wait(timeout=2)
            except Exception:
                try:
                    cls.process.kill()
                except Exception:
                    pass
            cls.process = None

        cls.current_url = None
        cls.ts_delay = 0.0

        try:
            subprocess.Popen("killall -9 ffmpeg 2>/dev/null", shell=True)
        except Exception:
            pass

        # --- RESTORE ORIGINAL DVB AUDIO ROUTINE ---
        if os.path.exists('/dev/dvb/adapter0/audio10'):
            audio_log("Restoring hardware audio (audio10 -> audio0)...")
            try:
                os.rename('/dev/dvb/adapter0/audio10',
                          '/dev/dvb/adapter0/audio0')
            except Exception:
                pass

            if session and restart_service:
                audio_log("Preparing to force service restart to hook audio0...")
                cls.ignore_nav = True
                last_service = session.nav.getCurrentlyPlayingServiceReference()
                if last_service:
                    try:
                        current_playing = session.nav.getCurrentService()
                        if current_playing:
                            ts = current_playing.timeshift()
                            if ts and ts.isTimeshiftEnabled():
                                audio_log(
                                    "Safely stopping TimeShift before service restart.")
                                ts.stopTimeshift()
                    except Exception as e:
                        audio_log(
                            f"Error stopping TimeShift prior to restart: {e}")

                    cls.restart_defer_timer = eTimer()
                    try:
                        cls.restart_defer_timer_conn = cls.restart_defer_timer.timeout.connect(
                            lambda: cls._do_restart_service(session, last_service))
                    except AttributeError:
                        cls.restart_defer_timer.callback.append(
                            lambda: cls._do_restart_service(session, last_service))
                    cls.restart_defer_timer.start(500, True)

    @classmethod
    def _do_restart_service(cls, session, last_service):
        audio_log("Executing deferred service restart to finalize audio restore...")
        session.nav.stopService()
        session.nav.playService(last_service)

        cls.reset_nav_timer = eTimer()
        try:
            cls.reset_nav_timer_conn = cls.reset_nav_timer.timeout.connect(
                cls.reset_ignore)
        except AttributeError:
            cls.reset_nav_timer.callback.append(cls.reset_ignore)
        cls.reset_nav_timer.start(3000, True)


ext_audio_player = ExternalAudioManager

# --- Audio Selection UI ---


class CustomAudioSelectionScreen(Screen):
    skin = """
        <screen name="CustomAudioSelectionScreen" position="20,25" size="740,1030" flags="wfNoBorder" backgroundColor="transparent">
            <widget name="list" position="20,20" size="700,920" scrollbarMode="showNever" transparent="1" backgroundColor="transparent" backgroundColorSelected="transparent" />
            <widget name="delay_info" position="20,950" size="700,50" font="Regular;26" halign="center" valign="center" foregroundColor="#FFD700" backgroundColor="transparent" transparent="1" />
        </screen>
    """

    def __init__(self, session):
        self.skin = get_adapted_skin(self.skin)
        Screen.__init__(self, session)

        self["list"] = MenuList([], enableWrapAround=True,
                                content=eListboxPythonMultiContent)
        self["list"].l.setFont(0, gFont("Regular", scale_coord(26)))
        self["list"].l.setItemHeight(scale_coord(55))
        self["delay_info"] = Label("")

        self.tracks = []
        self.pending_timeshift_delay = ExternalAudioManager.ts_delay
        self.updateDelayInfo()

        ExternalAudioManager.attach(session)

        self["actions"] = ActionMap(["SetupActions", "ColorActions", "OkCancelActions"], {
            "ok": self.ok,
            "cancel": self.cancel,
            "blue": self.openTimeshift,
        }, -1)

        self.onLayoutFinish.append(self.updateList)

    def updateDelayInfo(self):
        if self.pending_timeshift_delay == 0.0:
            self["delay_info"].setText("Sync Delay: Disabled")
        elif self.pending_timeshift_delay > 0.0:
            self["delay_info"].setText(
                f"Video TimeShift Delay: +{self.pending_timeshift_delay:.1f}s")
        else:
            self["delay_info"].setText(
                f"Audio Delay: {self.pending_timeshift_delay:.1f}s")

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

    def buildEntry(self, name, selected=""):
        res = [name]
        bg_normal, bg_selected = self.getColors()

        res.append((eListboxPythonMultiContent.TYPE_RECT, 0, 0, scale_coord(700),
                   scale_coord(50), bg_normal, bg_selected, 0, None, None, scale_coord(12), scale_coord(15)))

        # Draw X if selected
        text_str = "[X] " + name if selected == "X" else "    " + name
        res.append((eListboxPythonMultiContent.TYPE_TEXT, scale_coord(20), 0, scale_coord(660), scale_coord(50), 0, RT_HALIGN_LEFT |
                   RT_VALIGN_CENTER, text_str, 0xFFFFFF, 0xFFFFFF, bg_normal, bg_selected))
        return res

    def updateList(self):
        self.tracks = []
        list_data = []

        service = self.session.nav.getCurrentService()
        audio = service and service.audioTracks()
        current_native_track = audio.getCurrentTrack() if audio else -1

        if audio:
            n = audio.getNumberOfTracks()
            for i in range(n):
                info = audio.getTrackInfo(i)
                desc = info.getDescription()
                lang = info.getLanguage()
                track_name = f"DVB: {desc} ({lang})"
                selected = "X" if (
                    ExternalAudioManager.current_url is None and i == current_native_track) else ""
                self.tracks.append(
                    {"type": "native", "idx": i, "name": track_name})
                list_data.append(self.buildEntry(track_name, selected))

        ext_streams = ExternalAudioManager.get_streams()
        for stream in ext_streams:
            track_name = "EXT: {}".format(
                stream.get("display_name", "Web Audio"))
            selected = "X" if ExternalAudioManager.current_url == stream.get(
                "url") else ""
            self.tracks.append(
                {"type": "external", "url": stream.get("url"), "name": track_name})
            list_data.append(self.buildEntry(track_name, selected))

        self["list"].l.setList(list_data)

    def ok(self):
        audio_log("UI ok() invoked.")
        try:
            idx = self["list"].getSelectedIndex()
            if idx >= 0 and idx < len(self.tracks):
                track = self.tracks[idx]

                if track["type"] == "native":
                    audio_log("Selected Native Track.")
                    ExternalAudioManager.stop(
                        self.session, restart_service=True)
                    service = self.session.nav.getCurrentService()
                    audio = service and service.audioTracks()
                    if audio:
                        audio.selectTrack(track["idx"])
                    self.close({"action": "play_audio"})

                elif track["type"] == "external":
                    audio_log(
                        "Selected External Track: {}".format(track["url"]))
                    ExternalAudioManager.play(
                        track["url"], self.session, delay=self.pending_timeshift_delay)
                    self.close({"action": "play_audio"})
        except Exception as e:
            audio_log(f"Exception in UI ok(): {e}")
            self.close()

    def cancel(self):
        self.close()

    def openTimeshift(self):
        choices = []
        for i in range(10, 0, -1):
            val = -i * 0.5
            choices.append((f"Audio Delay ({val:.1f}s)", val))

        choices.append(("No Delay (0.0s)", 0.0))

        for i in range(1, 61):
            val = i * 0.5
            choices.append((f"Video TimeShift (+{val:.1f}s)", val))

        self.session.openWithCallback(
            self.applyTimeshift, ChoiceBox, title="Select Sync Delay", list=choices)

    def applyTimeshift(self, choice):
        if not choice:
            return

        delay_sec = choice[1]
        self.pending_timeshift_delay = delay_sec
        self.updateDelayInfo()

        if delay_sec == 0.0:
            msg = "Sync Delay disabled.\nSelect a track and press OK to apply."
        elif delay_sec > 0:
            msg = f"Video TimeShift delay set to +{delay_sec:.1f}s.\nSelect an external audio stream and press OK to apply it."
        else:
            msg = f"Audio delay set to {delay_sec:.1f}s.\nSelect an external audio stream and press OK to apply it."

        self.session.open(MessageBox, msg, MessageBox.TYPE_INFO, timeout=4)
