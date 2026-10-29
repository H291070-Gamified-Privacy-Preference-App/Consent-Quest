"""Pixel UI kit: text, boxes, keyboard/mouse button groups and the dialogue box.

Controls everywhere: arrow keys / WASD move, Z / Enter / Space confirm,
X / Backspace cancel, number keys pick a button directly, mouse works too.
"""
import pygame

from . import assets, audio
from .settings import C, SCALE, TEXT_SPEED

CONFIRM = (pygame.K_z, pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER)
CANCEL = (pygame.K_x, pygame.K_BACKSPACE)
NUM_KEYS = [getattr(pygame, f"K_{i}") for i in range(1, 10)]


def mouse():
    x, y = pygame.mouse.get_pos()
    return x // SCALE, y // SCALE


def is_confirm(e):
    return (e.type == pygame.KEYDOWN and e.key in CONFIRM) or \
           (e.type == pygame.MOUSEBUTTONDOWN and e.button == 1)


def is_cancel(e):
    return e.type == pygame.KEYDOWN and e.key in CANCEL


def wrap(text, fnt, width):
    lines = []
    for para in str(text).split("\n"):
        cur = ""
        for word in para.split(" "):
            trial = word if not cur else f"{cur} {word}"
            if fnt.size(trial)[0] <= width:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = word
        lines.append(cur)
    return lines


def text(surf, s, pos, size=20, color=None, kind="body", width=None, align="left", gap=0):
    """Draw (optionally wrapped) text; returns the y just below it."""
    fnt = assets.font(size, kind)
    color = color or C["white"]
    x, y = pos
    for ln in (wrap(s, fnt, width) if width else str(s).split("\n")):
        img = fnt.render(ln, False, color)
        r = img.get_rect(midtop=(x, y)) if align == "center" else \
            img.get_rect(topright=(x, y)) if align == "right" else img.get_rect(topleft=(x, y))
        surf.blit(img, r)
        y += fnt.get_linesize() + gap
    return y


def box(surf, rect, fill=None, border=None, width=2):
    rect = pygame.Rect(rect)
    pygame.draw.rect(surf, fill or C["bg"], rect)
    pygame.draw.rect(surf, border or C["white"], rect, width)
    return rect


def paper(surf, rect):
    rect = pygame.Rect(rect)
    pygame.draw.rect(surf, C["paper"], rect)
    pygame.draw.rect(surf, C["paper_dark"], rect, 2)
    pygame.draw.line(surf, C["paper_dark"], (rect.right - 2, rect.y + 4), (rect.right - 2, rect.bottom - 2), 2)
    return rect


def dim(surf, alpha=150):
    s = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    s.fill((0, 0, 0, alpha))
    surf.blit(s, (0, 0))


def arrow(surf, x, y, color=None):
    pygame.draw.polygon(surf, color or C["yellow"], [(x, y - 4), (x + 5, y), (x, y + 4)])


class Button:
    def __init__(self, rect, label, value=None, hotkey=None, size=20, sub=None, color=None):
        self.rect = pygame.Rect(rect)
        self.label, self.value, self.hotkey = label, value, hotkey
        self.size, self.sub, self.color = size, sub, color
        self.enabled = True
        self.selected = False
        self.visited = False

    def draw(self, surf, focused=False):
        on = focused and self.enabled
        border = C["yellow"] if (on or self.selected) else (C["white"] if self.enabled else C["dark"])
        fill = (60, 50, 10) if self.selected else C["bg"]
        pygame.draw.rect(surf, fill, self.rect)
        pygame.draw.rect(surf, border, self.rect, 2)
        col = C["grey"] if not self.enabled else (C["yellow"] if on else (self.color or C["white"]))
        fnt = assets.font(self.size)
        lines = wrap(self.label, fnt, self.rect.w - 22)
        sub_h = assets.font(16).get_linesize() if self.sub else 0
        y = self.rect.centery - (len(lines) * fnt.get_linesize() + sub_h) // 2
        for ln in lines:
            img = fnt.render(ln, False, col)
            surf.blit(img, img.get_rect(midtop=(self.rect.centerx, y)))
            y += fnt.get_linesize()
        if self.sub:
            img = assets.font(16).render(self.sub, False, C["grey"])
            surf.blit(img, img.get_rect(midtop=(self.rect.centerx, y)))
        if self.hotkey in NUM_KEYS:
            surf.blit(assets.font(16).render(str(NUM_KEYS.index(self.hotkey) + 1), False, C["grey"]),
                      (self.rect.x + 4, self.rect.y + 1))
        if on:
            arrow(surf, self.rect.x + 4 if self.hotkey not in NUM_KEYS else self.rect.x - 8, self.rect.centery)
        if self.visited:
            cx, cy = self.rect.right - 12, self.rect.centery
            pygame.draw.lines(surf, C["green"], False, [(cx - 4, cy), (cx - 1, cy + 3), (cx + 5, cy - 4)], 2)


class Buttons:
    """A focusable group. handle() returns the activated Button or None."""

    def __init__(self, buttons=None, horizontal=False):
        self.items = buttons or []
        self.horizontal = horizontal
        self.focus = 0
        self._fix()

    def __iter__(self):
        return iter(self.items)

    def __len__(self):
        return len(self.items)

    def _fix(self):
        if self.items and not self.items[self.focus % len(self.items)].enabled:
            self.move(1, quiet=True)

    def move(self, d, quiet=False):
        n = len(self.items)
        for _ in range(n):
            self.focus = (self.focus + d) % n
            if self.items[self.focus].enabled:
                break
        if not quiet:
            audio.sfx("move")

    def handle(self, e):
        if not self.items:
            return None
        if e.type == pygame.MOUSEMOTION:
            for i, b in enumerate(self.items):
                if b.enabled and b.rect.collidepoint(e.pos) and i != self.focus:
                    self.focus = i
            return None
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i, b in enumerate(self.items):
                if b.enabled and b.rect.collidepoint(e.pos):
                    self.focus = i
                    return self._fire(b)
            return None
        if e.type != pygame.KEYDOWN:
            return None
        back = (pygame.K_LEFT, pygame.K_a) if self.horizontal else (pygame.K_UP, pygame.K_w)
        fwd = (pygame.K_RIGHT, pygame.K_d) if self.horizontal else (pygame.K_DOWN, pygame.K_s)
        if e.key in back:
            self.move(-1)
        elif e.key in fwd:
            self.move(1)
        elif e.key in CONFIRM:
            b = self.items[self.focus]
            return self._fire(b) if b.enabled else None
        else:
            for b in self.items:
                if b.enabled and b.hotkey is not None and e.key == b.hotkey:
                    self.focus = self.items.index(b)
                    return self._fire(b)
        return None

    def _fire(self, b):
        audio.sfx("select")
        return b

    def draw(self, surf):
        self._fix()
        for i, b in enumerate(self.items):
            b.draw(surf, i == self.focus)


class TextBox:
    """Undertale-style box: optional face on the left, '* ' text, typewriter,
    automatic paging when text is longer than three lines."""

    def __init__(self, rect=(8, 270, 624, 84)):
        self.rect = pygame.Rect(rect)
        self.set("", "")

    def set(self, speaker, s, face=None, voice=1.0, star=True):
        self.speaker, self.face, self.voice = speaker or "", face, voice
        fnt = assets.font(20)
        left = 64 if face else 12
        prefix = "* " if star else ""
        lines = wrap(prefix + str(s), fnt, self.rect.w - left - 16)
        self.pages = [lines[i:i + 3] for i in range(0, len(lines), 3)] or [[""]]
        self.page = 0
        self._start_page()

    def _start_page(self):
        self.lines = self.pages[self.page]
        self.total = sum(len(l) for l in self.lines)
        self.shown = 0.0
        self._last = 0

    @property
    def done(self):
        return self.shown >= self.total

    @property
    def finished(self):
        return self.done and self.page == len(self.pages) - 1

    def skip(self):
        self.shown = self.total

    def advance(self):
        """Confirm pressed: finish typing, or turn the page. Returns True when the whole text is read."""
        if not self.done:
            self.skip()
            return False
        if self.page < len(self.pages) - 1:
            self.page += 1
            self._start_page()
            return False
        return True

    def update(self, dt):
        if self.done:
            return
        self.shown = min(self.total, self.shown + dt * TEXT_SPEED)
        if int(self.shown) // 2 > self._last:
            self._last = int(self.shown) // 2
            audio.blip(self.voice)

    def draw(self, surf, hint=True):
        r = box(surf, self.rect)
        x = r.x + 12
        if self.face:
            surf.blit(assets.image("face", self.face), (r.x + 8, r.y + (r.h - 48) // 2))
            x = r.x + 64
        if self.speaker:
            tag = assets.font(16).render(self.speaker.upper(), False, C["yellow"])
            tr = pygame.Rect(r.x + 8, r.y - 9, tag.get_width() + 10, 14)
            box(surf, tr, border=C["yellow"], width=1)
            surf.blit(tag, (tr.x + 5, tr.y - 1))
        fnt = assets.font(20)
        left = int(self.shown)
        y = r.y + 8
        for ln in self.lines:
            if left <= 0:
                break
            surf.blit(fnt.render(ln[:left], False, C["white"]), (x, y))
            left -= len(ln)
            y += fnt.get_linesize()
        if self.done and hint and (pygame.time.get_ticks() // 400) % 2:
            arrow(surf, r.right - 14, r.bottom - 10)
