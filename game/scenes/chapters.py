import json

from .. import assets, ui
from ..settings import C, CONTENT_DIR, OUTPUT_DIR, W
from . import Scene


def chapters():
    out = []
    for p in sorted((CONTENT_DIR / "education").glob("level*.json")):
        d = json.loads(p.read_text())
        out.append((p.name, d))
    return out


def completed():
    path = OUTPUT_DIR / "education_log.jsonl"
    if not path.exists():
        return set()
    return {json.loads(l)["level"] for l in path.read_text().splitlines() if l.strip()}


class ChapterSelect(Scene):
    music = "school"

    def __init__(self, app):
        super().__init__(app)
        self.items = chapters()
        done = completed()
        btns = []
        for i, (fname, d) in enumerate(self.items):
            mark = "  [done]" if d["level_id"] in done else ""
            btns.append(ui.Button((120, 70 + i * 56, 400, 46), f"Chapter {i + 1}: {d['title']}{mark}",
                                  fname, ui.NUM_KEYS[i], sub=d.get("tagline")))
        btns.append(ui.Button((220, 70 + len(self.items) * 56, 200, 30), "Back", None))
        self.buttons = ui.Buttons(btns)

    def handle(self, e):
        b = self.buttons.handle(e)
        if ui.is_cancel(e) or (b and b.value is None):
            from .title import TitleScene
            self.app.switch(TitleScene(self.app))
        elif b:
            from .education import EducationScene
            self.app.switch(EducationScene(self.app, b.value))

    def draw(self, surf):
        surf.blit(assets.image("bg", "academy"), (0, 0))
        ui.dim(surf, 140)
        ui.text(surf, "THE ACADEMY", (W // 2, 24), 16, C["yellow"], "title", align="center")
        ui.text(surf, "Learn how data deals work, from both sides of the counter.", (W // 2, 44), 20, align="center")
        self.buttons.draw(surf)
