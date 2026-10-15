"""Preference game: the Data Bazaar.

Flow: Kit's intro -> 5 quick-fire 'single' deals (sorting quiz) -> archetype
reveal -> N pairwise deals -> results. Every answer is written to
observations.jsonl the moment it is made.

Choice-architecture rules (no nudging, so we measure preference, not friction):
  * every answer, including Neither and Not sure, is one click or one key, same size,
    same colour, same position each round;
  * left/right order of the two offers is randomised per round and logged in
    scenario.ext.display_order;
  * no "correct" feedback after an answer;
  * differences between offers are marked on both cards equally.
"""
import random

import pygame

from .. import archetype, assets, ui, vocab
from ..providers import load_bank, make_provider
from ..records import SessionRecorder
from ..settings import ANSWER_PAUSE, COLORS, MAIN_ROUNDS, WIDTH
from . import Scene

INTRO = [
    "Welcome to the Data Bazaar. Every stall here is an app, and every app wants a deal.",
    "There are no right or wrong answers. Pick the deal you'd genuinely accept - or neither, or say you're not sure.",
    "First, five quick-fire deals so I can get a first read on you.",
]
MAIN_INTRO = "Now the real bargaining. Each stall offers two deals - pick the one you'd take, or neither."

CARD_W, CARD_H, CARD_Y = 500, 300, 212


class ExtractionScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        args = app.args
        self.rng = random.Random(args.seed)
        self.recorder = SessionRecorder()
        self.quiz = load_bank("sorting_quiz.json")
        self.provider = make_provider(args.provider, args.rounds or MAIN_ROUNDS, args.seed)
        self.main_total = min(args.rounds or MAIN_ROUNDS, len(self.provider))
        self.dialogue = ui.Dialogue()
        self.phase = "intro"
        self.intro_i = 0
        self.dialogue.set("Kit", INTRO[0])
        self.quiz_i = 0
        self.main_i = 0
        self.current = None
        self.pause = 0.0
        self.archetype = None

    # --- rounds -------------------------------------------------------------
    def start_round(self, scenario):
        self.current = scenario
        alts = scenario["alternatives"]
        order = [a["id"] for a in alts]
        if scenario["format"] == "pairwise":
            self.rng.shuffle(order)
        self.order = order
        by_id = {a["id"]: a for a in alts}
        self.display = [by_id[i] for i in order]
        self.diff = {d for d in vocab.CARD_ORDER
                     if len({a.get(d) for a in alts}) > 1} if len(alts) > 1 else set()
        if scenario["format"] == "single":
            opts = [("Allow", ("selected", alts[0]["id"])), ("Decline", ("rejected_all", None)),
                    ("Not sure", ("unsure", None))]
        else:
            opts = [("Take Deal A", ("selected", order[0])), ("Take Deal B", ("selected", order[1])),
                    ("Neither", ("rejected_all", None)), ("Not sure", ("unsure", None))]
        w, gap = 270, 20
        x = (WIDTH - (len(opts) * w + (len(opts) - 1) * gap)) // 2
        self.buttons = []
        for n, (label, value) in enumerate(opts):
            self.buttons.append(ui.Button((x + n * (w + gap), 560, w, 64), label, value,
                                          getattr(pygame, f"K_{n + 1}")))
        self.t0 = pygame.time.get_ticks()

    def answer(self, value):
        outcome, choice = value
        self.recorder.record(
            self.current, outcome, choice,
            response_time_ms=pygame.time.get_ticks() - self.t0,
            scenario_ext={"phase": self.phase, "display_order": self.order,
                          "provider": "sorting_quiz" if self.phase == "sorting" else self.provider.name})
        assets.play("confirm")
        for b in self.buttons:
            b.enabled = False
            b.selected = b.value == value
        self.pause = ANSWER_PAUSE

    def next_round(self):
        if self.phase == "sorting":
            self.quiz_i += 1
            if self.quiz_i < len(self.quiz):
                self.start_round(self.quiz[self.quiz_i])
            else:
                self.archetype = archetype.classify(self.quiz, self.recorder.observations)
                self.phase = "archetype"
                self.current = None
                self.buttons = [ui.Button((WIDTH // 2 - 150, 560, 300, 60), "Continue", "go", pygame.K_RETURN)]
        elif self.phase == "main":
            self.main_i += 1
            scn = None
            if self.main_i < self.main_total:
                scn = self.provider.next_scenario(self.recorder.observations)
            if scn:
                self.start_round(scn)
            else:
                self.finish()

    def finish(self):
        profile = self.recorder.write_profile(self.archetype)
        from .results import ResultsScene
        self.app.switch(ResultsScene(self.app, self.recorder, profile))

    # --- events -------------------------------------------------------------
    def handle(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            from .title import TitleScene
            self.app.switch(TitleScene(self.app, "Session stopped early - answers so far are saved."))
            return
        if self.phase in ("intro", "main_intro"):
            if (e.type == pygame.MOUSEBUTTONDOWN and e.button == 1) or \
               (e.type == pygame.KEYDOWN and e.key in (pygame.K_SPACE, pygame.K_RETURN)):
                if not self.dialogue.done:
                    self.dialogue.skip()
                elif self.phase == "intro" and self.intro_i < len(INTRO) - 1:
                    self.intro_i += 1
                    self.dialogue.set("Kit", INTRO[self.intro_i])
                elif self.phase == "intro":
                    self.phase = "sorting"
                    self.start_round(self.quiz[0])
                else:
                    self.phase = "main"
                    scn = self.provider.next_scenario(self.recorder.observations)
                    self.start_round(scn) if scn else self.finish()
            return
        if self.phase == "archetype":
            if self.buttons[0].handle(e):
                self.phase = "main_intro"
                self.buttons = []
                self.dialogue.set("Kit", MAIN_INTRO)
            return
        if self.pause > 0:
            return
        for b in self.buttons:
            if b.handle(e):
                self.answer(b.value)
                return

    def update(self, dt):
        self.dialogue.update(dt)
        if self.pause > 0:
            self.pause -= dt
            if self.pause <= 0:
                self.next_round()

    # --- drawing ------------------------------------------------------------
    def draw(self, surf):
        bg = self.current.get("background", "bazaar") if self.current else "bazaar"
        surf.blit(assets.image("bg", bg), (0, 0))
        if self.phase in ("intro", "main_intro"):
            surf.blit(assets.image("portrait", "kit"), (50, 32))
            self.dialogue.draw(surf)
            return
        if self.phase == "archetype":
            self._draw_archetype(surf)
            return
        ui.dim_screen(surf, 70)
        self._draw_progress(surf)
        self._draw_header(surf)
        if len(self.display) == 1:
            self._draw_card(surf, self.display[0], (WIDTH - CARD_W) // 2, None)
        else:
            self._draw_card(surf, self.display[0], WIDTH // 2 - CARD_W - 20, "Deal A")
            self._draw_card(surf, self.display[1], WIDTH // 2 + 20, "Deal B")
        for b in self.buttons:
            b.draw(surf)
        ui.draw_text(surf, "Click a button or press its number key.  Esc: stop (answers so far are saved)",
                     (WIDTH // 2, 640), 20, COLORS["muted"], align="center")

    def _draw_progress(self, surf):
        if self.phase == "sorting":
            label, done, total = "Quick-fire", self.quiz_i, len(self.quiz)
        else:
            label, done, total = "Bazaar", self.main_i, self.main_total
        ui.draw_text(surf, f"{label}  {done + 1} / {total}", (40, 22), 24, COLORS["accent"])
        bar = pygame.Rect(240, 30, WIDTH - 280, 10)
        pygame.draw.rect(surf, COLORS["panel_light"], bar, border_radius=5)
        fill = bar.copy()
        fill.w = int(bar.w * done / max(1, total))
        pygame.draw.rect(surf, COLORS["accent"], fill, border_radius=5)

    def _draw_header(self, surf):
        req = self.current.get("requester", {})
        surf.blit(assets.image("portrait", req.get("portrait", "stall"), (105, 140)), (40, 58))
        r = pygame.Rect(160, 62, WIDTH - 200, 132)
        ui.panel(surf, r, border=COLORS["button_border"])
        ui.draw_text(surf, req.get("name", ""), (r.x + 20, r.y + 14), 28, COLORS["accent"], "title")
        ui.draw_text(surf, self.current.get("intro", ""), (r.x + 20, r.y + 52), 26, width=r.w - 40)

    def _draw_card(self, surf, alt, x, title):
        r = pygame.Rect(x, CARD_Y, CARD_W, CARD_H)
        ui.panel(surf, r, COLORS["card"], 248)
        y = r.y + 16
        if title:
            ui.draw_text(surf, title, (r.x + 20, y), 30, COLORS["card_text"], "title")
            y += 36
        y = ui.draw_text(surf, alt.get("pitch", ""), (r.x + 20, y), 24, COLORS["card_muted"], width=r.w - 40)
        pygame.draw.line(surf, COLORS["card_muted"], (r.x + 20, y + 4), (r.right - 20, y + 4), 1)
        y += 14
        for dim, head, text in vocab.card_rows(alt):
            if dim in self.diff:  # same marker on both cards: points out the difference, favours neither
                pygame.draw.rect(surf, COLORS["accent"], (r.x + 8, y + 2, 5, 26), border_radius=2)
            surf.blit(assets.image("icon", f"dim_{dim}", (28, 28)), (r.x + 20, y))
            ui.draw_text(surf, head, (r.x + 58, y + 2), 22, COLORS["card_muted"])
            y = ui.draw_text(surf, text, (r.x + 175, y + 1), 24, COLORS["card_text"], width=r.w - 195) + 4

    def _draw_archetype(self, surf):
        ui.dim_screen(surf, 150)
        a = self.archetype
        r = pygame.Rect(WIDTH // 2 - 430, 70, 860, 450)
        ui.panel(surf, r, COLORS["card"], 250)
        surf.blit(assets.image("icon", f"arch_{a['id']}", (120, 120)), (r.centerx - 60, r.y + 30))
        ui.draw_text(surf, "First read on you:", (r.centerx, r.y + 170), 26, COLORS["card_muted"], align="center")
        ui.draw_text(surf, a["name"], (r.centerx, r.y + 205), 48, COLORS["card_text"], "title", align="center")
        ui.draw_text(surf, a["description"], (r.x + 60, r.y + 275), 27, COLORS["card_text"], width=r.w - 120)
        ui.draw_text(surf, f"The next {self.main_total} deals will sharpen this picture.",
                     (r.centerx, r.bottom - 50), 22, COLORS["card_muted"], align="center")
        self.buttons[0].draw(surf)
