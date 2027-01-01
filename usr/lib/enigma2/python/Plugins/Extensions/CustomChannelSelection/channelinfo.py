import os

from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap
from Components.Renderer.Picon import getPiconName
from enigma import ePicLoad, eServiceCenter, iServiceInformation  # type: ignore
from Screens.Screen import Screen
from .res_utils import get_adapted_skin


class CustomChannelInfoScreen(Screen):
    skin = """
        <screen name="CustomChannelInfoScreen" position="center,center" size="900,1000" title="Channel Info" flags="wfNoBorder" backgroundColor="#232c39">
            <!-- Picon on Top Right -->
            <widget name="picon" position="650,20" size="220,132" alphatest="blend" backgroundColor="#232c39" transparent="1" />

            <!-- Information Text aligned left using Console font for perfect spacing -->
            <widget name="info_text" position="30,20" size="610,910" font="Console;18" halign="left" valign="top" foregroundColor="#ffffff" backgroundColor="#232c39" transparent="1" />

            <!-- Close Button -->
            <widget name="key_red" position="350,940" size="200,40" font="Regular;24" halign="center" valign="center" backgroundColor="#232c39" transparent="1" />
            <eLabel position="350,980" size="200,5" backgroundColor="red" cornerRadius="2" />
        </screen>
    """

    def __init__(self, session, service, channel_num, current_bouquet_name):
        self.skin = get_adapted_skin(self.skin)
        Screen.__init__(self, session)
        self.service = service
        self.channel_num = channel_num
        self.bouquet_name = current_bouquet_name

        self["picon"] = Pixmap()
        self["info_text"] = Label("Loading...")
        self["key_red"] = Label("Close")

        self["actions"] = ActionMap(["SetupActions", "ColorActions"], {
            "cancel": self.close,
            "red": self.close,
            "ok": self.close,
        }, -1)

        self.onLayoutFinish.append(self.populate_info)

    def _get_val(self, infoHandler, what):
        v = infoHandler.getInfo(self.service, what)
        return v if v != -1 else None

    def _get_str(self, infoHandler, what):
        v = infoHandler.getInfoString(self.service, what)
        return v if v else "N/A"

    def format_pid(self, pid):
        if pid is None or pid == -1:
            return "N/A"
        return f"{hex(pid)[2:].zfill(4).upper():<8}dec: {pid}"

    def _line(self, key, val):
        return f"{key:<16}: {val}\n"

    def get_info_string(self):
        infoHandler = eServiceCenter.getInstance().info(self.service)
        if not infoHandler:
            return "No information available for this channel."

        nav_info = None
        current_ref = self.session.nav.getCurrentlyPlayingServiceReference()
        if current_ref and current_ref.toString() == self.service.toString():
            current_service = self.session.nav.getCurrentService()
            if current_service:
                nav_info = current_service.info()

        def _get_val(what):
            if nav_info:
                v = nav_info.getInfo(what)
                if v != -1:
                    return v
            v = infoHandler.getInfo(self.service, what)
            return v if v != -1 else None

        def _get_str(what):
            if nav_info:
                v = nav_info.getInfoString(what)
                if v:
                    return v
            v = infoHandler.getInfoString(self.service, what)
            return v if v else "N/A"

        name = infoHandler.getName(self.service) or "Unknown"
        provider = _get_str(iServiceInformation.sProvider)

        v_width = _get_val(iServiceInformation.sVideoWidth)
        v_height = _get_val(iServiceInformation.sVideoHeight)
        dimensions = f"{v_width} x {v_height}" if (
            v_width and v_height) else "N/A"

        aspect = _get_val(iServiceInformation.sAspect)
        v_format = "16:9" if aspect in [
            3, 4, 7, 8, 0xB, 0xC, 0xF, 0x10] else ("4:3" if aspect else "N/A")

        fps = _get_val(iServiceInformation.sFrameRate)
        frame_rate = str(fps) if fps else "N/A"

        audio_tracks = "N/A"
        subtitles = "0"
        if nav_info:
            try:
                audio = self.session.nav.getCurrentService().audioTracks()
                if audio:
                    audio_tracks = str(audio.getNumberOfTracks())
                sub = self.session.nav.getCurrentService().subtitle()
                if sub and sub.getSubtitleList():
                    subtitles = str(len(sub.getSubtitleList()))
            except Exception:
                pass

        is_crypted = False
        if infoHandler:
            try:
                if hasattr(infoHandler, "isCrypted"):
                    try:
                        if infoHandler.isCrypted():
                            is_crypted = True
                    except TypeError:
                        if infoHandler.isCrypted(self.service):
                            is_crypted = True
                if not is_crypted and hasattr(infoHandler, "getInfo"):
                    try:
                        if infoHandler.getInfo(self.service, iServiceInformation.sIsCrypted) == 1:
                            is_crypted = True
                    except TypeError:
                        if infoHandler.getInfo(iServiceInformation.sIsCrypted) == 1:
                            is_crypted = True
                if not is_crypted and hasattr(infoHandler, "getInfoObject") and hasattr(iServiceInformation, "sCAIDs"):
                    try:
                        caids = infoHandler.getInfoObject(
                            self.service, iServiceInformation.sCAIDs)
                        if caids:
                            is_crypted = True
                    except Exception:
                        pass
            except Exception:
                pass

        ref_str = self.service.toString()

        text = self._line("Service Name", name)
        text += self._line("Channel Num", self.channel_num)
        text += self._line("Provider", provider)
        text += self._line("State", "New program info")
        text += self._line("Encryption",
                           "Scrambled / Encrypted" if is_crypted else "Free-to-Air (FTA)")
        text += self._line("Dimensions", dimensions)
        text += self._line("Video Format", v_format)
        text += self._line("Frame Rate", frame_rate)
        text += self._line("Audio Tracks", audio_tracks)
        text += self._line("Subtitles", subtitles)
        text += self._line("Reference", ref_str) + "\n"

        text += "-" * 75 + "\nBouquets:\n"
        text += f"1- >>>>>>{self.bouquet_name}\n\n"

        text += "-" * 75 + "\nTuner:\n"
        tp_data = infoHandler.getInfoObject(
            self.service, iServiceInformation.sTransponderData)

        if tp_data and isinstance(tp_data, dict):
            tuner_type = tp_data.get("tuner_type", "Unknown")
            freq = tp_data.get(
                "frequency", 0) / 1000 if tuner_type == "DVB-S" else tp_data.get("frequency", 0)
            sym = tp_data.get("symbol_rate", 0) / 1000

            pol_map = {0: "Horizontal", 1: "Vertical",
                       2: "Circular Left", 3: "Circular Right"}
            fec_map = {0: "Auto", 1: "1/2", 2: "2/3", 3: "3/4", 4: "5/6",
                       5: "7/8", 6: "8/9", 7: "3/5", 8: "4/5", 9: "9/10", 15: "None"}
            inv_map = {0: "On", 1: "Off", 2: "Auto"}

            pol = pol_map.get(tp_data.get("polarization", -1), "Unknown")
            fec = fec_map.get(tp_data.get("fec_inner", -1), "Unknown")
            inv = inv_map.get(tp_data.get("inversion", -1), "Unknown")

            # --- Satellite Degree Fix ---
            pos = int(tp_data.get("orbital_position", 0))
            if pos > 1800:
                deg = (3600 - pos) / 10.0
                direction = "W"
            else:
                deg = pos / 10.0
                direction = "E"

            sat_name = f"{deg}{direction} Satellite"

            text += self._line("System", tuner_type)
            text += self._line("Satellite", sat_name)
            text += self._line("Frequency", int(freq))
            text += self._line("Inversion", inv)
            text += self._line("Symbol Rate", int(sym))
            text += self._line("Polarization", pol)
            text += self._line("FEC", fec) + "\n"
        else:
            text += "IPTV / Stream\n\n"

        text += "-" * 75 + "\nCodes:\n"

        namespace = _get_val(iServiceInformation.sNamespace)
        sid = _get_val(iServiceInformation.sSID)
        onid = _get_val(iServiceInformation.sONID)
        tsid = _get_val(iServiceInformation.sTSID)

        parts = ref_str.split(':')
        if len(parts) >= 7:
            try:
                if not sid:
                    sid = int(parts[3], 16)
                if not tsid:
                    tsid = int(parts[4], 16)
                if not onid:
                    onid = int(parts[5], 16)
                if not namespace:
                    namespace = int(parts[6], 16)
            except Exception:
                pass

        text += self._line("Namespace", hex(namespace)
                           [2:].zfill(4).upper() if namespace else "N/A")
        text += self._line("Video PID",
                           self.format_pid(_get_val(iServiceInformation.sVideoPID)))
        text += self._line("Audio PID",
                           self.format_pid(_get_val(iServiceInformation.sAudioPID)))
        text += self._line("PCR PID",
                           self.format_pid(_get_val(iServiceInformation.sPCRPID)))
        text += self._line("PMT PID",
                           self.format_pid(_get_val(iServiceInformation.sPMTPID)))
        text += self._line("SID", self.format_pid(sid))
        text += self._line("ONID", self.format_pid(onid))
        text += self._line("TSID", self.format_pid(tsid))

        text += "-" * 75 + "\n"
        return text

    def populate_info(self):
        picon_path = getPiconName(self.service.toString())
        if os.path.exists(picon_path):
            picload = ePicLoad()
            picload.setPara((220, 132, 1, 1, False, 1, "#00000000"))
            if picload.startDecode(picon_path, 0, 0, False) == 0:
                ptr = picload.getData()
                if ptr:
                    self["picon"].instance.setPixmap(ptr)

        info_string = self.get_info_string()
        self["info_text"].setText(info_string)
