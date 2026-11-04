"""Global constants. Everything tunable for the prototype lives here."""
import sys
from pathlib import Path

if getattr(sys, "frozen", False):
    # Running as a packaged app (PyInstaller). Bundled, read-only files live in
    # sys._MEIPASS. Anything the player writes or adds (output/, assets_local/,
    # .cache/) goes somewhere writable that survives between runs:
    #   Windows: next to ConsentQuest.exe
    #   macOS:   ~/Documents/ConsentQuest (an .app must not write inside itself)
    ROOT = Path(sys._MEIPASS)
    if sys.platform == "darwin":
        APP_DIR = Path.home() / "Documents" / "ConsentQuest"
    else:
        APP_DIR = Path(sys.executable).resolve().parent
else:
    ROOT = APP_DIR = Path(__file__).resolve().parent.parent

CONTENT_DIR = ROOT / "content"
CONTRACT_DIR = ROOT / "contract"
ASSET_DIRS = [APP_DIR / "assets_local", ROOT / "assets"]  # first match wins; assets_local is git-ignored
OUTPUT_DIR = APP_DIR / "output"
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
