"""Visual-novel engine for education chapters.

A chapter is a JSON script (content/education/level*.json) of nodes, run top to
bottom unless a node or option says "next". Node types:

  say     speaker + text
  choice  prompt + options; each option may have feedback, set and next
  reveal  clickable items; each shows a detail; continue once all are seen
  toggle  pick exactly `max` options; feedback for each picked one
  lesson  a summary card
  end     back to the chapter list

Any node may set "bg", "music", "hud" ({var: label} shown top-right) and
"set" ({var: delta}). Text can use {var} placeholders. Characters have a
"face" (text-box portrait) and optional "sprite" (standing in the scene).
"""
import json

import pygame

from .. import assets, audio, ui
from ..records import now
from ..settings import C, CONTENT_DIR, OUTPUT_DIR, W
from . import Scene

COL_X, COL_W = 136, 488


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
        audio.music(self.script.get("music", "school"))
        self.hud = {}
        self.sprite = None
        self.box = ui.TextBox()
        self.detail = None
        self.continue_btn = None
        self.goto(0)

    # --- flow ---------------------------------------------------------------
    def fmt(self, text):
        return str(text).format_map(self.vars)

    def say(self, speaker, text):
        ch = self.chars.get(speaker, {})
        self.sprite = ch.get("sprite", speaker) if speaker else None
        self.box.set(ch.get("name", speaker or ""), self.fmt(text), face=ch.get("face", speaker) if speaker else None,
                     voice=ch.get("voice", 1.0))

    def apply(self, changes):
        for k, v in (changes or {}).items():
            self.vars[k] = self.vars.get(k, 0) + v

    def goto(self, target):
        self.i = self.index[target] if isinstance(target, str) else target
        node = self.node = self.nodes[self.i]
        if node["type"] == "branch":  # added for the web build's chapter 4; no banner here, so 'else'
            self.goto(node["then"] if self.vars.get(node["if"]) else node.get("else", self.i + 1))
            return
        self.bg = node.get("bg", self.bg)
        if "music" in node:
            audio.music(node["music"])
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
            self.buttons = ui.Buttons(self._column([o["text"] for o in node["options"]], hotkeys=True))
        elif self.mode == "reveal":
            self.say(spk, node["prompt"])
            self.detail = None
            self.items = node.get("items") or node.get("items_empty") or [
                {"label": "The buried clauses", "detail": "This chapter needs the opening banner from the web version."}]
            items = self._column([it["label"] for it in self.items], w=244, h=42, gap=6)
            self.continue_btn = ui.Button((392, 222, 232, 32), "Continue", "continue")
            self.continue_btn.enabled = False
            self.buttons = ui.Buttons(items + [self.continue_btn])
        elif self.mode == "toggle":
            self.say(spk, node["prompt"])
            opts = self._column([o["text"] for o in node["options"]], h=34, bottom=226)
            self.continue_btn = ui.Button((COL_X + COL_W - 160, 230, 160, 30), "Confirm", "confirm")
            self.continue_btn.enabled = False
            self.buttons = ui.Buttons(opts + [self.continue_btn])
        elif self.mode == "lesson":
            self.sprite = None
            audio.sfx("reveal")
            self.continue_btn = ui.Button((W // 2 - 80, 318, 160, 32), "Continue", "continue")
            self.buttons = ui.Buttons([self.continue_btn])
        elif self.mode == "end":
            self.finish()

    def advance(self, target=None):
        target = target or self.node.get("next")
        self.goto(target if target is not None else self.i + 1)

    def feedback(self, lines, target):
        lines = [(s, t) for s, t in lines if t]
        self.after, self.queue, self.buttons = target, lines, []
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
        from .chapters import ChapterSelect
        self.app.switch(ChapterSelect(self.app))

    def _column(self, labels, w=COL_W, h=36, top=16, bottom=262, gap=8, hotkeys=False):
        total = len(labels) * h + (len(labels) - 1) * gap
        y = top + max(0, (bottom - top - total) // 2)
        out = []
        for n, text in enumerate(labels):
            out.append(ui.Button((COL_X, y, w, h), text, n, ui.NUM_KEYS[n] if hotkeys else None, size=20))
            y += h + gap
        return out

    # --- events -----------------------------------------------------------------
    def handle(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            from .chapters import ChapterSelect
            self.app.switch(ChapterSelect(self.app))
            return
        if self.mode in ("say", "feedback"):
            if ui.is_confirm(e) and self.box.advance():
                if self.mode == "feedback" and self.queue:
                    self.say(*self.queue.pop(0))
                elif self.mode == "feedback":
                    self.advance(self.after)
                else:
                    self.advance()
            return
        if self.mode in ("choice", "reveal", "toggle") and not self.box.finished:
            if ui.is_confirm(e):
                self.box.advance()
                if e.type == pygame.KEYDOWN:
                    return
        node = self.node
        b = self.buttons.handle(e) if self.buttons else None
        if not b:
            return
        if self.mode == "choice":
            opt = node["options"][b.value]
            self.apply(opt.get("set"))
            spk = opt.get("feedback_speaker", node.get("speaker"))
            self.feedback([(spk, opt.get("feedback"))], opt.get("next", node.get("next")))
        elif self.mode == "reveal":
            if b is self.continue_btn:
                self.advance()
                return
            b.visited = True
            self.detail = self.items[b.value]
            audio.sfx("reveal")
            self.continue_btn.enabled = all(x.visited for x in self.buttons if x is not self.continue_btn)
        elif self.mode == "toggle":
            opts = [x for x in self.buttons if x is not self.continue_btn]
            if b is self.continue_btn:
                picked = [node["options"][x.value] for x in opts if x.selected]
                for opt in picked:
                    self.apply(opt.get("set"))
                spk = node.get("speaker")
                lines = [(spk, f"{o['text']}: {o.get('feedback', '')}") for o in picked]
                lines.append((spk, node.get("after")))
                self.feedback(lines, node.get("next"))
                return
            count = sum(x.selected for x in opts)
            if b.selected or count < node.get("max", 1):
                b.selected = not b.selected
            self.continue_btn.enabled = sum(x.selected for x in opts) == node.get("max", 1)
        elif self.mode == "lesson":
            self.advance()

    def update(self, dt):
        self.box.update(dt)

    # --- drawing ----------------------------------------------------------------
    def draw(self, surf):
        surf.blit(assets.image("bg", self.bg), (0, 0))
        if self.sprite and self.mode != "lesson":
            surf.blit(assets.image("sprite", self.sprite), (20, 266 - 96))
        if self.mode == "lesson":
            self._draw_lesson(surf)
        else:
            if self.mode == "reveal":
                self._draw_reveal(surf)
            if self.buttons:
                self.buttons.draw(surf)
            self.box.draw(surf, hint=self.mode in ("say", "feedback"))
        self._draw_hud(surf)

    def _draw_reveal(self, surf):
        r = ui.paper(surf, (392, 30, 232, 184))
        if self.detail:
            y = ui.text(surf, self.detail["label"], (r.x + 8, r.y + 6), 16, C["ink_soft"], width=r.w - 16)
            ui.text(surf, self.detail["detail"], (r.x + 8, y + 6), 20, C["ink"], width=r.w - 16)
        else:
            ui.text(surf, "Pick an item on the left.", (r.x + 8, r.y + 6), 20, C["ink_soft"], width=r.w - 16)

    def _draw_lesson(self, surf):
        ui.dim(surf, 170)
        r = ui.paper(surf, (40, 12, 560, 296))
        node = self.node
        y = ui.text(surf, self.fmt(node["title"]).upper(), (r.centerx, r.y + 12), 8, C["ink"], "title", align="center")
        pygame.draw.line(surf, C["orange"], (r.x + 40, y + 4), (r.right - 40, y + 4), 2)
        ui.text(surf, self.fmt(node["body"]), (r.x + 20, y + 12), 20, C["ink"], width=r.w - 40)
        self.buttons.draw(surf)

    def _draw_hud(self, surf):
        if not self.hud:
            return
        lines = [f"{label}: {self.vars.get(var, 0)}" for var, label in self.hud.items()]
        w = max(assets.font(20).size(l)[0] for l in lines) + 16
        r = ui.box(surf, (W - w - 8, 4, w, 6 + 18 * len(lines)), border=C["yellow"])
        ui.text(surf, "\n".join(lines), (r.x + 8, r.y + 2), 20, C["yellow"])
