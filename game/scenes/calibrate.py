"""Calibrate (preview of Mode 3), and the Tutorial.

Mode 3 will ask about whatever the model is still unsure of, with scenarios
generated on demand from a scenario_request. Until then this preview runs
the same two-offer format from a hand-written bank (or --provider generated),
so the ScenarioProvider path stays exercised and testable.

The Tutorial uses the same screen with the model's 10 fixed questions
(TutorialProvider): two yes-or-no questions (format single: Accept, Decline,
Not sure) and eight two-deal questions. The deal order is still shuffled and
logged, so neither deal is always on the left. With exit_when_done (the
--tutorial flag, used by the Privacy Layer desktop app) the game closes after
the last answer, so the app can read the answers.
"""
import random

import pygame

from .. import assets, audio, ui, vocab
from ..providers import make_provider
from ..records import SessionRecorder
from ..settings import C, W
from . import Scene

ROUNDS = 8


DONE_SECONDS = 2.5  # how long the "answers saved" screen stays before closing


class CalibrateScene(Scene):
    music = "school"

    def __init__(self, app, provider=None, exit_when_done=False):
        super().__init__(app)
        args = app.args
        self.rng = random.Random(args.seed)
        self.provider = provider or make_provider(args.provider, args.rounds or ROUNDS, args.seed)
        self.tutorial = self.provider.name == "tutorial"
        self.recorder = SessionRecorder("tut" if self.tutorial else "cal")
        self.title = getattr(self.provider, "title", "CALIBRATE (PREVIEW)")
        self.total = len(self.provider) if self.tutorial else min(args.rounds or ROUNDS, len(self.provider))
        self.exit_when_done = exit_when_done
        self.n = 0
        self.pause = 0
        self.done = None  # seconds left on the closing screen
        self.intro = list(getattr(self.provider, "intro_lines", []))
        if self.intro:
            self.buttons = ui.Buttons([ui.Button((W // 2 - 80, 300, 160, 36), "Start", "start", ui.NUM_KEYS[0])])
        else:
            self._next()

    def _next(self):
        scn = self.provider.next_scenario(self.recorder.observations) if self.n < self.total else None
        if not scn:
            mode = "tutorial" if self.tutorial else "calibrate_preview"
            profile = self.recorder.write_profile({"mode": mode, "provider": self.provider.name})
            if self.exit_when_done:
                self.done = DONE_SECONDS
                return
            from .results import ResultsScene
            again = (lambda: self.app.switch(CalibrateScene(self.app, make_provider("tutorial")))) \
                if self.tutorial else (lambda: self.app.switch(CalibrateScene(self.app)))
            self.app.switch(ResultsScene(self.app, self.recorder, profile, again=again))
            return
        self.cur = scn
        for a in scn["alternatives"]:
            a.setdefault("origin", "option")
        order = [a["id"] for a in scn["alternatives"]]
        self.rng.shuffle(order)
        self.order = order
        by = {a["id"]: a for a in scn["alternatives"]}
        self.shown = [by[i] for i in order]
        alts = scn["alternatives"]
        self.diff = {d for d in vocab.SLIP_ORDER if len({a.get(d, "exact" if d == "precision" else None) for a in alts}) > 1}
        if len(alts) == 1:  # a yes-or-no question
            opts = [("Accept", ("selected", order[0])), ("Decline", ("rejected_all", None)),
                    ("Not sure", ("unsure", None))]
            width, step, x0 = 190, 206, 16
        else:
            opts = [("Deal A", ("selected", order[0])), ("Deal B", ("selected", order[1])),
                    ("Neither", ("rejected_all", None)), ("Not sure", ("unsure", None))]
            width, step, x0 = 146, 154, 16
        self.buttons = ui.Buttons([ui.Button((x0 + i * step, 312, width, 36), t, v, ui.NUM_KEYS[i])
                                   for i, (t, v) in enumerate(opts)], horizontal=True)
        self.t0 = pygame.time.get_ticks()

    def handle(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            from .title import TitleScene
            self.app.switch(TitleScene(self.app, "Stopped. Answers so far are saved."))
            return
        if self.pause > 0 or self.done is not None:
            return
        b = self.buttons.handle(e)
        if b and b.value == "start":
            self.intro = []
            self._next()
            return
        if b:
            outcome, choice = b.value
            self.recorder.record(self.cur, outcome, choice, pygame.time.get_ticks() - self.t0,
                                 elicitation="direct",
                                 scenario_ext={"phase": "tutorial" if self.tutorial else "calibrate_preview",
                                               "display_order": self.order,
                                               "provider": self.provider.name})
            audio.sfx("stamp")
            b.selected = True
            self.pause = 0.3
            self.n += 1

    def update(self, dt):
        if self.done is not None:
            self.done -= dt
            if self.done <= 0:
                self.app.quit()
            return
        if self.pause > 0:
            self.pause -= dt
            if self.pause <= 0:
                self._next()

    def draw(self, surf):
        if self.intro or self.done is not None:
            self._draw_message(surf)
            return
        surf.blit(assets.image("bg", self.cur.get("background", "bazaar")), (0, 0))
        ui.dim(surf, 120)
        ui.text(surf, f"{self.title}  {self.n + 1}/{self.total}", (8, 2), 20, C["yellow"])
        req = self.cur.get("requester", {})
        r = ui.box(surf, (8, 24, 624, 58))
        surf.blit(assets.image("face", req.get("portrait", "stall")), (r.x + 5, r.y + 5))
        ui.text(surf, req.get("name", ""), (r.x + 60, r.y + 4), 20, C["yellow"])
        ui.text(surf, self.cur.get("intro", ""), (r.x + 60, r.y + 20), 20, width=r.w - 70)
        if len(self.shown) == 1:
            self._card(surf, self.shown[0], (W - 308) // 2, "THE DEAL")
        else:
            for i, alt in enumerate(self.shown):
                self._card(surf, alt, 8 + i * 316, "DEAL " + "AB"[i])
        self.buttons.draw(surf)

    def _draw_message(self, surf):
        surf.blit(assets.image("bg", "title"), (0, 0))
        ui.dim(surf, 160)
        ui.text(surf, self.title, (W // 2, 40), 24, C["yellow"], "title", align="center")
        if self.done is not None:
            lines = ["Thanks! Your answers are saved.",
                     "Closing the game so your profile can update..."]
        else:
            lines = [line for _, line in self.intro]
        y = 110
        for line in lines:
            y = ui.text(surf, line, (W // 2 - 260, y), 20, width=520) + 12
        if self.done is None:
            self.buttons.draw(surf)

    def _card(self, surf, alt, x, title):
        r = ui.paper(surf, (x, 90, 308, 214))
        ui.text(surf, title, (r.x + 8, r.y + 6), 8, C["ink"], "title")
        y = ui.text(surf, alt.get("pitch", ""), (r.x + 8, r.y + 18), 20, C["ink_soft"], width=r.w - 16) + 4
        for dim, t, text in vocab.slip_rows(alt):
            if dim in self.diff:
                pygame.draw.rect(surf, C["orange"], (r.x + 2, y + 2, 3, 14))
            ui.text(surf, t, (r.x + 8, y), 16, C["ink_soft"])
            y = ui.text(surf, text, (r.x + 96, y), 20, C["ink"], width=r.w - 104)
