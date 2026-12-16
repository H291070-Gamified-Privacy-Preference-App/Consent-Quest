/** Night: walk the town, make everyday choices, meet the consequences of your stamps
 *  (port of game/scenes/town.py). Web additions: click or tap to walk, the phone,
 *  and the BrightBeam flashlight (cosmetic only). */
import * as assets from "../engine/assets";
import * as audio from "../engine/audio";
import { Ctx, fill, polygon } from "../engine/gfx";
import { GameEvent, CONFIRM, held, isCancel, isConfirm } from "../engine/input";
import { Rect } from "../engine/rect";
import { Rng } from "../engine/rng";
import { C, H, W } from "../settings";
import { ShiftRun } from "../shift";
import * as ui from "../ui";
import * as vocab from "../vocab";
import { Scene } from "./scene";
import { drawMenuButton, drawPhoneButton, menuClicked, phoneClicked } from "./hud";
import { TitleScene } from "./title";
import type { App } from "../app";
import { ResultsScene } from "./results";
import { BoothScene } from "./booth";

const SPEED = 110;
const PLAYER: [number, number] = [14, 20];
type Step = [string, any];

export class TownScene extends Scene {
  id = "TownScene";
  music = "night";
  night: any;
  town: any;
  locs: Record<string, any> = {};
  px: number;
  py: number;
  box = new ui.TextBox();
  rng: Rng;
  pending: Record<string, Step[]> = {};
  script: Step[] = [];
  state = "walk";
  buttons: ui.Buttons | ui.Button[] = [];
  near: string | null = null;
  facing = 1;
  walkT = 0;
  lines: [string, string][] = [];
  prompt = "";
  cards = new Map<string, any>();
  t0 = 0;
  event: any;
  order: string[] = [];
  reviseC: any;
  target: { x: number; y: number; loc: string | null } | null = null;

  constructor(app: App, public run: ShiftRun) {
    super(app);
    this.leaveMessage = "Shift stopped. Choices so far are saved.";
    this.night = run.today.night;
    this.town = run.town;
    for (const l of this.town.locations) this.locs[l.id] = { ...l, rect: Rect.from(l.rect) };
    [this.px, this.py] = this.town.player_start;
    this.rng = new Rng(run.recorder.session_id + String(run.day));
    for (const k of Object.keys(this.locs)) this.pending[k] = [];
    for (const ev of this.night.events) this.pending[ev.at].push(["event", ev]);
    const start: Step[] = [];
    for (const c of run.consequences()) {
      if (c.at === "start") start.push(["conseq", c]);
      else this.pending[c.at].push(["conseq", c]);
    }
    this.play([["lines", this.night.intro ?? []], ...start]);
  }

  // --- script player ------------------------------------------------------------
  private play(steps: Step[]) {
    this.script.push(...steps);
    if (this.state === "walk") this.nextStep();
  }

  private nextStep() {
    while (this.script.length) {
      const [kind, obj] = this.script.shift()!;
      if (kind === "lines") {
        this.lines = [...obj];
        if (this.lines.length) { this.state = "talk"; this.say(...this.lines.shift()!); return; }
      } else if (kind === "conseq") {
        this.run.see(obj.id);
        this.run.phone.onConsequence(obj);
        if (obj.at === "start") audio.sfx("buzz");
        const steps: Step[] = [["lines", obj.lines]];
        if (obj.revise) steps.push(["revise", obj]);
        this.script.unshift(...steps);
      } else if (kind === "event") {
        this.script.unshift(["lines", obj.lines], ["choice", obj], ["lines", obj.after ?? []]);
      } else if (kind === "choice") { this.openChoice(obj); return; }
      else if (kind === "revise") { this.openRevise(obj); return; }
      else if (kind === "sleep") { this.openSleep(); return; }
    }
    this.state = "walk";
    this.buttons = [];
  }

  private say(who: string, text: string) {
    const [name, face, voice] = this.run.speaker(who);
    this.box.set(name, text, face, voice);
  }

  // --- choices -----------------------------------------------------------------------
  private key(v: any) { return JSON.stringify(v); }

  private menu(prompt: string, options: [string, any][], cards?: Map<string, any>) {
    this.prompt = prompt;
    this.cards = cards ?? new Map();
    const top = 70;
    this.buttons = new ui.Buttons(options.map(([label, value], i) => new ui.Button([16, top + i * 40, 368, 34], label, value, ui.NUM_KEYS[i], 20)));
    this.box.set("", prompt, null, 1, true);
    this.box.skip();
    this.t0 = performance.now();
  }

  private openChoice(ev: any) {
    this.state = "choice";
    this.event = ev;
    const alts = this.rng.shuffle([...ev.alternatives]);
    this.order = alts.map((a: any) => a.id);
    const opts: [string, any][] = alts.map((a: any) => [a.label, ["selected", a.id]]);
    opts.push([ev.reject, ["rejected_all", null]], [ev.unsure, ["unsure", null]]);
    this.menu(ev.prompt, opts, new Map(alts.map((a: any) => [this.key(["selected", a.id]), a])));
  }

  private openRevise(conseq: any) {
    this.state = "revise";
    const rid = conseq.revise;
    this.reviseC = conseq;
    const req = this.run.requests[rid];
    const cur = this.run.decisions[rid];
    const app = this.run.apps[req.app].name;
    const scn = this.run.scenarioFor(req);
    const opts: [string, any][] = [["Keep it as it is", ["keep", null]]];
    const cards = new Map<string, any>();
    opts.push(["Allow, as asked", ["allow", null]]);
    cards.set(this.key(["allow", null]), scn.alternatives[0]);
    (req.limits ?? []).forEach((lim: any, i: number) => {
      opts.push([`Limit: ${lim.label}`, ["limit", lim.id]]);
      cards.set(this.key(["limit", lim.id]), scn.alternatives[i + 1]);
    });
    opts.push(["Deny", ["deny", null]], ["Not sure", ["hold", null]]);
    this.menu(`Change your ${app} permission? (now: ${cur.stamp.toUpperCase()})`, opts, cards);
  }

  private openSleep() {
    this.state = "sleep";
    const word = this.run.lastDay ? "Sleep. The week is over." : "Sleep. Tomorrow is another shift.";
    this.menu("Go to bed?", [[word, "yes"], ["Not yet", "no"]]);
  }

  private pick(value: any) {
    const rt = performance.now() - this.t0;
    this.buttons = [];
    if (this.state === "choice") {
      const [outcome, choice] = value;
      this.run.nightChoice(this.event, outcome, choice, this.order, rt);
    } else if (this.state === "revise") {
      let [stamp, lim] = value;
      const rid = this.reviseC.revise;
      if (stamp === "keep") {
        const cur = this.run.decisions[rid];
        stamp = cur.stamp;
        lim = stamp === "limit" ? cur.choice.replace(/^limit_/, "") : null;
      }
      this.run.revise(rid, stamp, lim, rt, this.reviseC.id);
    } else if (this.state === "sleep" && value === "yes") { this.sleep(); return; }
    this.state = "walk";
    this.nextStep();
  }

  private sleep() {
    this.state = "leaving";
    audio.sfx("door");
    if (this.run.lastDay) {
      const profile = this.run.finish();
      this.app.switch(new ResultsScene(this.app, this.run.recorder, profile));
    } else {
      this.run.day += 1;
      this.app.switch(new BoothScene(this.app, this.run));
    }
  }

  // --- helpers -------------------------------------------------------------------------
  requiredLeft() {
    return this.night.events.filter((ev: any) => ev.required && !this.run.nightDone.has(ev.id));
  }

  private interact(locId: string) {
    this.target = null;
    const items = this.pending[locId];
    if (items.length) {
      this.pending[locId] = [];
      audio.sfx("door");
      this.play(items);
    } else if (locId === "home") {
      const left = this.requiredLeft();
      if (left.length) {
        const names = [...new Set(left.map((e: any) => this.locs[e.at].label))].sort().join(", ");
        this.play([["lines", [["you", `Not yet. I still want to stop by: ${names}.`]]]]);
      } else this.play([["sleep", null]]);
    } else this.play([["lines", [["you", "Nothing else here tonight."]]]]);
  }

  /** Used by the autoplay bot: jump to the next place worth visiting and interact. */
  autopilot() {
    const target = Object.keys(this.pending).find((k) => this.pending[k].length) ?? "home";
    [this.px, this.py] = this.locs[target].door;
    this.interact(target);
  }

  leave() { this.app.switch(new TitleScene(this.app, this.leaveMessage)); }

  // --- events ------------------------------------------------------------------------------
  handle(e: GameEvent) {
    if (phoneClicked(e)) { this.app.hooks.phone(); return; }
    if (menuClicked(e)) { this.app.hooks.pause(); return; }
    if (this.state === "talk") {
      if (isConfirm(e) && this.box.advance()) {
        if (this.lines.length) this.say(...this.lines.shift()!);
        else { this.state = "walk"; this.nextStep(); }
      }
      return;
    }
    if (["choice", "revise", "sleep"].includes(this.state)) {
      if (this.state === "sleep" && isCancel(e)) { this.pick("no"); return; }
      const b = (this.buttons as ui.Buttons).handle(e);
      if (b) this.pick(b.value);
      return;
    }
    if (this.state === "walk") {
      if (e.type === "keydown" && CONFIRM.includes(e.key) && this.near) this.interact(this.near);
      else if (e.type === "keydown" && e.key === "f" && this.hasFlashlight()) this.run.phone.flashlight = !this.run.phone.flashlight;
      else if (e.type === "mousedown" && e.button === 0) {
        // click a building to walk to its door and go in; click the ground to walk there
        for (const [k, l] of Object.entries(this.locs)) {
          if (l.rect.collidepoint(e.pos)) {
            if (this.dist(l) < 40) this.interact(k);
            else this.target = { x: l.door[0], y: l.door[1], loc: k };
            return;
          }
        }
        if (e.pos[1] > 24) this.target = { x: e.pos[0], y: e.pos[1], loc: null };
      }
    }
  }

  hasFlashlight() { return "d1_brightbeam" in this.run.decisions; }

  private dist(loc: any) {
    const dx = loc.door[0] - this.px, dy = loc.door[1] - this.py;
    return Math.sqrt(dx * dx + dy * dy);
  }

  private blocked(nx: number, ny: number) {
    const body = new Rect(nx - PLAYER[0] / 2, ny - 6, PLAYER[0], 6);
    return !(nx > 4 && nx < W - 4 && ny > 30 && ny < H - 4) || Object.values(this.locs).some((l: any) => l.rect.colliderect(body));
  }

  update(dt: number) {
    this.box.update(dt);
    if (this.state !== "walk" || this.app.overlays.length) return;
    const k = (a: string, b: string) => (held.has(a) || held.has(b) ? 1 : 0);
    let dx = k("arrowright", "d") - k("arrowleft", "a");
    let dy = k("arrowdown", "s") - k("arrowup", "w");
    if (dx || dy) this.target = null;
    else if (this.target) {
      const tx = this.target.x - this.px, ty = this.target.y - this.py;
      const d = Math.hypot(tx, ty);
      if (d < 3) {
        const loc = this.target.loc;
        this.target = null;
        if (loc) this.interact(loc);
      } else { dx = tx / d; dy = ty / d; }
    }
    if (dx || dy) {
      this.walkT += dt;
      if (dx) this.facing = Math.sign(dx);
      const n = Math.hypot(dx, dy);
      let moved = false;
      for (const ax of ["x", "y"]) {
        const d = ax === "x" ? dx : dy;
        if (!d) continue;
        const nx = this.px + (ax === "x" ? (SPEED * dt * d) / n : 0);
        const ny = this.py + (ax === "y" ? (SPEED * dt * d) / n : 0);
        if (!this.blocked(nx, ny)) { this.px = nx; this.py = ny; moved = true; }
      }
      if (!moved && this.target) this.target = null; // stuck against a wall
    }
    this.near = null;
    let best = 30;
    for (const [name, l] of Object.entries(this.locs)) {
      const d = this.dist(l);
      if (d < best) { this.near = name; best = d; }
    }
  }

  // --- drawing --------------------------------------------------------------------------
  draw(ctx: Ctx) {
    if (assets.has("bg", this.town.background)) {
      ctx.drawImage(assets.image("bg", this.town.background), 0, 0, 640, 360);
      for (const l of Object.values(this.locs) as any[])
        ui.text(ctx, l.label, [l.rect.centerx, l.rect.bottom + 1], { size: 16, align: "center" });
    } else this.drawPlaceholderTown(ctx);
    const now = performance.now();
    for (const [name, l] of Object.entries(this.locs) as [string, any][]) {
      if (this.pending[name].length || (name === "home" && !this.requiredLeft().length)) {
        const bob = Math.floor(now / 250) % 2;
        const x = l.rect.centerx, y = l.rect.y - 12 - bob;
        ui.box(ctx, [x - 6, y - 7, 12, 14], C.yellow, C.bg, 1);
        ui.text(ctx, name !== "home" || this.pending[name].length ? "!" : "z", [x, y - 9], { size: 20, color: C.bg, align: "center" });
      }
    }
    if (this.target) fill(ctx, [this.target.x - 2, this.target.y - 1, 4, 2], C.yellow);
    if (this.run.phone.flashlight) this.drawLight(ctx);
    this.drawPlayer(ctx);
    this.drawHud(ctx);
    drawPhoneButton(ctx, this.run);
    drawMenuButton(ctx);
    if (this.state === "walk" && this.near) {
      const l = this.locs[this.near];
      const r = ui.box(ctx, [W / 2 - 90, H - 24, 180, 18], C.bg, C.yellow, 1);
      ui.text(ctx, `Z: enter ${l.label}`, [r.centerx, r.y], { size: 16, color: C.yellow, align: "center" });
    } else if (this.state === "walk" && this.hasFlashlight()) {
      ui.text(ctx, "F: flashlight", [8, H - 18], { size: 16, color: C.grey });
    }
    if (["talk", "choice", "revise", "sleep"].includes(this.state)) {
      if (this.state !== "talk") {
        ui.dim(ctx, 120);
        if (this.buttons instanceof ui.Buttons) this.buttons.draw(ctx);
        this.drawCard(ctx);
      }
      this.box.draw(ctx, this.state === "talk");
    }
  }

  private drawLight(ctx: Ctx) {
    const x = this.px + this.facing * 8, y = this.py - 12;
    const g = ctx.createRadialGradient(x + this.facing * 40, y, 4, x + this.facing * 40, y, 70);
    g.addColorStop(0, "rgba(255,250,200,0.35)");
    g.addColorStop(1, "rgba(255,250,200,0)");
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(x + this.facing * 120, y - 50);
    ctx.lineTo(x + this.facing * 120, y + 50);
    ctx.closePath();
    ctx.fill();
  }

  private drawPlaceholderTown(ctx: Ctx) {
    fill(ctx, [0, 0, W, H], [14, 16, 34]);
    for (let y = 0; y < H; y += 40)
      for (let x = (Math.floor(y / 40) % 2) * 20; x < W; x += 40) fill(ctx, [x, y + 120, 18, 18], [20, 23, 46]);
    fill(ctx, [0, 120, W, 28], [34, 36, 58]);
    fill(ctx, [296, 120, 28, 120], [34, 36, 58]);
    fill(ctx, [324, 186, 316, 22], [34, 36, 58]);
    for (const l of Object.values(this.locs) as any[]) {
      const r: Rect = l.rect;
      const c = assets.col(l.id, 50, 90);
      if (l.id === "billboard") {
        for (const px of [r.x + 16, r.right - 20]) fill(ctx, [px, r.y + 30, 4, r.h - 30], [70, 60, 50]);
        fill(ctx, [r.x, r.y, r.w, 32], [230, 230, 210]);
        ui.box(ctx, [r.x, r.y, r.w, 32], [230, 230, 210], [90, 90, 120], 2);
        ui.text(ctx, "AD SPACE", [r.centerx, r.y + 8], { size: 16, color: [90, 90, 120], align: "center" });
        ui.text(ctx, l.label, [r.centerx, r.bottom - 14], { size: 16, align: "center" });
        continue;
      }
      fill(ctx, r, c);
      polygon(ctx, c.map((v) => Math.floor(v * 0.6)) as any, [[r.x - 4, r.y], [r.centerx, r.y - 14], [r.right + 4, r.y]]);
      for (let wx = r.x + 8; wx < r.right - 12; wx += 18)
        fill(ctx, [wx, r.y + 10, 8, 8], Math.floor(wx / 18) % 2 ? C.yellow : C.yellow.map((v) => Math.floor(v * 0.5)) as any);
      fill(ctx, [l.door[0] - 6, r.bottom - 16, 12, 16], [30, 20, 16]);
      ui.text(ctx, l.label, [r.centerx, r.bottom - 34], { size: 16, align: "center" });
    }
    for (let sx = 0; sx < W; sx += 53) fill(ctx, [(sx * 7) % W, ((sx * 13) % 28) + 2, 1, 1], C.white);
  }

  private drawPlayer(ctx: Ctx) {
    const x = Math.floor(this.px), y = Math.floor(this.py);
    if (assets.has("sprite", "player")) {
      const img = assets.image("sprite", "player", [24, 32]);
      assets.blit(ctx, img, x - 12, y - 32, 24, 32, this.facing < 0);
      return;
    }
    const step = Math.floor(this.walkT * 8) % 2;
    fill(ctx, [x - 6, y - 2, 12, 3], [0, 0, 0]);
    fill(ctx, [x - 5, y - 16, 10, 10], [80, 120, 220]);
    fill(ctx, [x - 4, y - 24, 8, 8], [240, 200, 160]);
    fill(ctx, [x - 4, y - 25, 8, 3], [60, 40, 30]);
    fill(ctx, [x + (this.facing > 0 ? 1 : -3), y - 21, 2, 2], C.bg);
    fill(ctx, [x - 4 + step, y - 6, 3, 6], [40, 40, 60]);
    fill(ctx, [x + 1 - step, y - 6, 3, 6], [40, 40, 60]);
  }

  private drawHud(ctx: Ctx) {
    ui.text(ctx, `${this.run.today.name.toUpperCase()} NIGHT`, [8, 2], { size: 20, color: C.yellow });
    let y = 2;
    for (const ev of this.night.events) {
      const done = this.run.nightDone.has(ev.id);
      ui.text(ctx, (done ? "[x] " : "[ ] ") + this.locs[ev.at].label, [632, y], { size: 16, color: done ? C.grey : C.white, align: "right" });
      y += 14;
    }
    if (!this.requiredLeft().length) ui.text(ctx, "Go home to sleep", [632, y], { size: 16, color: C.yellow, align: "right" });
  }

  private drawCard(ctx: Ctx) {
    if (!this.cards.size && this.state !== "choice" && this.state !== "revise") return;
    const b = (this.buttons as ui.Buttons).items?.[(this.buttons as ui.Buttons).focus];
    if (!b || this.state === "sleep") return;
    const r = ui.paper(ctx, [396, 70, 232, 180]);
    ui.text(ctx, "FINE PRINT", [r.x + 8, r.y + 6], { size: 8, color: C.ink, kind: "title" });
    const alt = this.cards.get(this.key(b.value));
    if (alt) {
      let y = r.y + 24;
      for (const [, title, text] of vocab.slipRows(alt)) {
        ui.text(ctx, title, [r.x + 8, y + 2], { size: 16, color: C.ink_soft });
        y = ui.text(ctx, text, [r.x + 84, y], { size: 20, color: C.ink, width: r.w - 90 }) + 4;
      }
    } else {
      const msg: Record<string, string> = { rejected_all: "Nothing is shared.", unsure: "Nothing is shared for now. You can decide later.",
        keep: "Your stamp stays the same.", deny: "Nothing is shared.", hold: "Nothing is shared for now." };
      const key = Array.isArray(b.value) ? b.value[0] : b.value;
      ui.text(ctx, msg[key] ?? "", [r.x + 8, r.y + 26], { size: 20, color: C.ink, width: r.w - 16 });
    }
  }
}
