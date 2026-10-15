"""Small widget kit: text wrapping, panels, buttons and a typewriter dialogue box."""
import pygame

from . import assets
from .settings import COLORS, TEXT_SPEED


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


def draw_text(surf, text, pos, size=26, color=None, kind="body", width=None,
              align="left", gap=4):
    """Draw (optionally wrapped) text. Returns the y just below the last line."""
    fnt = assets.font(size, kind)
    color = color or COLORS["text"]
    lines = wrap(text, fnt, width) if width else str(text).split("\n")
    x, y = pos
    for ln in lines:
        img = fnt.render(ln, True, color)
        rect = img.get_rect(midtop=(x, y)) if align == "center" else img.get_rect(topleft=(x, y))
        surf.blit(img, rect)
        y += fnt.get_linesize() + gap
    return y


def panel(surf, rect, color=None, alpha=235, radius=14, border=None):
    rect = pygame.Rect(rect)
    s = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(s, (*(color or COLORS["panel"]), alpha), s.get_rect(), border_radius=radius)
    if border:
        pygame.draw.rect(s, (*border, 255), s.get_rect(), 2, border_radius=radius)
    surf.blit(s, rect.topleft)


def dim_screen(surf, alpha=140):
    s = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    s.fill((0, 0, 0, alpha))
    surf.blit(s, (0, 0))


class Button:
    def __init__(self, rect, label, value=None, hotkey=None, size=26, sublabel=None):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.value = value
        self.hotkey = hotkey
        self.size = size
        self.sublabel = sublabel
        self.enabled = True
        self.selected = False
        self.visited = False  # used by reveal lists

    def hovered(self):
        return self.enabled and self.rect.collidepoint(pygame.mouse.get_pos())

    def handle(self, event):
        if not self.enabled:
            return False
        hit = (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
               and self.rect.collidepoint(event.pos))
        hit = hit or (event.type == pygame.KEYDOWN and self.hotkey is not None
                      and event.key == self.hotkey)
        if hit:
            assets.play("click")
        return hit

    def draw(self, surf):
        if not self.enabled:
            fill = COLORS["disabled"]
        elif self.selected:
            fill = COLORS["button_sel"]
        elif self.hovered():
            fill = COLORS["button_hover"]
        else:
            fill = COLORS["button"]
        pygame.draw.rect(surf, fill, self.rect, border_radius=10)
        border = COLORS["accent"] if self.selected else COLORS["button_border"]
        pygame.draw.rect(surf, border, self.rect, 2, border_radius=10)
        color = COLORS["muted"] if not self.enabled else COLORS["text"]
        fnt = assets.font(self.size)
        lines = wrap(self.label, fnt, self.rect.w - 50)
        total = len(lines) * fnt.get_linesize()
        if self.sublabel:
            total += assets.font(18).get_linesize()
        y = self.rect.centery - total // 2
        for ln in lines:
            img = fnt.render(ln, True, color)
            surf.blit(img, img.get_rect(midtop=(self.rect.centerx, y)))
            y += fnt.get_linesize()
        if self.sublabel:
            img = assets.font(18).render(self.sublabel, True, COLORS["muted"])
            surf.blit(img, img.get_rect(midtop=(self.rect.centerx, y)))
        if self.hotkey is not None:
            k = assets.font(18).render(pygame.key.name(self.hotkey).upper(), True, COLORS["muted"])
            surf.blit(k, (self.rect.x + 10, self.rect.y + 6))
        if self.visited:
            c = (self.rect.right - 22, self.rect.centery)
            pygame.draw.lines(surf, COLORS["good"], False,
                              [(c[0] - 7, c[1]), (c[0] - 2, c[1] + 6), (c[0] + 8, c[1] - 7)], 3)


class Dialogue:
    """Bottom-of-screen text box with a speaker tag and typewriter effect."""
    RECT = pygame.Rect(40, 512, 1200, 180)

    def __init__(self):
        self.set("", "")

    def set(self, speaker, text):
        self.speaker = speaker or ""
        self.text = str(text)
        self.lines = wrap(self.text, assets.font(28), self.RECT.w - 60)
        self.total = sum(len(l) for l in self.lines)
        self.shown = 0.0

    @property
    def done(self):
        return self.shown >= self.total

    def skip(self):
        self.shown = self.total

    def update(self, dt):
        self.shown = min(self.total, self.shown + dt * TEXT_SPEED)

    def draw(self, surf, show_hint=True):
        r = self.RECT
        panel(surf, r, border=COLORS["button_border"])
        if self.speaker:
            tag = assets.font(26).render(self.speaker, True, COLORS["card_text"])
            tr = pygame.Rect(r.x + 24, r.y - 20, tag.get_width() + 32, 40)
            pygame.draw.rect(surf, COLORS["accent"], tr, border_radius=10)
            surf.blit(tag, tag.get_rect(center=tr.center))
        fnt = assets.font(28)
        left = int(self.shown)
        y = r.y + 30
        for ln in self.lines:
            if left <= 0:
                break
            part = ln[:left]
            left -= len(ln)
            surf.blit(fnt.render(part, True, COLORS["text"]), (r.x + 30, y))
            y += fnt.get_linesize() + 4
        if self.done and show_hint:
            t = pygame.time.get_ticks() / 300
            off = int(3 * (1 + (t % 2 > 1)))
            x, y = r.right - 34, r.bottom - 26 + off
            pygame.draw.polygon(surf, COLORS["accent"], [(x, y - 8), (x + 14, y), (x, y + 8)])
