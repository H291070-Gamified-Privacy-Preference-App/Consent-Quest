"""Asset loading with automatic placeholders.

Drop a PNG at assets/<folder>/<name>.png and it replaces the placeholder,
no code change needed. Every placeholder that gets drawn is listed in
output/missing_assets.txt when the game closes, with the expected path and size.
"""
import hashlib

import pygame

from .settings import ASSET_DIR, OUTPUT_DIR

KINDS = {
    #  kind        folder         default size
    "bg":       ("backgrounds", (1280, 720)),
    "portrait": ("portraits",   (360, 480)),
    "icon":     ("icons",       (48, 48)),
}
FONT_FILES = {"body": "fonts/body.ttf", "title": "fonts/title.ttf"}

_cache = {}
_missing = {}
_sounds = {}
_mixer_ok = False


def init_audio():
    global _mixer_ok
    try:
        pygame.mixer.init()
        _mixer_ok = True
    except pygame.error:
        _mixer_ok = False


def font(size, kind="body"):
    key = ("font", kind, size)
    if key not in _cache:
        path = ASSET_DIR / FONT_FILES[kind]
        if not path.exists():
            _missing[f"assets/{FONT_FILES[kind]}"] = "any .ttf (falls back to pygame default)"
        _cache[key] = pygame.font.Font(str(path) if path.exists() else None, size)
    return _cache[key]


def play(name):
    """Play assets/sfx/<name>.wav if it exists; silently skip otherwise."""
    if not _mixer_ok:
        return
    if name not in _sounds:
        path = ASSET_DIR / "sfx" / f"{name}.wav"
        _sounds[name] = pygame.mixer.Sound(str(path)) if path.exists() else None
        if not path.exists():
            _missing[f"assets/sfx/{name}.wav"] = "short sound effect"
    if _sounds[name]:
        _sounds[name].play()


def image(kind, name, size=None):
    folder, default = KINDS[kind]
    size = tuple(size) if size else default
    key = (kind, name, size)
    if key in _cache:
        return _cache[key]
    path = ASSET_DIR / folder / f"{name}.png"
    if path.exists():
        img = pygame.image.load(str(path)).convert_alpha()
        if img.get_size() != size:
            img = pygame.transform.smoothscale(img, size)
    else:
        _missing[f"assets/{folder}/{name}.png"] = f"{default[0]}x{default[1]} PNG"
        img = _placeholder(kind, name, size)
    _cache[key] = img
    return img


def _color_for(name):
    h = hashlib.md5(name.encode()).digest()
    return (70 + h[0] % 120, 70 + h[1] % 120, 70 + h[2] % 120)


def _placeholder(kind, name, size):
    w, h = size
    c = _color_for(name)
    if kind == "bg":
        surf = pygame.Surface(size)
        for y in range(h):  # vertical gradient, dark at the top
            t = y / h
            surf.fill(tuple(int(v * (0.25 + 0.45 * t)) for v in c), (0, y, w, 1))
        # suggestive skyline so scenes feel different from each other
        seed = hashlib.md5(name.encode()).digest()
        x = 0
        i = 0
        while x < w:
            bw = 60 + seed[i % 16] % 90
            bh = 120 + seed[(i + 5) % 16] * 1.2
            pygame.draw.rect(surf, tuple(int(v * 0.35) for v in c), (x, h - bh, bw - 6, bh))
            x += bw
            i += 1
        lbl = font(20).render(f"BACKGROUND: {name}", True, (255, 255, 255))
        lbl.set_alpha(110)
        surf.blit(lbl, (16, h - 30))
        return surf
    surf = pygame.Surface(size, pygame.SRCALPHA)
    if kind == "portrait":
        body = pygame.Rect(int(w * 0.18), int(h * 0.48), int(w * 0.64), int(h * 0.52))
        pygame.draw.rect(surf, c, body, border_top_left_radius=w // 3, border_top_right_radius=w // 3)
        pygame.draw.circle(surf, tuple(min(255, v + 40) for v in c), (w // 2, int(h * 0.32)), int(w * 0.2))
        tag = font(max(16, w // 12)).render(name.upper(), True, (255, 255, 255))
        surf.blit(tag, tag.get_rect(midbottom=(w // 2, h - 10)))
        return surf
    # icon
    pygame.draw.rect(surf, c, surf.get_rect(), border_radius=max(4, w // 5))
    short = name.split("_", 1)[-1][:2].upper()  # dim_data -> DA, arch_open_book -> OP
    t = font(max(12, h // 2)).render(short, True, (255, 255, 255))
    surf.blit(t, t.get_rect(center=(w // 2, h // 2)))
    return surf


def write_missing_report():
    if not _missing:
        return None
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / "missing_assets.txt"
    lines = ["Placeholders drawn this run. Add a file at the path to replace it.", ""]
    lines += [f"{p:45s} {spec}" for p, spec in sorted(_missing.items())]
    path.write_text("\n".join(lines) + "\n")
    return path
