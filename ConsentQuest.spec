# PyInstaller build file for ConsentQuest.exe.
#
#   python -m PyInstaller --noconfirm ConsentQuest.spec    ->  dist/ConsentQuest.exe
#
# Or just run build_exe.bat. Content, contract, fonts and assets are bundled
# inside the .exe. output/, assets_local/ and .cache/ are created next to the
# .exe when it runs.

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
