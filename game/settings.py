"""Global constants. Everything tunable for the prototype lives here."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIR = ROOT / "content"
ASSET_DIRS = [ROOT / "assets_local", ROOT / "assets"]  # first match wins; assets_local is git-ignored
OUTPUT_DIR = ROOT / "output"
CONTRACT_DIR = ROOT / "contract"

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
