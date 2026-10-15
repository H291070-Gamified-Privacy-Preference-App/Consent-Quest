import pygame

from .. import assets, ui, vocab
from ..settings import COLORS, WIDTH
from . import Scene


def _top(features, positive, k=4):
    """Leaf-most, most confident features in one direction."""
    items = [(f, v) for f, v in features.items()
             if (v["weight"] > 0 if positive else v["weight"] < 0)]
    items.sort(key=lambda fv: -abs(fv[1]["weight"]) * fv[1].get("confidence", 0))
    seen, out = set(), []
    for f, v in items:
        label = vocab.feature_label(f)
        if label not in seen:
            seen.add(label)
            out.append((label, v))
        if len(out) == k:
            break
    return out


class ResultsScene(Scene):
    def __init__(self, app, recorder, profile):
        super().__init__(app)
        self.recorder = recorder
        self.profile = profile
        self.protect = _top(profile["features"], positive=False)
        self.ok = _top(profile["features"], positive=True)
        self.buttons = [
            ui.Button((WIDTH // 2 - 320, 640, 300, 56), "Play again", "again", pygame.K_1),
            ui.Button((WIDTH // 2 + 20, 640, 300, 56), "Main menu", "menu", pygame.K_2),
        ]

    def handle(self, e):
        for b in self.buttons:
            if b.handle(e):
                if b.value == "again":
                    from .extraction import ExtractionScene
                    self.app.switch(ExtractionScene(self.app))
                else:
                    from .title import TitleScene
                    self.app.switch(TitleScene(self.app))

    def draw(self, surf):
        surf.blit(assets.image("bg", "bazaar"), (0, 0))
        ui.dim_screen(surf, 170)
        a = self.profile["ext"].get("archetype", {})
        ui.draw_text(surf, "Your privacy profile", (WIDTH // 2, 24), 30, COLORS["muted"], align="center")
        ui.draw_text(surf, a.get("name", ""), (WIDTH // 2, 60), 54, COLORS["accent"], "title", align="center")
        counts = self.profile["ext"]["outcome_counts"]
        ui.draw_text(surf, f"{self.profile['trained_on']['observation_count']} deals answered   |   "
                           f"took a deal {counts['selected']}   |   neither / declined {counts['rejected_all']}   |   "
                           f"not sure {counts['unsure']}",
                     (WIDTH // 2, 122), 22, COLORS["text"], align="center")
        self._column(surf, pygame.Rect(60, 165, 560, 330), "You tend to protect", self.protect, (240, 130, 120))
        self._column(surf, pygame.Rect(660, 165, 560, 330), "You're usually OK with", self.ok, COLORS["good"])
        ui.draw_text(surf, "This is a quick tally of this session. The full preference model is trained from the saved observations.",
                     (WIDTH // 2, 510), 20, COLORS["muted"], align="center")
        ui.draw_text(surf, f"Saved: {self.recorder.obs_path}", (WIDTH // 2, 548), 20, COLORS["text"], align="center")
        ui.draw_text(surf, f"       {self.recorder.profile_path}", (WIDTH // 2, 574), 20, COLORS["text"], align="center")
        for b in self.buttons:
            b.draw(surf)

    def _column(self, surf, r, title, rows, color):
        ui.panel(surf, r, border=color)
        ui.draw_text(surf, title, (r.x + 24, r.y + 18), 30, color, "title")
        y = r.y + 70
        if not rows:
            ui.draw_text(surf, "Not enough answers yet.", (r.x + 24, y), 24, COLORS["muted"])
        for label, v in rows:
            y = ui.draw_text(surf, label, (r.x + 24, y), 24, width=r.w - 140)
            strength = abs(v["weight"]) * v.get("confidence", 1)  # long bar = strong and well-evidenced
            bar = pygame.Rect(r.right - 110, y - 22, max(6, int(86 * strength / 0.75)), 10)
            pygame.draw.rect(surf, color, bar, border_radius=4)
            y += 12
