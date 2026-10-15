"""Visual-novel engine for education levels.

A level is a JSON script (content/education/*.json) of nodes, run top to
bottom unless a node or option says "next". Node types:

  say     speaker + text
  choice  prompt + options; each option may have feedback, set (variable
          changes) and next
  reveal  clickable items; each shows a detail; continue once all are seen
  toggle  pick exactly `max` options; feedback for each picked one
  lesson  a summary card
  end     back to the title screen

Any node may set "bg" (background), "hud" ({var: label} shown top-right) and
"set" ({var: delta}). Text can use {var} placeholders.
"""
import json

import pygame

from .. import assets, ui
from ..records import now
from ..settings import COLORS, CONTENT_DIR, OUTPUT_DIR, WIDTH
from . import Scene


class _Vars(dict):
    def __missing__(self, key):
        return "{" + key + "}"


class EducationScene(Scene):
    def __init__(self, app, script_file):
        super().__init__(app)
        self.script = json.loads((CONTENT_DIR / "education" / script_file).read_text())
        self.nodes = self.script["nodes"]
        self.index = {n["id"]: i for i, n in enumerate(self.nodes) if "id" in n}
        self.chars = self.script.get("characters", {})
        self.vars = _Vars(self.script.get("vars", {}))
        self.bg = self.script.get("start_bg", "academy")
        self.hud = {}
        self.portrait = None
        self.dialogue = ui.Dialogue()
        self.detail = None
        self.continue_btn = None
        self.goto(0)

    # --- flow -------------------------------------------------------------
    def fmt(self, text):
        return str(text).format_map(self.vars)

    def say(self, speaker, text):
        self.portrait = self.chars.get(speaker, {}).get("portrait")
        self.dialogue.set(self.chars.get(speaker, {}).get("name", speaker or ""), self.fmt(text))

    def apply(self, changes):
        for k, v in (changes or {}).items():
            self.vars[k] = self.vars.get(k, 0) + v

    def goto(self, target):
        self.i = self.index[target] if isinstance(target, str) else target
        node = self.node = self.nodes[self.i]
        self.bg = node.get("bg", self.bg)
        self.hud = node.get("hud", self.hud)
        self.apply(node.get("set"))
        self.mode = node["type"]
        self.buttons = []
        self.continue_btn = None
        spk = node.get("speaker")
        if self.mode == "say":
            self.say(spk, node["text"])
        elif self.mode == "choice":
            self.say(spk, node["prompt"])
            self.buttons = self._column([o["text"] for o in node["options"]], hotkeys=True)
        elif self.mode == "reveal":
            self.say(spk, node["prompt"])
            self.detail = None
            self.buttons = self._column([it["label"] for it in node["items"]], x=440, w=360, h=64)
            self.continue_btn = ui.Button((860, 420, 340, 56), "Continue", "continue", pygame.K_RETURN)
            self.continue_btn.enabled = False
            self.buttons.append(self.continue_btn)
        elif self.mode == "toggle":
            self.say(spk, node["prompt"])
            self.buttons = self._column([o["text"] for o in node["options"]], h=60)
            self.continue_btn = ui.Button((900, 440, 300, 52), "Confirm", "confirm", pygame.K_RETURN)
            self.continue_btn.enabled = False
            self.buttons.append(self.continue_btn)
        elif self.mode == "lesson":
            self.portrait = None
            self.continue_btn = ui.Button((WIDTH // 2 - 150, 590, 300, 56), "Continue", "continue", pygame.K_RETURN)
            self.buttons = [self.continue_btn]
        elif self.mode == "end":
            self.finish()

    def advance(self, target=None):
        target = target or self.node.get("next")
        self.goto(target if target is not None else self.i + 1)

    def feedback(self, lines, target):
        """Show a queue of (speaker, text) lines, then go to target."""
        lines = [(s, t) for s, t in lines if t]
        self.after = target
        self.queue = lines
        self.buttons = []
        if not lines:
            self.advance(target)
            return
        self.mode = "feedback"
        self.say(*self.queue.pop(0))

    def finish(self):
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        rec = {"level": self.script.get("level_id"), "completed_at": now(), "vars": dict(self.vars)}
        with (OUTPUT_DIR / "education_log.jsonl").open("a") as f:  # not part of the contract
            f.write(json.dumps(rec) + "\n")
        from .title import TitleScene
        self.app.switch(TitleScene(self.app, f"Level complete: {self.script.get('title', '')}"))

    # --- layout -----------------------------------------------------------
    def _column(self, labels, x=440, w=760, h=64, top=40, bottom=490, gap=14, hotkeys=False):
        total = len(labels) * h + (len(labels) - 1) * gap
        y = top + max(0, (bottom - top - total) // 2)
        out = []
        for n, text in enumerate(labels):
            key = getattr(pygame, f"K_{n + 1}") if hotkeys and n < 9 else None
            out.append(ui.Button((x, y, w, h), text, n, key, size=24))
            y += h + gap
        return out

    # --- events -----------------------------------------------------------
    def handle(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            from .title import TitleScene
            self.app.switch(TitleScene(self.app))
            return
        click = e.type == pygame.MOUSEBUTTONDOWN and e.button == 1
        key = e.type == pygame.KEYDOWN and e.key in (pygame.K_SPACE, pygame.K_RETURN)

        if self.mode in ("say", "feedback"):
            if click or key:
                if not self.dialogue.done:
                    self.dialogue.skip()
                elif self.mode == "feedback" and self.queue:
                    self.say(*self.queue.pop(0))
                elif self.mode == "feedback":
                    self.advance(self.after)
                else:
                    self.advance()
            return

        if (click or key) and not self.dialogue.done:
            self.dialogue.skip()
            if key:
                return

        node = self.node
        if self.mode == "choice":
            for b in self.buttons:
                if b.handle(e):
                    opt = node["options"][b.value]
                    self.apply(opt.get("set"))
                    spk = opt.get("feedback_speaker", node.get("speaker"))
                    self.feedback([(spk, opt.get("feedback"))], opt.get("next", node.get("next")))
                    return
        elif self.mode == "reveal":
            for b in self.buttons:
                if b.handle(e):
                    if b is self.continue_btn:
                        self.advance()
                        return
                    b.visited = True
                    self.detail = node["items"][b.value]
                    assets.play("reveal")
            items = [b for b in self.buttons if b is not self.continue_btn]
            self.continue_btn.enabled = all(b.visited for b in items)
        elif self.mode == "toggle":
            for b in self.buttons:
                if b.handle(e):
                    if b is self.continue_btn:
                        picked = [node["options"][x.value] for x in self.buttons
                                  if x is not self.continue_btn and x.selected]
                        for opt in picked:
                            self.apply(opt.get("set"))
                        spk = node.get("speaker")
                        lines = [(spk, f"{o['text']}: {o.get('feedback', '')}") for o in picked]
                        lines.append((spk, node.get("after")))
                        self.feedback(lines, node.get("next"))
                        return
                    count = sum(x.selected for x in self.buttons if x is not self.continue_btn)
                    if b.selected or count < node.get("max", 1):
                        b.selected = not b.selected
            count = sum(x.selected for x in self.buttons if x is not self.continue_btn)
            self.continue_btn.enabled = count == node.get("max", 1)
        elif self.mode == "lesson":
            if self.continue_btn.handle(e):
                self.advance()

    def update(self, dt):
        self.dialogue.update(dt)

    # --- drawing ----------------------------------------------------------
    def draw(self, surf):
        surf.blit(assets.image("bg", self.bg), (0, 0))
        if self.portrait:
            surf.blit(assets.image("portrait", self.portrait), (50, 512 - 480))
        if self.mode == "lesson":
            self._draw_lesson(surf)
        else:
            if self.mode == "reveal":
                self._draw_reveal(surf)
            for b in self.buttons:
                b.draw(surf)
            self.dialogue.draw(surf, show_hint=self.mode in ("say", "feedback"))
        self._draw_hud(surf)

    def _draw_reveal(self, surf):
        r = pygame.Rect(860, 90, 340, 310)
        ui.panel(surf, r, COLORS["card"], 245)
        if self.detail:
            y = ui.draw_text(surf, self.detail["label"], (r.x + 20, r.y + 18), 24,
                             COLORS["card_muted"], width=r.w - 40)
            ui.draw_text(surf, self.detail["detail"], (r.x + 20, y + 10), 26,
                         COLORS["card_text"], width=r.w - 40)
        else:
            ui.draw_text(surf, "Select an item on the left.", (r.x + 20, r.y + 18), 24,
                         COLORS["card_muted"], width=r.w - 40)

    def _draw_lesson(self, surf):
        ui.dim_screen(surf, 150)
        r = pygame.Rect(WIDTH // 2 - 420, 80, 840, 490)
        ui.panel(surf, r, COLORS["card"], 250)
        node = self.node
        y = ui.draw_text(surf, self.fmt(node["title"]), (r.centerx, r.y + 30), 40,
                         COLORS["card_text"], "title", align="center")
        pygame.draw.line(surf, COLORS["accent"], (r.x + 60, y + 6), (r.right - 60, y + 6), 3)
        ui.draw_text(surf, self.fmt(node["body"]), (r.x + 50, y + 28), 27,
                     COLORS["card_text"], width=r.w - 100)
        self.continue_btn.draw(surf)

    def _draw_hud(self, surf):
        if not self.hud:
            return
        lines = [f"{label}: {self.vars.get(var, 0)}" for var, label in self.hud.items()]
        w = max(assets.font(24).size(l)[0] for l in lines) + 40
        r = pygame.Rect(WIDTH - w - 20, 16, w, 22 + 30 * len(lines))
        ui.panel(surf, r, border=COLORS["accent"])
        ui.draw_text(surf, "\n".join(lines), (r.x + 20, r.y + 12), 24, COLORS["accent"])
