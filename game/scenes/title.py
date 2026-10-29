from .. import assets, ui
from ..settings import C, W
from . import Scene


class TitleScene(Scene):
    music = "title"

    def __init__(self, app, message=None):
        super().__init__(app)
        self.message = message
        x, w = W // 2 - 130, 260
        items = [
            ("Tutorial", "tutorial", "Ten questions that set up your profile"),
            ("Learn", "learn", "Education: three story chapters"),
            ("Work a shift", "shift", "Play: guard your data gate"),
            ("Calibrate", "calibrate", "Preview: quick-fire questions"),
            ("Quit", "quit", None),
        ]
        self.buttons = ui.Buttons([
            ui.Button((x, 116 + i * 42, w, 38), label, value, ui.NUM_KEYS[i], sub=sub)
            for i, (label, value, sub) in enumerate(items)])

    def handle(self, e):
        b = self.buttons.handle(e)
        if not b:
            return
        if b.value == "tutorial":
            from ..providers import make_provider
            from .calibrate import CalibrateScene
            self.app.switch(CalibrateScene(self.app, make_provider("tutorial")))
        elif b.value == "learn":
            from .chapters import ChapterSelect
            self.app.switch(ChapterSelect(self.app))
        elif b.value == "shift":
            from .booth import start_shift
            start_shift(self.app)
        elif b.value == "calibrate":
            from .calibrate import CalibrateScene
            self.app.switch(CalibrateScene(self.app))
        else:
            self.app.quit()

    def draw(self, surf):
        surf.blit(assets.image("bg", "title"), (0, 0))
        ui.dim(surf, 120)
        ui.text(surf, "CONSENT QUEST", (W // 2 + 2, 52), 24, C["dark"], "title", align="center")
        ui.text(surf, "CONSENT QUEST", (W // 2, 50), 24, C["yellow"], "title", align="center")
        ui.text(surf, "Know the deal. Guard the gate. Find your lines.", (W // 2, 96), 20, align="center")
        self.buttons.draw(surf)
        if self.message:
            ui.text(surf, self.message, (W // 2, 334), 16, C["green"], align="center")
        else:
            ui.text(surf, "Arrows + Z to choose   X back   M mute", (W // 2, 340), 16, C["grey"], align="center")
