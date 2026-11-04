"""Daytime: the Data Gate booth (Papers, Please-style).

Apps arrive at the window, hand over a request slip and wait for a stamp.
No-nudge rules: the four stamps are the same size and colour, always in the
same place, make the same sound and get the same neutral reply.
"""
import pygame

from .. import assets, audio, ui, vocab
from ..settings import C, W
from ..shift import STAMP_WORD, ShiftRun
from . import Scene

WINDOW = pygame.Rect(12, 24, 178, 150)
CARD = pygame.Rect(12, 182, 178, 82)
SLIP = pygame.Rect(198, 24, 302, 240)
STAMP_X, STAMP_W, STAMP_H = 508, 116, 50


def start_shift(app):
    app.switch(BoothScene(app, ShiftRun()))


class BoothScene(Scene):
    music = "day"

    def __init__(self, app, run):
        super().__init__(app)
        self.run = run
        self.box = ui.TextBox()
        self.queue = run.queue()
        self.total = len(self.queue)
        self.req = None
        self.idx = -1
        self.lines = list(run.today["briefing"])
        self.state = "briefing"
        self.stamp_buttons = ui.Buttons([
            ui.Button((STAMP_X, 24 + i * 58, STAMP_W, STAMP_H), label, value, ui.NUM_KEYS[i], size=20, sub=sub)
            for i, (label, value, sub) in enumerate([
                ("ALLOW", "allow", "as asked"), ("LIMIT", "limit", "smaller deal"),
                ("DENY", "deny", "not this"), ("HOLD", "hold", "not sure yet")])])
        self.buttons = []
        self.help_i = None
        self.mark = None
        self.slide = 0.0
        self._say_next_line()

    # --- flow ---------------------------------------------------------------
    def _say(self, who, text):
        name, face, voice = self.run.speaker(who)
        self.box.set(name, text, face=face, voice=voice)

    def _say_next_line(self):
        if self.lines:
            self._say(*self.lines.pop(0))
            return True
        return False

    def _next_request(self):
        self.idx += 1
        self.mark = None
        self.help_i = None
        if self.idx >= len(self.queue):
            self.state = "closing"
            self.req = None
            self._say("kit", "That's everyone for today. Nice work! Let's look at your gate log.")
            return
        self.req = self.queue[self.idx]
        self.scn = self.run.scenario_for(self.req)
        self.limits = self.req.get("limits", [])
        self.state = "arrive"
        self.slide = 0.0
        audio.sfx("slide")

    def _start_talk(self):
        self.state = "talk"
        say = self.req["say"]
        if self.req.get("returning"):
            say = "Back again, as promised! " + say
        self._say(self.req["app"], say)
        self.stamp_buttons.items[1].enabled = bool(self.limits)
        self.stamp_buttons.focus = 0
        self.t0 = None

    def _stamp(self, stamp, limit_id=None):
        rt = pygame.time.get_ticks() - self.t0 if self.t0 else None
        self.run.stamp(self.req, stamp, limit_id, rt)
        self.mark = STAMP_WORD[stamp]
        audio.sfx("stamp")
        self.state = "stamped"
        self.buttons = []
        self._say(self.req["app"], self.run.campaign["default_replies"][stamp])

    # --- events ---------------------------------------------------------------
    def handle(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            from .title import TitleScene
            self.app.switch(TitleScene(self.app, "Shift stopped. Stamps so far are saved."))
            return
        if e.type == pygame.KEYDOWN and e.key == pygame.K_TAB and self.req:
            self.help_i = 0 if self.help_i is None else (self.help_i + 1) % 5
            return
        if self.state in ("briefing", "stamped", "closing"):
            if ui.is_confirm(e) and self.box.advance():
                if self.state == "briefing" and not self._say_next_line():
                    self._next_request()
                elif self.state == "stamped":
                    self.state = "leave"
                    self.slide = 0.0
                elif self.state == "closing":
                    from .report import GateLogScene
                    self.app.switch(GateLogScene(self.app, self.run))
            return
        if self.state == "talk":
            if not self.box.finished:
                if ui.is_confirm(e):
                    self.box.advance()
                return
            b = self.stamp_buttons.handle(e)
            if b:
                if b.value == "limit":
                    self._open_limits()
                else:
                    self._stamp(b.value)
            return
        if self.state == "limit":
            if ui.is_cancel(e):
                self._close_limits()
                return
            b = self.limit_buttons.handle(e)
            if b:
                if b.value is None:
                    self._close_limits()
                else:
                    self._stamp("limit", b.value)

    def _open_limits(self):
        self.state = "limit"
        btns = [ui.Button((132, 92 + i * 44, 376, 38), lim["label"], lim["id"], ui.NUM_KEYS[i], size=20)
                for i, lim in enumerate(self.limits)]
        btns.append(ui.Button((132, 92 + len(self.limits) * 44, 376, 30), "Back", None, size=20))
        self.limit_buttons = ui.Buttons(btns)
        self.buttons = self.limit_buttons

    def _close_limits(self):
        audio.sfx("cancel")
        self.state = "talk"
        self.buttons = self.stamp_buttons

    def update(self, dt):
        self.box.update(dt)
        if self.state == "arrive":
            self.slide = min(1.0, self.slide + dt * 2.5)
            if self.slide >= 1.0:
                self._start_talk()
        elif self.state == "leave":
            self.slide = min(1.0, self.slide + dt * 3)
            if self.slide >= 1.0:
                self._next_request()
        if self.state == "talk":
            ready = self.box.finished
            for b in self.stamp_buttons:
                b.enabled = ready and (b.value != "limit" or bool(self.limits))
            if ready and self.t0 is None:
                self.t0 = pygame.time.get_ticks()
            self.buttons = self.stamp_buttons if ready else []

    # --- drawing ----------------------------------------------------------------
    def draw(self, surf):
        surf.blit(assets.image("bg", "booth"), (0, 0))
        day = self.run.today
        ui.text(surf, f"{day['name'].upper()}  -  DAY {self.run.day + 1}", (16, 2), 20, C["yellow"])
        if self.req:
            ui.text(surf, f"REQUEST {self.idx + 1}/{self.total}", (624, 2), 20, C["grey"], align="right")
        self._draw_window(surf)
        if self.req and self.state != "arrive":
            self._draw_card(surf)
            self._draw_slip(surf)
        else:
            ui.paper(surf, SLIP)
            ui.text(surf, "Waiting for the next request...", (SLIP.centerx, SLIP.centery - 8), 20,
                    C["ink_soft"], align="center")
        for b in self.stamp_buttons:
            if self.state != "talk":
                b.enabled = False
        self.stamp_buttons.draw(surf)
        if self.state == "limit":
            ui.dim(surf, 160)
            ui.box(surf, (120, 56, 400, 52 + (len(self.limits) + 1) * 44))
            ui.text(surf, "LIMIT: which smaller deal?", (W // 2, 64), 20, C["yellow"], align="center")
            self.limit_buttons.draw(surf)
        self.box.draw(surf, hint=self.state != "talk" or not self.box.finished)
        self._draw_help(surf)

    def _draw_window(self, surf):
        pygame.draw.rect(surf, (20, 26, 52), WINDOW)
        for i in range(0, WINDOW.w, 20):  # street outside, very simple
            pygame.draw.rect(surf, (30, 38, 70), (WINDOW.x + i, WINDOW.bottom - 34, 14, 34))
        if self.req:
            spr = assets.image("sprite", self.req["app"])
            t = self.slide
            if self.state == "arrive":
                x = WINDOW.x - 100 + int((WINDOW.centerx - 48 - WINDOW.x + 100) * t)
            elif self.state == "leave":
                x = WINDOW.centerx - 48 + int((WINDOW.w) * t)
            else:
                x = WINDOW.centerx - 48
            surf.set_clip(WINDOW)
            surf.blit(spr, (x, WINDOW.bottom - 104))
            surf.set_clip(None)
        pygame.draw.rect(surf, (90, 70, 50), (WINDOW.x, WINDOW.bottom - 10, WINDOW.w, 10))  # counter
        pygame.draw.rect(surf, C["white"], WINDOW, 2)

    def _draw_card(self, surf):
        app = self.run.apps[self.req["app"]]
        ui.paper(surf, CARD)
        surf.blit(assets.image("face", self.req["app"], (32, 32)), (CARD.x + 6, CARD.y + 6))
        ui.text(surf, app["name"], (CARD.x + 44, CARD.y + 4), 20, C["ink"])
        ui.text(surf, app["category"].replace("_", " "), (CARD.x + 44, CARD.y + 20), 16, C["ink_soft"])
        ui.text(surf, app["blurb"], (CARD.x + 6, CARD.y + 42), 16, C["ink"], width=CARD.w - 12)

    def _draw_slip(self, surf):
        r = ui.paper(surf, SLIP)
        req = self.req
        ui.text(surf, "DATA REQUEST", (r.x + 8, r.y + 6), 8, C["ink"], "title")
        ui.text(surf, f"No. {self.run.day + 1}-{self.idx + 1:02d}", (r.right - 8, r.y + 4), 16, C["ink_soft"], align="right")
        y = ui.text(surf, f"Offer: {req['pitch']}", (r.x + 8, r.y + 20), 20, C["ink"], width=r.w - 16)
        pygame.draw.line(surf, C["paper_dark"], (r.x + 6, y + 2), (r.right - 6, y + 2), 1)
        y += 6
        self.row_rects = []
        for dim, title, text in vocab.slip_rows(req["request"]):
            top = y
            surf.blit(assets.image("icon", f"dim_{dim}"), (r.x + 8, y + 2))
            ui.text(surf, title, (r.x + 28, y + 2), 16, C["ink_soft"])
            y = ui.text(surf, text, (r.x + 102, y), 20, C["ink"], width=r.w - 108)
            self.row_rects.append((pygame.Rect(r.x + 4, top, r.w - 8, y - top), dim))
        if self.limits:
            pygame.draw.line(surf, C["paper_dark"], (r.x + 6, y + 2), (r.right - 6, y + 2), 1)
            y = ui.text(surf, "Also accepts (LIMIT):", (r.x + 8, y + 4), 16, C["ink_soft"])
            for lim in self.limits:
                y = ui.text(surf, f"- {lim['label']}", (r.x + 12, y), 16, C["ink"], width=r.w - 20)
        else:
            ui.text(surf, "No smaller deal offered.", (r.x + 8, y + 4), 16, C["ink_soft"])
        if self.mark:
            self._draw_mark(surf, r)

    def _draw_mark(self, surf, r):
        fnt = assets.font(16, "title")
        img = fnt.render(self.mark, False, (150, 40, 60))
        pad = pygame.Surface((img.get_width() + 16, img.get_height() + 12), pygame.SRCALPHA)
        pygame.draw.rect(pad, (150, 40, 60), pad.get_rect(), 3)
        pad.blit(img, (8, 6))
        rot = pygame.transform.rotate(pad, 12)
        rot.set_alpha(215)
        surf.blit(rot, rot.get_rect(center=(r.centerx + 40, r.bottom - 40)))

    def _draw_help(self, surf):
        if not self.req or self.state not in ("talk", "stamped") or not getattr(self, "row_rects", None):
            return
        m = ui.mouse()
        target = None
        for i, (rect, dim) in enumerate(self.row_rects):
            if rect.collidepoint(m) or self.help_i == i:
                target = (rect, dim)
        if not target:
            if self.state == "talk" and self.box.finished:
                ui.text(surf, "Point at a slip line", (STAMP_X + STAMP_W // 2, 246), 16, C["grey"], align="center")
                ui.text(surf, "(or TAB) for help", (STAMP_X + STAMP_W // 2, 258), 16, C["grey"], align="center")
            return
        rect, dim = target
        pygame.draw.rect(surf, C["orange"], rect, 1)
        tip = pygame.Rect(SLIP.x + 6, rect.bottom + 2, 290, 0)
        lines = ui.wrap(vocab.DIM_HELP[dim], assets.font(16), tip.w - 12)
        tip.h = 8 + 16 * len(lines)
        if tip.bottom > 268:
            tip.bottom = rect.y - 2
        ui.box(surf, tip, border=C["orange"], width=1)
        ui.text(surf, "\n".join(lines), (tip.x + 6, tip.y + 3), 16)
