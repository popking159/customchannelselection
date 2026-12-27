#!/bin/sh
# wget -qO - https://raw.githubusercontent.com/popking159/customchannelselection/refs/heads/main/myinstaller.sh | /bin/sh
# =========================================================================
# CustomChannelSelection Auto-Installer / Updater
# Universal Pure-Python Package Downloader
# =========================================================================

PLUGIN_NAME="CustomChannelSelection"
PKG_BASE="enigma2-plugin-extensions-customchannelselection"
VERSION="2.2.0"
ARCH="all"
USERNAME="popking159"
REPO="customchannelselection"

PLUGIN_PATH="/usr/lib/enigma2/python/Plugins/Extensions/CustomChannelSelection"
RENDERER_PATH="/usr/lib/enigma2/python/Components/Renderer"

# Terminal Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

TMP_DIR="/var/volatile/tmp"
[ -d "$TMP_DIR" ] || TMP_DIR="/tmp"
BACKUP_TMDB_KEY="$TMP_DIR/css_tmdb_key.bak"

PKG_MANAGER=""

log() {
    case "$1" in
        *\[INFO\]*) echo -e "${CYAN}$1${NC}" ;;
        *\[OK\]*) echo -e "${GREEN}$1${NC}" ;;
        *\[WARN\]*) echo -e "${YELLOW}$1${NC}" ;;
        *\[ERROR\]*) echo -e "${RED}$1${NC}" ;;
        *) echo -e "$1" ;;
    esac
}

has_cmd() {
    command -v "$1" >/dev/null 2>&1
}

echo -e "${GREEN}====================================================${NC}"
echo -e "${GREEN}         $PLUGIN_NAME IPK INSTALLER                 ${NC}"
echo -e "${GREEN}                  by MNASR                          ${NC}"
echo -e "${GREEN}====================================================${NC}"

# 1. Detect Package Manager
if has_cmd opkg; then
    PKG_MANAGER="opkg"
elif has_cmd apt-get; then
    PKG_MANAGER="apt"
else
    log "[ERROR] No supported package manager (opkg/apt) found!"
    exit 1
fi
log "[INFO] Package manager detected: ${PKG_MANAGER}"

# 2. Verify Python 3 Availability
if ! has_cmd python3; then
    log "[ERROR] Python 3 is required!"
    exit 1
fi
log "[INFO] Python 3 detected."

# 3. Construct IPK File Name and Download URL
IPK_NAME="${PKG_BASE}_${VERSION}_${ARCH}.ipk"
PLUGIN_URL="https://raw.githubusercontent.com/${USERNAME}/${REPO}/main/${IPK_NAME}"
TMP_FILE="$TMP_DIR/$IPK_NAME"

log "[INFO] Target Package: $IPK_NAME"

# 4. Download IPK Archive before touching existing files
log "[INFO] Downloading IPK package from GitHub..."
rm -f "$TMP_FILE"

if has_cmd wget; then
    wget -q --no-check-certificate "$PLUGIN_URL" -O "$TMP_FILE"
elif has_cmd curl; then
    curl -s -k -L "$PLUGIN_URL" -o "$TMP_FILE"
else
    log "[ERROR] Neither wget nor curl is available!"
    exit 1
fi

if [ ! -s "$TMP_FILE" ] || grep -q -i "<html" "$TMP_FILE" || grep -q "404: Not Found" "$TMP_FILE"; then
    log "[ERROR] Download failed! Package $IPK_NAME could not be fetched from GitHub."
    log "[ERROR] URL Checked: $PLUGIN_URL"
    rm -f "$TMP_FILE"
    exit 1
fi

# 5. Back up user TMDB API key if present
rm -f "$BACKUP_TMDB_KEY"
if [ -s "$PLUGIN_PATH/tmdb_key" ]; then
    cp -f "$PLUGIN_PATH/tmdb_key" "$BACKUP_TMDB_KEY" >/dev/null 2>&1
    log "[INFO] Backed up existing TMDB API key."
fi

# 6. Check and Remove Previous Version (clears old .so files so new .py files load cleanly)
log "[INFO] Checking for previous installations..."
OLD_INSTALLED=0

if [ "$PKG_MANAGER" = "opkg" ]; then
    if opkg status "$PKG_BASE" 2>/dev/null | grep -q "^Status:.*installed"; then
        log "[WARN]    -> Old package version detected. Uninstalling via opkg..."
        opkg remove "$PKG_BASE" --force-depends >/dev/null 2>&1
        OLD_INSTALLED=1
    fi
elif [ "$PKG_MANAGER" = "apt" ]; then
    if dpkg-query -W -f='${Status}' "$PKG_BASE" 2>/dev/null | grep -q "install ok installed"; then
        log "[WARN]    -> Old package version detected. Uninstalling via apt..."
        apt-get remove -y "$PKG_BASE" >/dev/null 2>&1
        OLD_INSTALLED=1
    fi
fi

if [ -d "$PLUGIN_PATH" ]; then
    log "[WARN]    -> Old plugin directory detected. Removing..."
    rm -rf "$PLUGIN_PATH"
    OLD_INSTALLED=1
fi

if ls "$RENDERER_PATH"/Css*.so "$RENDERER_PATH"/Css*.py "$RENDERER_PATH"/Css*.pyc "$RENDERER_PATH"/Css*.pyo >/dev/null 2>&1; then
    log "[WARN]    -> Old CSS renderer files detected. Removing..."
    rm -f "$RENDERER_PATH"/Css*.so "$RENDERER_PATH"/Css*.py "$RENDERER_PATH"/Css*.pyc "$RENDERER_PATH"/Css*.pyo >/dev/null 2>&1
    rm -f "$RENDERER_PATH"/__pycache__/Css*.pyc >/dev/null 2>&1
    OLD_INSTALLED=1
fi

if [ $OLD_INSTALLED -eq 1 ]; then
    log "[OK]    -> Uninstallation of previous version complete."
else
    log "[INFO]    -> No previous version found."
fi

# 7. Update Package Feeds (best-effort so IPK dependencies can resolve)
log "[INFO] Updating package feeds..."
if [ "$PKG_MANAGER" = "opkg" ]; then
    opkg update >/dev/null 2>&1 || log "[WARN] opkg update failed, attempting installation anyway..."
elif [ "$PKG_MANAGER" = "apt" ]; then
    apt-get update >/dev/null 2>&1 || log "[WARN] apt-get update failed, attempting installation anyway..."
fi

# 8. Install the IPK
log "[INFO] Installing package..."
if [ "$PKG_MANAGER" = "opkg" ]; then
    opkg install --force-reinstall --force-overwrite "$TMP_FILE"
elif [ "$PKG_MANAGER" = "apt" ]; then
    dpkg -i "$TMP_FILE"
    apt-get install -f -y
fi

INSTALL_STATUS=$?

# 9. Restore user TMDB API key if backed up
if [ -s "$BACKUP_TMDB_KEY" ] && [ -d "$PLUGIN_PATH" ]; then
    cp -f "$BACKUP_TMDB_KEY" "$PLUGIN_PATH/tmdb_key" >/dev/null 2>&1
    log "[INFO] Restored backed-up TMDB API key."
fi
rm -f "$BACKUP_TMDB_KEY" "$TMP_FILE"
sync

if [ "$INSTALL_STATUS" -ne 0 ]; then
    log "[ERROR] Installation failed!"
    exit 1
fi

echo -e "${GREEN}====================================================${NC}"
echo -e "${GREEN}          $PLUGIN_NAME INSTALLATION COMPLETE        ${NC}"
echo -e "${GREEN}====================================================${NC}"
log "[OK] Installed successfully (Universal Pure-Python / $ARCH)."
log "[INFO] Please restart GUI / Enigma2 to activate changes."

exit 0
