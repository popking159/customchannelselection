# CustomChannelSelection

A universal pure-Python Enigma2 channel selection plugin and companion CSS TMDB renderer suite — compatible with **Python 3.8 – 3.15+** across all Enigma2 receiver architectures (no `.so` binaries or cross-compilation toolchains required).

---

## Features

- **4 Channel List Layouts (+ Variants)**: `Simple` (Styles 1–4), `Vertical` (Styles 1–2), `Full Grid (5x4)`, and `Horizontal Carousel` — with live preview thumbnails inside Setup.
- **Auto FHD & WQHD Resolution Adaptation**: Automatically scales screens and coordinates for **1920x1080** and **2560x1440** (or manual override).
- **18 Companion CSS TMDB Renderers**: `CssBackdrop`, `CssPoster`, `CssLogo`, `CssInfoEvents`, `CssParental`, `CssCast`, `CssCastInfo`, `CssCompany`, `CssStar`, plus download threads and shared utilities.
- **Configurable Media Data Folder (`data_path`)**: Browse and select a custom base folder for `poster`, `backdrop`, `imovie`, `logo`, `cast`, and `company` metadata (blank = Auto) — all renderers and plugin screens respond dynamically.
- **InfoBar Poster & Backdrop Overlays**: Optional live overlays with configurable size, X/Y position, corner radius, and animation styles/speeds.
- **Built-in Companion Screens**: EPG Info (`EPGInfo`), Title Substitution (`Css_Substitute`), Image Browser (`CssImageBrowser`), 3D TV Keyboard (`CssTVKeyboard`), Audio Selection (`audioselection`), and Channel Info (`channelinfo`).
- **SubsSupportPro Integration**: Launches subtitle search directly using both local and TMDB-resolved titles.
- **Automatic TMDB Key Preservation**: The installer backs up and restores your existing `tmdb_key` across updates.

---

## Compatibility

| Requirement | Supported |
| :--- | :--- |
| **Package Architecture** | `all` (Universal pure Python) |
| **Receiver Architectures** | `aarch64`, `armv7ahf-neon`, `cortexa15hf-neon-vfpv4`, `mips32el`, and more |
| **Python Versions** | Python **3.8 – 3.15+** (CI-validated on **3.12, 3.13, 3.14, 3.15**) |
| **Supported Images** | OpenATV, OpenPLi, OpenBH, OpenViX, OpenSPA, Egami, PurE2, OpenDroid, DreamOS |
| **Package Managers** | `opkg` & `apt`/`dpkg` |

---

## Installation

### One-Liner Installer (Recommended — Always Fetches Latest Release)

Run via Telnet or SSH on your Enigma2 receiver:

```sh
wget -qO - https://raw.githubusercontent.com/popking159/customchannelselection/main/myinstaller.sh | /bin/sh
```

`myinstaller.sh` resolves the latest release from GitHub Releases, validates the downloaded IPK archive (`!<arch>`) before touching your existing install, backs up `tmdb_key`, cleans up any legacy compiled `.so` plugin/renderer files, installs the universal package, and restores `tmdb_key`.

### Direct Download (Latest Release)

- **Permanent Latest Release IPK:**
  [`enigma2-plugin-extensions-customchannelselection_all.ipk`](https://github.com/popking159/customchannelselection/releases/latest/download/enigma2-plugin-extensions-customchannelselection_all.ipk)
- **All Releases & Changelogs:**
  [GitHub Releases](https://github.com/popking159/customchannelselection/releases)

### Manual Installation

```sh
wget -O /tmp/enigma2-plugin-extensions-customchannelselection_all.ipk \
  https://github.com/popking159/customchannelselection/releases/latest/download/enigma2-plugin-extensions-customchannelselection_all.ipk
opkg install --force-reinstall --force-overwrite /tmp/enigma2-plugin-extensions-customchannelselection_all.ipk
rm -f /tmp/enigma2-plugin-extensions-customchannelselection_all.ipk
```

Restart Enigma2 (GUI) after installing.

---

## Repository Structure

```text
.
├── .github/workflows/release.yml   # CI/CD: validate (Py 3.12-3.15), build IPK, publish Release
├── scripts/build_ipk.sh            # Universal Architecture:all IPK builder (no toolchains)
├── usr/lib/enigma2/python/
│   ├── Components/Renderer/        # 18 pure-Python CSS TMDB renderers & helpers
│   └── Plugins/Extensions/CustomChannelSelection/
│       ├── *.py                    # Pure-Python plugin source modules
│       ├── keymap.xml              # Remote control key bindings
│       ├── icons/                  # UI icons
│       ├── images/                 # Setup layout preview thumbnails
│       ├── keyboard_3d/            # 3D virtual keyboard assets
│       ├── parental/               # FSK parental rating icons
│       └── stars/                  # Star rating pixmaps
├── myinstaller.sh                  # Receiver installer (pulls from latest GitHub Release)
├── update.json                     # Online release manifest
└── README.md
```

---

## Automated Releases (CI/CD Workflow)

Every push to `main` touching plugin sources, renderer sources, `scripts/build_ipk.sh`, `update.json`, `myinstaller.sh`, or `.github/workflows/release.yml` (as well as any `v*` tag or manual `workflow_dispatch`) triggers **Validate, Build IPK & Publish GitHub Release**:

1. Compiles every `.py` module under both `Plugins/Extensions/CustomChannelSelection` and `Components/Renderer` across Python **3.12, 3.13, 3.14, and 3.15** with `SyntaxWarning` treated as an error.
2. Runs AST checks for removed/deprecated Python 3.15 APIs (`removed_stdlib`, `codecs.open()`, `datetime.utcnow()`, jumps inside `finally`) and verifies `plugin.py` `version` matches `update.json["version"]`.
3. Validates POSIX shell syntax for `myinstaller.sh` and `scripts/build_ipk.sh`.
4. Builds the versioned IPK (`enigma2-plugin-extensions-customchannelselection_<VERSION>_all.ipk`), the stable alias (`enigma2-plugin-extensions-customchannelselection_all.ipk`), and `SHA256SUMS.txt`.
5. Verifies package integrity (required plugin files, 5 asset directories, 18 CSS renderer `.py` modules, zero `.so`/`.pyc`/`.pyo`/`.c`/`__pycache__`) and creates/updates GitHub Release `v<VERSION>` with full notes, compatibility table, checksums, and download links.

To build locally on Linux/WSL:

```bash
bash scripts/build_ipk.sh
```

---

## License

GPL-2.0 — Maintained by **MNASR** ([popking159](https://github.com/popking159/customchannelselection)).
