"""Global constants. Everything tunable for the prototype lives here."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIR = ROOT / "content"
ASSET_DIR = ROOT / "assets"
OUTPUT_DIR = ROOT / "output"
CONTRACT_DIR = ROOT / "contract"

WIDTH, HEIGHT = 1280, 720
FPS = 60
TITLE = "Consent Quest (prototype)"

GAME_VERSION = "0.1.0"
SCHEMA_VERSION = "0.1.0"  # contract version the game writes

# Extraction mode
MAIN_ROUNDS = 12          # pairwise rounds after the sorting quiz
TEXT_SPEED = 55           # typewriter characters per second
ANSWER_PAUSE = 0.35       # seconds between answering and the next round

COLORS = {
    "bg": (18, 22, 38),
    "panel": (28, 34, 58),
    "panel_light": (44, 52, 84),
    "text": (232, 236, 245),
    "muted": (150, 160, 185),
    "accent": (255, 196, 87),
    "accent2": (110, 200, 255),
    "button": (52, 62, 98),
    "button_hover": (74, 88, 138),
    "button_sel": (110, 92, 48),
    "button_border": (120, 135, 190),
    "disabled": (40, 44, 60),
    "card": (242, 238, 228),
    "card_text": (32, 34, 44),
    "card_muted": (100, 100, 115),
    "good": (120, 210, 150),
}
