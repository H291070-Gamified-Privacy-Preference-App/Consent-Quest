import pygame

from .. import assets, ui
from ..settings import COLORS, OUTPUT_DIR, WIDTH
from . import Scene


class TitleScene(Scene):
    def __init__(self, app, message=None):
        super().__init__(app)
        self.message = message
        x, w = WIDTH // 2 - 260, 520
        self.buttons = [
            ui.Button((x, 320, w, 72), "Learn", "learn", pygame.K_1,
                      sublabel="Education mode - Level 1: The Free Flashlight"),
            ui.Button((x, 408, w, 72), "Play", "play", pygame.K_2,
                      sublabel="Preference game - builds your privacy profile"),
            ui.Button((x, 496, w, 56), "Quit", "quit", pygame.K_3),
        ]

    def handle(self, event):
        for b in self.buttons:
            if b.handle(event):
                if b.value == "learn":
                    from .education import EducationScene
                    self.app.switch(EducationScene(self.app, "level1.json"))
                elif b.value == "play":
                    from .extraction import ExtractionScene
                    self.app.switch(ExtractionScene(self.app))
                else:
                    self.app.quit()

    def draw(self, surf):
        surf.blit(assets.image("bg", "title"), (0, 0))
        ui.dim_screen(surf, 90)
        ui.draw_text(surf, "CONSENT QUEST", (WIDTH // 2, 120), 96, COLORS["accent"], "title", align="center")
        ui.draw_text(surf, "Learn what a data deal really is. Then find out where your own lines are.",
                     (WIDTH // 2, 220), 28, COLORS["text"], align="center")
        for b in self.buttons:
            b.draw(surf)
        if self.message:
            ui.draw_text(surf, self.message, (WIDTH // 2, 580), 24, COLORS["good"], align="center")
        ui.draw_text(surf, f"Prototype - output saved to {OUTPUT_DIR}", (WIDTH // 2, 680), 18,
                     COLORS["muted"], align="center")
