"""Calibrate (preview of Mode 3).

Mode 3 will ask about whatever the model is still unsure of, with scenarios
generated on demand from a scenario_request. Until then this preview runs
the same two-offer format from a hand-written bank (or --provider generated),
so the ScenarioProvider path stays exercised and testable.
"""
import random

import pygame

from .. import assets, audio, ui, vocab
from ..providers import make_provider
from ..records import SessionRecorder
from ..settings import C
from . import Scene

ROUNDS = 8


class CalibrateScene(Scene):
    music = "school"

    def __init__(self, app):
        super().__init__(app)
        args = app.args
        self.rng = random.Random(args.seed)
        self.recorder = SessionRecorder("cal")
        self.provider = make_provider(args.provider, args.rounds or ROUNDS, args.seed)
        self.total = min(args.rounds or ROUNDS, len(self.provider))
        self.n = 0
        self.pause = 0
        self._next()

    def _next(self):
        scn = self.provider.next_scenario(self.recorder.observations) if self.n < self.total else None
        if not scn:
            from .results import ResultsScene
            profile = self.recorder.write_profile({"mode": "calibrate_preview", "provider": self.provider.name})
            self.app.switch(ResultsScene(self.app, self.recorder, profile,
                                         again=lambda: self.app.switch(CalibrateScene(self.app))))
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
        opts = [("Deal A", ("selected", order[0])), ("Deal B", ("selected", order[1])),
                ("Neither", ("rejected_all", None)), ("Not sure", ("unsure", None))]
        self.buttons = ui.Buttons([ui.Button((16 + i * 154, 312, 146, 36), t, v, ui.NUM_KEYS[i])
                                   for i, (t, v) in enumerate(opts)], horizontal=True)
        self.t0 = pygame.time.get_ticks()

    def handle(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            from .title import TitleScene
            self.app.switch(TitleScene(self.app, "Stopped. Answers so far are saved."))
            return
        if self.pause > 0:
            return
        b = self.buttons.handle(e)
        if b:
            outcome, choice = b.value
            self.recorder.record(self.cur, outcome, choice, pygame.time.get_ticks() - self.t0,
                                 elicitation="direct",
                                 scenario_ext={"phase": "calibrate_preview", "display_order": self.order,
                                               "provider": self.provider.name})
            audio.sfx("stamp")
            b.selected = True
            self.pause = 0.3
            self.n += 1

    def update(self, dt):
        if self.pause > 0:
            self.pause -= dt
            if self.pause <= 0:
                self._next()

    def draw(self, surf):
        surf.blit(assets.image("bg", self.cur.get("background", "bazaar")), (0, 0))
        ui.dim(surf, 120)
        ui.text(surf, f"CALIBRATE (PREVIEW)  {self.n + 1}/{self.total}", (8, 2), 20, C["yellow"])
        req = self.cur.get("requester", {})
        r = ui.box(surf, (8, 24, 624, 58))
        surf.blit(assets.image("face", req.get("portrait", "stall")), (r.x + 5, r.y + 5))
        ui.text(surf, req.get("name", ""), (r.x + 60, r.y + 4), 20, C["yellow"])
        ui.text(surf, self.cur.get("intro", ""), (r.x + 60, r.y + 20), 20, width=r.w - 70)
        for i, alt in enumerate(self.shown):
            self._card(surf, alt, 8 + i * 316, "DEAL " + "AB"[i])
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
