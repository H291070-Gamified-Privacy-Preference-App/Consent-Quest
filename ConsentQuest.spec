# PyInstaller build file.
#
#   python -m PyInstaller --noconfirm ConsentQuest.spec
#
#   Windows -> dist/ConsentQuest.exe   (one file; build_exe.bat runs this)
#   macOS   -> dist/ConsentQuest.app   (app bundle; build_mac.sh runs this)
#
# Content, contract, fonts and assets are bundled. Player files (output/,
# assets_local/, .cache/) live next to the .exe on Windows and in
# ~/Documents/ConsentQuest on macOS (see game/settings.py).
import re
import sys
from pathlib import Path

VERSION = re.search(r'GAME_VERSION = "([^"]+)"',
                    (Path(SPECPATH) / "game" / "settings.py").read_text()).group(1)

a = Analysis(
    ["main.py"],
    datas=[
        ("content", "content"),
        ("contract", "contract"),
        ("assets", "assets"),
    ],
    excludes=["tkinter", "unittest", "pydoc"],
)
pyz = PYZ(a.pure)

if sys.platform == "darwin":
    # macOS: a folder-style build wrapped in a .app bundle (one-file .apps are deprecated).
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="ConsentQuest",
              console=False, upx=False)
    coll = COLLECT(exe, a.binaries, a.datas, name="ConsentQuest", upx=False)
    app = BUNDLE(
        coll,
        name="ConsentQuest.app",
        icon=None,  # set to "assets/icon.icns" once there is an icon
        bundle_identifier="sg.edu.nus.consentquest",
        version=VERSION,
        info_plist={"NSHighResolutionCapable": True, "CFBundleShortVersionString": VERSION},
    )
else:
    # Windows (and Linux): a single self-contained file.
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.datas,
        name="ConsentQuest",
        console=False,  # no terminal window behind the game
        upx=False,
        icon=None,      # set to "assets/icon.ico" once there is an icon
    )
