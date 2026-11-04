"""Images and fonts, with pixel-art placeholders.

Lookup order for every file: assets_local/ then assets/. assets_local/ is
git-ignored, so you can drop in art you are not allowed to publish and it is
used on your machine only.

Image kinds (sizes are canvas pixels; the window shows them at 2x):
  bg      backgrounds/<name>.png   640x360
  sprite  sprites/<name>.png       96x96   characters standing in a scene
  face    faces/<name>.png         48x48   portrait inside the text box
  icon    icons/<name>.png         16x16
Every placeholder actually drawn is listed in output/missing_assets.txt.
"""
import hashlib

import pygame

from .settings import ASSET_DIRS, C, OUTPUT_DIR

KINDS = {
    "bg": ("backgrounds", (640, 360)),
    "sprite": ("sprites", (96, 96)),
    "face": ("faces", (48, 48)),
    "icon": ("icons", (16, 16)),
}
FONT_FILES = {"body": "fonts/body.ttf", "title": "fonts/title.ttf"}

_cache = {}
missing = {}


def find(rel):
    for d in ASSET_DIRS:
        p = d / rel
        if p.exists():
            return p
    return None


def font(size, kind="body"):
    key = ("font", kind, size)
    if key not in _cache:
        path = find(FONT_FILES[kind])
        if not path:
            missing[f"assets/{FONT_FILES[kind]}"] = "pixel .ttf"
        _cache[key] = pygame.font.Font(str(path) if path else None, size)
    return _cache[key]


def image(kind, name, size=None):
    folder, default = KINDS[kind]
    size = tuple(size or default)
    key = (kind, name, size)
    if key in _cache:
        return _cache[key]
    path = find(f"{folder}/{name}.png")
    if path:
        img = pygame.image.load(str(path)).convert_alpha()
        if img.get_size() != size:
            img = pygame.transform.scale(img, size)  # nearest-neighbour keeps pixel art crisp
    else:
        missing[f"assets/{folder}/{name}.png"] = f"{default[0]}x{default[1]} PNG"
        img = _placeholder(kind, name, size)
    _cache[key] = img
    return img


def _seed(name):
    return hashlib.md5(name.encode()).digest()


def _col(name, lo=70, span=140):
    h = _seed(name)
    return (lo + h[0] % span, lo + h[1] % span, lo + h[2] % span)


def _shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def _placeholder(kind, name, size):
    w, h = size
    c = _col(name)
    if kind == "bg":
        return _bg(name, size, c)
    surf = pygame.Surface(size, pygame.SRCALPHA)
    if kind in ("sprite", "face"):
        # chunky blob creature drawn on a coarse grid so it reads as pixel art
        g = max(2, w // 24)
        body = pygame.Rect(w // 5, h // 3, w * 3 // 5, h * 2 // 3)
        pygame.draw.rect(surf, c, body, border_radius=g * 3)
        pygame.draw.rect(surf, _shade(c, 0.6), body, g, border_radius=g * 3)
        s = _seed(name)
        ey = body.y + body.h // 3
        for ex in (body.x + body.w // 3, body.x + body.w * 2 // 3):
            pygame.draw.rect(surf, C["white"], (ex - g * 2, ey - g * 2, g * 3, g * 4))
            pygame.draw.rect(surf, C["bg"], (ex - g + (s[3] % 2) * g, ey - g, g * 2, g * 2))
        mouth = s[4] % 3
        my = body.y + body.h * 2 // 3
        if mouth == 0:
            pygame.draw.rect(surf, C["bg"], (body.centerx - g * 3, my, g * 6, g))
        elif mouth == 1:
            pygame.draw.rect(surf, C["bg"], (body.centerx - g * 2, my, g * 4, g * 2))
        else:
            for i in range(3):
                pygame.draw.rect(surf, C["bg"], (body.centerx - g * 3 + i * g * 2, my + (i % 2) * g, g * 2, g))
        if kind == "sprite":  # feature on top: antenna, ears or a hat
            t = s[5] % 3
            if t == 0:
                pygame.draw.rect(surf, _shade(c, 0.6), (body.centerx - g // 2, body.y - g * 5, g, g * 5))
                pygame.draw.rect(surf, C["yellow"], (body.centerx - g, body.y - g * 6, g * 2, g * 2))
            elif t == 1:
                for ex in (body.x + g * 2, body.right - g * 4):
                    pygame.draw.rect(surf, c, (ex, body.y - g * 3, g * 2, g * 4))
            else:
                pygame.draw.rect(surf, _shade(c, 0.45), (body.x + g, body.y - g * 3, body.w - g * 2, g * 3))
            lbl = font(16).render(name.upper()[:10], False, C["white"])
            surf.blit(lbl, lbl.get_rect(midbottom=(w // 2, h)))
        return surf
    # icon
    pygame.draw.rect(surf, c, surf.get_rect())
    pygame.draw.rect(surf, _shade(c, 0.55), surf.get_rect(), 1)
    t = font(max(10, h - 2)).render(name.split("_", 1)[-1][:1].upper(), False, C["white"])
    surf.blit(t, t.get_rect(center=(w // 2, h // 2 + 1)))
    return surf


def _bg(name, size, c):
    w, h = size
    surf = pygame.Surface(size)
    bands = 6  # dithered-looking stepped gradient instead of a smooth one
    for i in range(bands):
        surf.fill(_shade(c, 0.12 + 0.07 * i), (0, h * i // bands, w, h // bands + 1))
    s = _seed(name)
    x, i = 0, 0
    while x < w:  # stepped skyline
        bw = 24 + s[i % 16] % 40
        bh = 40 + s[(i + 5) % 16] % 90
        pygame.draw.rect(surf, _shade(c, 0.3), (x, h - bh, bw - 4, bh))
        for wy in range(h - bh + 6, h - 6, 10):
            for wx in range(x + 4, x + bw - 8, 8):
                if s[(wx + wy) % 16] % 3 == 0:
                    surf.fill(_shade(C["yellow"], 0.55), (wx, wy, 3, 4))
        x += bw
        i += 1
    lbl = font(16).render(f"BG: {name}", False, C["grey"])
    surf.blit(lbl, (4, h - 16))
    return surf


def write_missing_report():
    from . import audio
    allm = {**missing, **audio.missing}
    if not allm:
        return None
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / "missing_assets.txt"
    lines = ["Placeholders used this run. Put a file at the path (or the same path under",
             "assets_local/ to keep it out of git) to replace it.", ""]
    lines += [f"{p:40s} {spec}" for p, spec in sorted(allm.items())]
    path.write_text("\n".join(lines) + "\n")
    return path
