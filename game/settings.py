"""Global constants. Everything tunable for the prototype lives here."""
import os
import sys
from pathlib import Path

if getattr(sys, "frozen", False):
    # Running as a PyInstaller build. Bundled, read-only files are unpacked to
    # sys._MEIPASS; anything the player writes or adds goes next to the .exe
    # (Windows) so it survives between runs. On macOS the app bundle can be
    # read-only (App Translocation), so it goes to Application Support.
    ROOT = Path(sys._MEIPASS)
    if sys.platform == "darwin":
        APP_DIR = Path.home() / "Library" / "Application Support" / "ConsentQuest"
    else:
        APP_DIR = Path(sys.executable).resolve().parent
else:
    ROOT = APP_DIR = Path(__file__).resolve().parent.parent

CONTENT_DIR = ROOT / "content"
CONTRACT_DIR = ROOT / "contract"
ASSET_DIRS = [APP_DIR / "assets_local", ROOT / "assets"]  # first match wins; assets_local is git-ignored
# CQ_OUTPUT_DIR and CQ_SUBJECT_ID let another program (the Privacy Layer
# desktop app) choose where the answers go and whose they are. main.py sets
# them from --output and --subject before the game modules load.
OUTPUT_DIR = Path(os.environ["CQ_OUTPUT_DIR"]) if os.environ.get("CQ_OUTPUT_DIR") else APP_DIR / "output"
SUBJECT_ID = os.environ.get("CQ_SUBJECT_ID") or None
CACHE_DIR = APP_DIR / ".cache"

# The game draws on a small canvas and scales it up with nearest-neighbour,
# so everything (including placeholders) comes out pixelated.
W, H = 640, 360
SCALE = 2
FPS = 60
TITLE = "Consent Quest (prototype)"

GAME_VERSION = "0.2.0"
SCHEMA_VERSION = "0.2.0"  # contract version the game writes

TEXT_SPEED = 40           # typewriter characters per second
MUSIC_VOLUME = 0.45
SFX_VOLUME = 0.7

# Undertale-like palette: black, white, one warm highlight.
C = {
    "bg": (0, 0, 0),
    "white": (255, 255, 255),
    "grey": (150, 150, 160),
    "dark": (40, 40, 52),
    "yellow": (255, 230, 70),
    "orange": (255, 150, 40),
    "red": (230, 60, 60),
    "green": (90, 220, 120),
    "blue": (90, 170, 255),
    "paper": (238, 226, 196),
    "paper_dark": (196, 180, 146),
    "ink": (40, 30, 30),
    "ink_soft": (110, 92, 80),
}
