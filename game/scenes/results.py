import pygame

from .. import assets, ui, vocab
from ..settings import C, W
from . import Scene


def top_features(features, positive, k=4):
    """Most confident, strongest features in one direction (one per label)."""
    items = [(f, v) for f, v in features.items() if (v["weight"] > 0 if positive else v["weight"] < 0)]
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
    music = "report"

    def __init__(self, app, recorder, profile, again=None):
        super().__init__(app)
        self.recorder, self.profile, self.again = recorder, profile, again
        self.protect = top_features(profile["features"], positive=False)
        self.ok = top_features(profile["features"], positive=True)
        self.buttons = ui.Buttons([
            ui.Button((W // 2 - 210, 322, 200, 30), "Play again", "again", ui.NUM_KEYS[0]),
            ui.Button((W // 2 + 10, 322, 200, 30), "Main menu", "menu", ui.NUM_KEYS[1]),
        ], horizontal=True)

    def handle(self, e):
        b = self.buttons.handle(e)
        if not b:
            return
        if b.value == "again":
            if self.again:
                self.again()
            else:
                from .booth import start_shift
                start_shift(self.app)
        else:
            from .title import TitleScene
            self.app.switch(TitleScene(self.app))

    def draw(self, surf):
        surf.blit(assets.image("bg", "results"), (0, 0))
        ui.dim(surf, 190)
        ext = self.profile["ext"]
        a = ext.get("archetype")
        ui.text(surf, "YOUR PRIVACY PROFILE", (W // 2, 8), 8, C["grey"], "title", align="center")
        if a:
            ui.text(surf, a["name"].upper(), (W // 2, 24), 16, C["yellow"], "title", align="center")
        c = ext["outcome_counts"]
        ui.text(surf, f"{ext.get('observations_used', 0)} decisions   |   shared {c['selected']}   |   "
                      f"refused {c['rejected_all']}   |   not sure {c['unsure']}",
                (W // 2, 46), 20, align="center")
        self._column(surf, pygame.Rect(16, 72, 296, 168), "YOU PROTECT", self.protect, C["red"])
        self._column(surf, pygame.Rect(328, 72, 296, 168), "YOU'RE OK WITH", self.ok, C["green"])
        ui.text(surf, "A quick tally of this session. The real model trains on the saved observations.",
                (W // 2, 248), 16, C["grey"], align="center")
        ui.text(surf, f"Saved to output/{self.recorder.session_id}/", (W // 2, 266), 16, align="center")
        ui.text(surf, "observations.jsonl  +  profile.json", (W // 2, 282), 16, align="center")
        self.buttons.draw(surf)

    def _column(self, surf, r, title, rows, color):
        ui.box(surf, r, border=color)
        ui.text(surf, title, (r.x + 10, r.y + 8), 8, color, "title")
        y = r.y + 26
        if not rows:
            ui.text(surf, "Not enough answers yet.", (r.x + 10, y), 20, C["grey"])
        for label, v in rows:
            y = ui.text(surf, label, (r.x + 10, y), 20, width=r.w - 70)
            strength = abs(v["weight"]) * v.get("confidence", 1)
            pygame.draw.rect(surf, color, (r.right - 56, y - 14, max(4, int(46 * min(1, strength / 0.75))), 6))
            y += 6
