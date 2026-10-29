"""End-of-shift gate log (and the first-read archetype after day 1)."""

from .. import assets, ui
from ..settings import C, W
from ..shift import STAMP_WORD
from . import Scene


class GateLogScene(Scene):
    music = "report"

    def __init__(self, app, run):
        super().__init__(app)
        self.run = run
        day = run.day + 1
        self.rows = []
        for ob in run.recorder.observations:
            ext = ob["scenario"].get("ext", {})
            if ext.get("phase") == "day" and ext.get("day") == day:
                rid = ob["scenario"]["setting"]["narrative_id"]
                req = run.requests[rid]
                label = ""
                if ext["stamp"] == "limit":
                    lim = ob["response"]["choice"].removeprefix("limit_")
                    label = next(l["label"] for l in req["limits"] if l["id"] == lim)
                self.rows.append((run.apps[req["app"]]["name"], STAMP_WORD[ext["stamp"]], label))
        self.arch = run.end_day_one() if day == 1 else None
        self.page = 0
        self.buttons = ui.Buttons([ui.Button((W // 2 - 110, 318, 220, 32), "Continue", "go")])

    def handle(self, e):
        if self.buttons.handle(e):
            if self.arch and self.page == 0:
                self.page = 1
                return
            from .town import TownScene
            self.app.switch(TownScene(self.app, self.run))

    def draw(self, surf):
        surf.blit(assets.image("bg", "booth"), (0, 0))
        ui.dim(surf, 170)
        if self.page == 0:
            r = ui.paper(surf, (100, 16, 440, 292))
            ui.text(surf, f"GATE LOG - {self.run.today['name'].upper()}", (r.centerx, r.y + 10), 8, C["ink"], "title", align="center")
            y = r.y + 30
            for name, word, label in self.rows:
                ui.text(surf, name, (r.x + 16, y), 20, C["ink"])
                ui.text(surf, word, (r.x + 150, y), 20, (150, 40, 60))
                y = ui.text(surf, label, (r.x + 240, y + 2), 16, C["ink_soft"], width=r.w - 256) if label else y + 20
                y += 4
            ui.text(surf, "No score, no pay docked: every stamp is a fair answer.", (r.centerx, r.bottom - 22), 16,
                    C["ink_soft"], align="center")
        else:
            a = self.arch
            r = ui.box(surf, (80, 30, 480, 270), border=C["yellow"])
            surf.blit(assets.image("icon", f"arch_{a['id']}", (64, 64)), (r.centerx - 32, r.y + 16))
            ui.text(surf, "First read on you:", (r.centerx, r.y + 88), 20, C["grey"], align="center")
            ui.text(surf, a["name"].upper(), (r.centerx, r.y + 112), 16, C["yellow"], "title", align="center")
            ui.text(surf, a["description"], (r.x + 24, r.y + 146), 20, width=r.w - 48)
            ui.text(surf, "Two more shifts will sharpen this picture.", (r.centerx, r.bottom - 28), 16, C["grey"], align="center")
        self.buttons.draw(surf)
