"""Night: walk the town, make everyday choices, meet the consequences of your stamps.

'!' marks a place with something waiting. Places with a required event must be
visited before you can go home to sleep. Consequences can offer to revise the
stamp they came from; that is recorded as a revision observation.
"""
import random

import pygame

from .. import assets, audio, ui, vocab
from ..settings import C, H, W
from . import Scene

SPEED = 110
PLAYER = (14, 20)


class TownScene(Scene):
    music = "night"

    def __init__(self, app, run):
        super().__init__(app)
        self.run = run
        self.night = run.today["night"]
        self.town = run.town
        self.locs = {l["id"]: dict(l, rect=pygame.Rect(l["rect"])) for l in self.town["locations"]}
        self.px, self.py = map(float, self.town["player_start"])
        self.box = ui.TextBox()
        self.rng = random.Random(run.recorder.session_id + str(run.day))
        conseq = run.consequences()
        self.pending = {k: [] for k in self.locs}  # location -> [("event"|"conseq", obj)]
        for ev in self.night["events"]:
            self.pending[ev["at"]].append(("event", ev))
        start = []
        for c in conseq:
            if c["at"] == "start":
                start.append(("conseq", c))
            else:
                self.pending[c["at"]].append(("conseq", c))
        self.script = []                   # queue of steps being played
        self.state = "walk"
        self.buttons = []
        self.near = None
        self.facing = 1
        self.walk_t = 0.0
        self._play([("lines", self.night.get("intro", []))] + [self._steps(k, o) for k, o in start])

    # --- script player --------------------------------------------------------
    def _steps(self, kind, obj):
        return (kind, obj)

    def _play(self, steps):
        self.script.extend(steps)
        if self.state == "walk":
            self._next_step()

    def _next_step(self):
        while self.script:
            kind, obj = self.script.pop(0)
            if kind == "lines":
                self.lines = list(obj)
                if self.lines:
                    self.state = "talk"
                    self._say(*self.lines.pop(0))
                    return
            elif kind == "conseq":
                self.run.see(obj["id"])
                if obj["at"] == "start":
                    audio.sfx("buzz")
                steps = [("lines", obj["lines"])]
                if obj.get("revise"):
                    steps.append(("revise", obj))
                self.script[:0] = steps
            elif kind == "event":
                self.script[:0] = [("lines", obj["lines"]), ("choice", obj), ("lines", obj.get("after", []))]
            elif kind == "choice":
                self._open_choice(obj)
                return
            elif kind == "revise":
                self._open_revise(obj)
                return
            elif kind == "sleep":
                self._open_sleep()
                return
        self.state = "walk"
        self.buttons = []

    def _say(self, who, text):
        name, face, voice = self.run.speaker(who)
        self.box.set(name, text, face=face, voice=voice)

    # --- choices ----------------------------------------------------------------
    def _menu(self, prompt, options, cards=None):
        """options: [(label, value)]. cards: value -> alternative dict for the fine-print card."""
        self.prompt, self.cards = prompt, cards or {}
        top = 70
        self.buttons = ui.Buttons([ui.Button((16, top + i * 40, 368, 34), label, value, ui.NUM_KEYS[i], size=20)
                                   for i, (label, value) in enumerate(options)])
        self.box.set("", prompt, star=True)
        self.box.skip()
        self.t0 = pygame.time.get_ticks()

    def _open_choice(self, ev):
        self.state = "choice"
        self.event = ev
        alts = list(ev["alternatives"])
        self.rng.shuffle(alts)
        self.order = [a["id"] for a in alts]
        opts = [(a["label"], ("selected", a["id"])) for a in alts]
        opts += [(ev["reject"], ("rejected_all", None)), (ev["unsure"], ("unsure", None))]
        self._menu(ev["prompt"], opts, {("selected", a["id"]): a for a in alts})

    def _open_revise(self, conseq):
        self.state = "revise"
        rid = conseq["revise"]
        self.revise_c = conseq
        req = self.run.requests[rid]
        cur = self.run.decisions[rid]
        app = self.run.apps[req["app"]]["name"]
        scn = self.run.scenario_for(req)
        opts = [("Keep it as it is", ("keep", None))]
        cards = {}
        opts.append(("Allow, as asked", ("allow", None)))
        cards[("allow", None)] = scn["alternatives"][0]
        for lim, alt in zip(req.get("limits", []), scn["alternatives"][1:]):
            opts.append((f"Limit: {lim['label']}", ("limit", lim["id"])))
            cards[("limit", lim["id"])] = alt
        opts += [("Deny", ("deny", None)), ("Not sure", ("hold", None))]
        self._menu(f"Change your {app} permission? (now: {cur['stamp'].upper()})", opts, cards)

    def _open_sleep(self):
        self.state = "sleep"
        word = "Sleep. Tomorrow is another shift." if not self.run.last_day else "Sleep. The week is over."
        self._menu("Go to bed?", [(word, "yes"), ("Not yet", "no")])

    def _pick(self, value):
        rt = pygame.time.get_ticks() - self.t0
        self.buttons = []
        if self.state == "choice":
            outcome, choice = value
            self.run.night_choice(self.event, outcome, choice, self.order, rt)
        elif self.state == "revise":
            stamp, lim = value
            rid = self.revise_c["revise"]
            if stamp == "keep":
                cur = self.run.decisions[rid]
                stamp = cur["stamp"]
                lim = cur["choice"].removeprefix("limit_") if stamp == "limit" else None
            self.run.revise(rid, stamp, lim, rt, trigger=self.revise_c["id"])
        elif self.state == "sleep":
            if value == "yes":
                self._sleep()
                return
        self.state = "walk"
        self._next_step()

    def _sleep(self):
        audio.sfx("door")
        if self.run.last_day:
            from .results import ResultsScene
            profile = self.run.finish()
            self.app.switch(ResultsScene(self.app, self.run.recorder, profile))
        else:
            self.run.day += 1
            from .booth import BoothScene
            self.app.switch(BoothScene(self.app, self.run))

    # --- helpers ----------------------------------------------------------------
    def required_left(self):
        return [ev for ev in self.night["events"] if ev.get("required") and ev["id"] not in self.run.night_done]

    def _interact(self, loc_id):
        items = self.pending[loc_id]
        if items:
            self.pending[loc_id] = []
            audio.sfx("door")
            self._play(items)
        elif loc_id == "home":
            left = self.required_left()
            if left:
                names = ", ".join(sorted({self.locs[e['at']]['label'] for e in left}))
                self._play([("lines", [("you", f"Not yet. I still want to stop by: {names}.")])])
            else:
                self._play([("sleep", None)])
        else:
            self._play([("lines", [("you", "Nothing else here tonight.")])])

    def autopilot(self):
        """Used by tools/autoplay.py: jump to the next place worth visiting and interact."""
        target = next((k for k, v in self.pending.items() if v), "home")
        self.px, self.py = self.locs[target]["door"]
        self._interact(target)

    # --- events -------------------------------------------------------------------
    def handle(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            from .title import TitleScene
            self.app.switch(TitleScene(self.app, "Shift stopped. Choices so far are saved."))
            return
        if self.state == "talk":
            if ui.is_confirm(e) and self.box.advance():
                if self.lines:
                    self._say(*self.lines.pop(0))
                else:
                    self.state = "walk"
                    self._next_step()
            return
        if self.state in ("choice", "revise", "sleep"):
            if self.state == "sleep" and ui.is_cancel(e):
                self._pick("no")
                return
            b = self.buttons.handle(e)
            if b:
                self._pick(b.value)
            return
        if self.state == "walk":
            if e.type == pygame.KEYDOWN and e.key in ui.CONFIRM and self.near:
                self._interact(self.near)
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                for k, l in self.locs.items():
                    if l["rect"].collidepoint(e.pos) and self._dist(l) < 40:
                        self._interact(k)

    def _dist(self, loc):
        dx, dy = loc["door"][0] - self.px, loc["door"][1] - self.py
        return (dx * dx + dy * dy) ** 0.5

    def update(self, dt):
        self.box.update(dt)
        if self.state != "walk":
            return
        k = pygame.key.get_pressed()
        dx = (k[pygame.K_RIGHT] or k[pygame.K_d]) - (k[pygame.K_LEFT] or k[pygame.K_a])
        dy = (k[pygame.K_DOWN] or k[pygame.K_s]) - (k[pygame.K_UP] or k[pygame.K_w])
        if dx or dy:
            self.walk_t += dt
            if dx:
                self.facing = dx
            n = (dx * dx + dy * dy) ** 0.5
            for ax, d in (("x", dx), ("y", dy)):
                if not d:
                    continue
                nx = self.px + (SPEED * dt * d / n if ax == "x" else 0)
                ny = self.py + (SPEED * dt * d / n if ax == "y" else 0)
                body = pygame.Rect(nx - PLAYER[0] // 2, ny - 6, PLAYER[0], 6)
                if 4 < nx < W - 4 and 30 < ny < H - 4 and not any(l["rect"].colliderect(body) for l in self.locs.values()):
                    self.px, self.py = nx, ny
        self.near = None
        best = 30
        for kname, l in self.locs.items():
            d = self._dist(l)
            if d < best:
                self.near, best = kname, d

    # --- drawing --------------------------------------------------------------------
    def draw(self, surf):
        if assets.find(f"backgrounds/{self.town['background']}.png"):
            surf.blit(assets.image("bg", self.town["background"]), (0, 0))
            for l in self.locs.values():
                ui.text(surf, l["label"], (l["rect"].centerx, l["rect"].bottom + 1), 16, C["white"], align="center")
        else:
            self._draw_placeholder_town(surf)
        for kname, l in self.locs.items():
            if self.pending[kname] or (kname == "home" and not self.required_left()):
                bob = (pygame.time.get_ticks() // 250) % 2
                x, y = l["rect"].centerx, l["rect"].y - 12 - bob
                ui.box(surf, (x - 6, y - 7, 12, 14), fill=C["yellow"], border=C["bg"], width=1)
                ui.text(surf, "!" if kname != "home" or self.pending[kname] else "z", (x, y - 9), 20, C["bg"], align="center")
        self._draw_player(surf)
        self._draw_hud(surf)
        if self.state == "walk" and self.near:
            l = self.locs[self.near]
            r = ui.box(surf, (W // 2 - 90, H - 24, 180, 18), border=C["yellow"], width=1)
            ui.text(surf, f"Z: enter {l['label']}", (r.centerx, r.y), 16, C["yellow"], align="center")
        if self.state in ("talk", "choice", "revise", "sleep"):
            if self.state != "talk":
                ui.dim(surf, 120)
                self.buttons.draw(surf)
                self._draw_card(surf)
            self.box.draw(surf, hint=self.state == "talk")

    def _draw_placeholder_town(self, surf):
        surf.fill((14, 16, 34))
        for y in range(0, H, 40):  # cobblestone rows
            for x in range((y // 40 % 2) * 20, W, 40):
                pygame.draw.rect(surf, (20, 23, 46), (x, y + 120, 18, 18))
        pygame.draw.rect(surf, (34, 36, 58), (0, 120, W, 28))      # main street
        pygame.draw.rect(surf, (34, 36, 58), (296, 120, 28, 120))  # road to home
        pygame.draw.rect(surf, (34, 36, 58), (324, 186, 316, 22))  # road to plaza
        for l in self.locs.values():
            r = l["rect"]
            c = assets._col(l["id"], 50, 90)
            if l["id"] == "billboard":  # a sign on two posts, not a building
                for px in (r.x + 16, r.right - 20):
                    pygame.draw.rect(surf, (70, 60, 50), (px, r.y + 30, 4, r.h - 30))
                pygame.draw.rect(surf, (230, 230, 210), (r.x, r.y, r.w, 32))
                pygame.draw.rect(surf, (90, 90, 120), (r.x, r.y, r.w, 32), 2)
                ui.text(surf, "AD SPACE", (r.centerx, r.y + 8), 16, (90, 90, 120), align="center")
                ui.text(surf, l["label"], (r.centerx, r.bottom - 14), 16, C["white"], align="center")
                continue
            pygame.draw.rect(surf, c, r)
            pygame.draw.polygon(surf, assets._shade(c, 0.6), [(r.x - 4, r.y), (r.centerx, r.y - 14), (r.right + 4, r.y)])
            for wx in range(r.x + 8, r.right - 12, 18):
                surf.fill(C["yellow"] if (wx // 18) % 2 else assets._shade(C["yellow"], 0.5), (wx, r.y + 10, 8, 8))
            door = pygame.Rect(0, 0, 12, 16)
            door.midbottom = (l["door"][0], r.bottom)
            pygame.draw.rect(surf, (30, 20, 16), door)
            ui.text(surf, l["label"], (r.centerx, r.bottom - 34), 16, C["white"], align="center")
        for sx in range(0, W, 53):  # stars
            surf.fill(C["white"], ((sx * 7) % W, (sx * 13) % 28 + 2, 1, 1))

    def _draw_player(self, surf):
        x, y = int(self.px), int(self.py)
        if assets.find("sprites/player.png"):
            img = assets.image("sprite", "player", (24, 32))
            if self.facing < 0:
                img = pygame.transform.flip(img, True, False)
            surf.blit(img, (x - 12, y - 32))
            return
        step = int(self.walk_t * 8) % 2
        pygame.draw.rect(surf, (0, 0, 0), (x - 6, y - 2, 12, 3))
        pygame.draw.rect(surf, (80, 120, 220), (x - 5, y - 16, 10, 10))        # body
        pygame.draw.rect(surf, (240, 200, 160), (x - 4, y - 24, 8, 8))        # head
        pygame.draw.rect(surf, (60, 40, 30), (x - 4, y - 25, 8, 3))           # hair
        surf.fill(C["bg"], (x + (1 if self.facing > 0 else -3), y - 21, 2, 2))
        pygame.draw.rect(surf, (40, 40, 60), (x - 4 + step, y - 6, 3, 6))
        pygame.draw.rect(surf, (40, 40, 60), (x + 1 - step, y - 6, 3, 6))

    def _draw_hud(self, surf):
        ui.text(surf, f"{self.run.today['name'].upper()} NIGHT", (8, 2), 20, C["yellow"])
        y = 2
        for ev in self.night["events"]:
            done = ev["id"] in self.run.night_done
            ui.text(surf, ("[x] " if done else "[ ] ") + self.locs[ev["at"]]["label"], (632, y), 16,
                    C["grey"] if done else C["white"], align="right")
            y += 14
        if not self.required_left():
            ui.text(surf, "Go home to sleep", (632, y), 16, C["yellow"], align="right")

    def _draw_card(self, surf):
        if not self.cards:
            return
        b = self.buttons.items[self.buttons.focus]
        r = ui.paper(surf, (396, 70, 232, 180))
        ui.text(surf, "FINE PRINT", (r.x + 8, r.y + 6), 8, C["ink"], "title")
        alt = self.cards.get(b.value)
        if alt:
            y = r.y + 24
            for dim, title, text in vocab.slip_rows(alt):
                ui.text(surf, title, (r.x + 8, y + 2), 16, C["ink_soft"])
                y = ui.text(surf, text, (r.x + 84, y), 20, C["ink"], width=r.w - 90) + 4
        else:
            msg = {"rejected_all": "Nothing is shared.", "unsure": "Nothing is shared for now. You can decide later.",
                   "keep": "Your stamp stays the same.", "deny": "Nothing is shared.", "hold": "Nothing is shared for now."}
            key = b.value[0] if isinstance(b.value, tuple) else b.value
            ui.text(surf, msg.get(key, ""), (r.x + 8, r.y + 26), 20, C["ink"], width=r.w - 16)
