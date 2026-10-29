# PyInstaller build file for the game.
#
#   python -m PyInstaller --noconfirm ConsentQuest.spec
#     Windows ->  dist/ConsentQuest.exe        (one file)
#     macOS   ->  dist/ConsentQuest.app        (an app bundle)
#
# Or just run build_exe.bat on Windows. Content, contract, fonts and assets are
# bundled inside. When it runs, the game writes output/ and .cache/ next to the
# .exe on Windows, and in ~/Library/Application Support/ConsentQuest on macOS
# (an app bundle may be read-only). --output chooses another folder.
import sys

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
    # A one-file binary inside an app bundle is deprecated, so the bundle holds
    # a folder build.
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name="ConsentQuest",
        console=False,
        upx=False,
    )
    coll = COLLECT(exe, a.binaries, a.datas, name="ConsentQuest", upx=False)
    app = BUNDLE(
        coll,
        name="ConsentQuest.app",
        bundle_identifier="org.h291070.consentquest",
        info_plist={"NSHighResolutionCapable": True, "CFBundleShortVersionString": "0.2.0"},
    )
else:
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
