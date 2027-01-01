#!/usr/bin/env bash
# ==============================================================================
# build_ipk.sh - Universal Pure-Python Enigma2 IPK Builder for
#                CustomChannelSelection
#
# Builds an Architecture: all IPK package (no cross-compilation toolchains
# required) compatible with Python 3.8 through Python 3.15+ across all Enigma2
# receiver architectures (aarch64, armv7ahf-neon, cortexa15hf-neon-vfpv4,
# mips32el, and others).
#
# Usage:
#   bash scripts/build_ipk.sh [VERSION]
#
# Outputs (in ./dist):
#   - enigma2-plugin-extensions-customchannelselection_<VERSION>_all.ipk
#   - enigma2-plugin-extensions-customchannelselection_all.ipk (stable alias)
#   - SHA256SUMS.txt
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

PACKAGE_NAME="enigma2-plugin-extensions-customchannelselection"
MAINTAINER="popking159"
HOMEPAGE="https://github.com/popking159/customchannelselection"
DEPENDS="enigma2, python3-core, python3-requests, python3-json"

DEST_PLUGIN_PATH="usr/lib/enigma2/python/Plugins/Extensions/CustomChannelSelection"
DEST_RENDERER_PATH="usr/lib/enigma2/python/Components/Renderer"

SRC_PLUGIN_DIR="${REPO_ROOT}/${DEST_PLUGIN_PATH}"
SRC_RENDERER_DIR="${REPO_ROOT}/${DEST_RENDERER_PATH}"
OUTPUT_DIR="${REPO_ROOT}/dist"

if [ ! -d "${SRC_PLUGIN_DIR}" ]; then
    echo "[ERROR] Plugin source directory not found: ${SRC_PLUGIN_DIR}" >&2
    exit 1
fi

if [ ! -d "${SRC_RENDERER_DIR}" ]; then
    echo "[ERROR] Renderer source directory not found: ${SRC_RENDERER_DIR}" >&2
    exit 1
fi

for tool in ar tar gzip sha256sum python3; do
    if ! command -v "${tool}" >/dev/null 2>&1; then
        echo "[ERROR] Required tool not found: ${tool}" >&2
        exit 1
    fi
done

# Auto-detect VERSION from plugin.py unless passed explicitly
if [ -n "${1:-}" ]; then
    VERSION="${1#v}"
else
    VERSION="$(python3 - "${SRC_PLUGIN_DIR}/plugin.py" <<'PYEOF'
import re, sys
with open(sys.argv[1], "r", encoding="utf-8") as fh:
    text = fh.read()
m = re.search(r'^version\s*=\s*["\']([^"\']+)["\']', text, re.MULTILINE)
if not m:
    raise SystemExit("version not found in plugin.py")
print(m.group(1).strip())
PYEOF
)"
fi

echo "========================================================"
echo "  Building ${PACKAGE_NAME} v${VERSION} (all / Python 3.8-3.15)"
echo "========================================================"

WORK_DIR="$(mktemp -d)"
trap 'rm -rf "${WORK_DIR}"' EXIT

PKG_DIR="${WORK_DIR}/pkg"
mkdir -p "${PKG_DIR}/CONTROL" "${PKG_DIR}/DATA/${DEST_PLUGIN_PATH}" "${PKG_DIR}/DATA/${DEST_RENDERER_PATH}" "${OUTPUT_DIR}"

# Copy clean plugin files (exclude caches, legacy .so/.c, and metadata artifacts)
(
    cd "${SRC_PLUGIN_DIR}"
    tar \
        --exclude='__pycache__' \
        --exclude='*.pyc' \
        --exclude='*.pyo' \
        --exclude='*.so' \
        --exclude='*.c' \
        --exclude='.git*' \
        --exclude='*:Zone.Identifier' \
        --exclude='myinstaller.sh' \
        --exclude='update.json' \
        -cf - .
) | (
    cd "${PKG_DIR}/DATA/${DEST_PLUGIN_PATH}"
    tar -xf -
)

# Copy clean CSS renderer .py files
cp "${SRC_RENDERER_DIR}/"*.py "${PKG_DIR}/DATA/${DEST_RENDERER_PATH}/"

# Normalize file permissions inside DATA
find "${PKG_DIR}/DATA" -type d -exec chmod 755 {} +
find "${PKG_DIR}/DATA" -type f -exec chmod 644 {} +

# Generate CONTROL/control
cat > "${PKG_DIR}/CONTROL/control" <<EOF
Package: ${PACKAGE_NAME}
Version: ${VERSION}
Section: extra
Priority: optional
Maintainer: ${MAINTAINER}
Architecture: all
Description: Custom Channel Selection Universal Pure-Python Plugin for Enigma2 (Python 3.8-3.15)
Homepage: ${HOMEPAGE}
License: GPL-2.0
Depends: ${DEPENDS}
EOF

# Generate POSIX-compliant CONTROL/preinst (accepts Python 3.8 - 3.15+)
cat > "${PKG_DIR}/CONTROL/preinst" <<'EOF'
#!/bin/sh
if command -v python3 >/dev/null 2>&1; then
    PY_OK=$(python3 -c 'import sys; print(1 if sys.version_info[0] >= 3 else 0)' 2>/dev/null || echo 0)
    if [ "$PY_OK" != "1" ]; then
        echo "ERROR: CustomChannelSelection requires Python 3 (Python 3.8 - 3.15+)."
        exit 1
    fi
else
    echo "ERROR: Python 3 is required to install CustomChannelSelection."
    exit 1
fi
exit 0
EOF

# Generate POSIX-compliant CONTROL/postinst (clean stale caches & legacy .so files)
cat > "${PKG_DIR}/CONTROL/postinst" <<EOF
#!/bin/sh
PLUGIN_DIR="/${DEST_PLUGIN_PATH}"
RENDERER_DIR="/${DEST_RENDERER_PATH}"
if [ -d "\$PLUGIN_DIR" ]; then
    find "\$PLUGIN_DIR" -type d -name "__pycache__" -exec rm -rf {} + >/dev/null 2>&1 || true
    find "\$PLUGIN_DIR" -type f \( -name "*.pyc" -o -name "*.pyo" -o -name "*.so" \) -exec rm -f {} + >/dev/null 2>&1 || true
fi
rm -f "\$RENDERER_DIR"/Css*.pyc "\$RENDERER_DIR"/Css*.pyo "\$RENDERER_DIR"/Css*.so >/dev/null 2>&1 || true
rm -f "\$RENDERER_DIR"/__pycache__/Css*.pyc >/dev/null 2>&1 || true
echo "[CustomChannelSelection] Installation complete."
exit 0
EOF

# Generate POSIX-compliant CONTROL/postrm (remove only on uninstall, never on upgrade)
cat > "${PKG_DIR}/CONTROL/postrm" <<EOF
#!/bin/sh
if [ "\$1" = "remove" ] || [ -z "\$1" ]; then
    rm -rf "/${DEST_PLUGIN_PATH}" >/dev/null 2>&1 || true
    rm -f "/${DEST_RENDERER_PATH}"/Css* >/dev/null 2>&1 || true
    rm -f "/${DEST_RENDERER_PATH}"/__pycache__/Css*.pyc >/dev/null 2>&1 || true
fi
exit 0
EOF

chmod 755 "${PKG_DIR}/CONTROL/preinst" "${PKG_DIR}/CONTROL/postinst" "${PKG_DIR}/CONTROL/postrm"
chmod 644 "${PKG_DIR}/CONTROL/control"

# Build debian-binary, control.tar.gz, and data.tar.gz
printf '2.0\n' > "${PKG_DIR}/debian-binary"
tar --owner=0 --group=0 -czf "${PKG_DIR}/control.tar.gz" -C "${PKG_DIR}/CONTROL" .
tar --owner=0 --group=0 -czf "${PKG_DIR}/data.tar.gz" -C "${PKG_DIR}/DATA" .

VERSIONED_IPK="${OUTPUT_DIR}/${PACKAGE_NAME}_${VERSION}_all.ipk"
LATEST_IPK="${OUTPUT_DIR}/${PACKAGE_NAME}_all.ipk"

rm -f "${VERSIONED_IPK}" "${LATEST_IPK}"
(
    cd "${PKG_DIR}"
    ar -cr "${VERSIONED_IPK}" debian-binary control.tar.gz data.tar.gz
)
cp "${VERSIONED_IPK}" "${LATEST_IPK}"

# Generate SHA-256 checksums
(
    cd "${OUTPUT_DIR}"
    sha256sum "$(basename "${VERSIONED_IPK}")" "$(basename "${LATEST_IPK}")" > SHA256SUMS.txt
)

echo "[OK] Built: ${VERSIONED_IPK}"
echo "[OK] Alias: ${LATEST_IPK}"
cat "${OUTPUT_DIR}/SHA256SUMS.txt"
