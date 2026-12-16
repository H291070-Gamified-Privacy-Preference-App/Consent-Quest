/** Daytime: the Data Gate booth (Papers, Please-style). Port of game/scenes/booth.py.
 *  No-nudge rules: the four stamps are the same size and colour, always in the
 *  same place, make the same sound and get the same neutral reply. */
import * as assets from "../engine/assets";
import * as audio from "../engine/audio";
import { Ctx, clip, fill, line, rect } from "../engine/gfx";
import { GameEvent, isCancel, isConfirm, mouse } from "../engine/input";
import { Rect } from "../engine/rect";
import { C, W } from "../settings";
import { STAMP_WORD, ShiftRun } from "../shift";
import * as ui from "../ui";
import * as vocab from "../vocab";
import { Scene } from "./scene";
import { drawMenuButton, drawPhoneButton, menuClicked, phoneClicked } from "./hud";
import { TitleScene } from "./title";
import type { App } from "../app";
import { GateLogScene } from "./report";

const WINDOW = new Rect(12, 24, 178, 150);
const CARD = new Rect(12, 182, 178, 82);
const SLIP = new Rect(198, 24, 302, 240);
const STAMP_X = 508, STAMP_W = 116, STAMP_H = 50;

export function startShift(app: App) {
  app.switch(new BoothScene(app, new ShiftRun()));
}

export class BoothScene extends Scene {
  id = "BoothScene";
  music = "day";
  box = new ui.TextBox();
  queue: any[];
  total: number;
  req: any = null;
  scn: any = null;
  limits: any[] = [];
  idx = -1;
  lines: [string, string][];
  state = "briefing";
  stampButtons: ui.Buttons;
  limitButtons: ui.Buttons | null = null;
  buttons: ui.Buttons | ui.Button[] = [];
  helpI: number | null = null;
  mark: string | null = null;
  slide = 0;
  t0: number | null = null;
  rowRects: [Rect, string][] = [];

  constructor(app: App, public run: ShiftRun) {
    super(app);
    this.queue = run.queue();
    this.total = this.queue.length;
    this.lines = [...run.today.briefing];
    this.leaveMessage = "Shift stopped. Stamps so far are saved.";
    const defs: [string, string, string][] = [["ALLOW", "allow", "as asked"], ["LIMIT", "limit", "smaller deal"],
      ["DENY", "deny", "not this"], ["HOLD", "hold", "not sure yet"]];
    this.stampButtons = new ui.Buttons(defs.map(([label, value, sub], i) =>
      new ui.Button([STAMP_X, 24 + i * 58, STAMP_W, STAMP_H], label, value, ui.NUM_KEYS[i], 20, sub)));
    this.sayNextLine();
  }

  // --- flow ------------------------------------------------------------------
  private say(who: string, text: string) {
    const [name, face, voice] = this.run.speaker(who);
    this.box.set(name, text, face, voice);
  }

  private sayNextLine() {
    if (this.lines.length) { this.say(...this.lines.shift()!); return true; }
    return false;
  }

  private nextRequest() {
    this.idx++;
    this.mark = null;
    this.helpI = null;
    if (this.idx >= this.queue.length) {
      this.state = "closing";
      this.req = null;
      this.say("kit", "That's everyone for today. Nice work! Let's look at your gate log.");
      return;
    }
    this.req = this.queue[this.idx];
    this.scn = this.run.scenarioFor(this.req);
    this.limits = this.req.limits ?? [];
    this.state = "arrive";
    this.slide = 0;
    audio.sfx("slide");
  }

  private startTalk() {
    this.state = "talk";
    let say = this.req.say;
    if (this.req.returning) say = "Back again, as promised! " + say;
    this.say(this.req.app, say);
    this.stampButtons.items[1].enabled = this.limits.length > 0;
    this.stampButtons.focus = 0;
    this.t0 = null;
  }

  private stamp(stamp: string, limitId: string | null = null) {
    const rt = this.t0 !== null ? performance.now() - this.t0 : null;
    this.run.stamp(this.req, stamp, limitId, rt);
    this.mark = STAMP_WORD[stamp];
    audio.sfx("stamp");
    this.state = "stamped";
    this.buttons = [];
    this.say(this.req.app, this.run.campaign.default_replies[stamp]);
  }

  leave() { this.app.switch(new TitleScene(this.app, this.leaveMessage)); }

  // --- events ------------------------------------------------------------------
  handle(e: GameEvent) {
    if (phoneClicked(e)) { this.app.hooks.phone(); return; }
    if (menuClicked(e)) { this.app.hooks.pause(); return; }
    if (e.type === "keydown" && e.key === "tab" && this.req) {
      this.helpI = this.helpI === null ? 0 : (this.helpI + 1) % 5;
      return;
    }
    if (["briefing", "stamped", "closing"].includes(this.state)) {
      if (isConfirm(e) && this.box.advance()) {
        if (this.state === "briefing" && !this.sayNextLine()) this.nextRequest();
        else if (this.state === "stamped") { this.state = "leave"; this.slide = 0; }
        else if (this.state === "closing") this.app.switch(new GateLogScene(this.app, this.run));
      }
      return;
    }
    if (this.state === "talk") {
      if (!this.box.finished) { if (isConfirm(e)) this.box.advance(); return; }
      const b = this.stampButtons.handle(e);
      if (b) { if (b.value === "limit") this.openLimits(); else this.stamp(b.value); }
      return;
    }
    if (this.state === "limit") {
      if (isCancel(e)) { this.closeLimits(); return; }
      const b = this.limitButtons!.handle(e);
      if (b) { if (b.value === null) this.closeLimits(); else this.stamp("limit", b.value); }
    }
  }

  private openLimits() {
    this.state = "limit";
    const btns = this.limits.map((lim, i) => new ui.Button([132, 92 + i * 44, 376, 38], lim.label, lim.id, ui.NUM_KEYS[i], 20));
    btns.push(new ui.Button([132, 92 + this.limits.length * 44, 376, 30], "Back", null, null, 20));
    this.limitButtons = new ui.Buttons(btns);
    this.buttons = this.limitButtons;
  }

  private closeLimits() {
    audio.sfx("cancel");
    this.state = "talk";
    this.buttons = this.stampButtons;
  }

  update(dt: number) {
    this.box.update(dt);
    if (this.state === "arrive") {
      this.slide = Math.min(1, this.slide + dt * 2.5);
      if (this.slide >= 1) this.startTalk();
    } else if (this.state === "leave") {
      this.slide = Math.min(1, this.slide + dt * 3);
      if (this.slide >= 1) this.nextRequest();
    }
    if (this.state === "talk") {
      const ready = this.box.finished;
      for (const b of this.stampButtons) b.enabled = ready && (b.value !== "limit" || this.limits.length > 0);
      if (ready && this.t0 === null) this.t0 = performance.now();
      this.buttons = ready ? this.stampButtons : [];
    }
  }

  // --- drawing --------------------------------------------------------------------
  draw(ctx: Ctx) {
    ctx.drawImage(assets.image("bg", "booth"), 0, 0, 640, 360);
    const day = this.run.today;
    ui.text(ctx, `${day.name.toUpperCase()}  -  DAY ${this.run.day + 1}`, [16, 2], { size: 20, color: C.yellow });
    if (this.req) ui.text(ctx, `REQUEST ${this.idx + 1}/${this.total}`, [624, 2], { size: 20, color: C.grey, align: "right" });
    drawPhoneButton(ctx, this.run);
    drawMenuButton(ctx);
    this.drawWindow(ctx);
    if (this.req && this.state !== "arrive") { this.drawCard(ctx); this.drawSlip(ctx); }
    else {
      ui.paper(ctx, SLIP);
      ui.text(ctx, "Waiting for the next request...", [SLIP.centerx, SLIP.centery - 8], { size: 20, color: C.ink_soft, align: "center" });
    }
    for (const b of this.stampButtons) if (this.state !== "talk") b.enabled = false;
    this.stampButtons.draw(ctx);
    if (this.state === "limit") {
      ui.dim(ctx, 160);
      ui.box(ctx, [120, 56, 400, 52 + (this.limits.length + 1) * 44]);
      ui.text(ctx, "LIMIT: which smaller deal?", [W / 2, 64], { size: 20, color: C.yellow, align: "center" });
      this.limitButtons!.draw(ctx);
    }
    this.box.draw(ctx, this.state !== "talk" || !this.box.finished);
    this.drawHelp(ctx);
  }

  private drawWindow(ctx: Ctx) {
    fill(ctx, WINDOW, [20, 26, 52]);
    for (let i = 0; i < WINDOW.w; i += 20) fill(ctx, [WINDOW.x + i, WINDOW.bottom - 34, 14, 34], [30, 38, 70]);
    if (this.req) {
      const spr = assets.image("sprite", this.req.app);
      const t = this.slide;
      let x: number;
      if (this.state === "arrive") x = WINDOW.x - 100 + Math.floor((WINDOW.centerx - 48 - WINDOW.x + 100) * t);
      else if (this.state === "leave") x = WINDOW.centerx - 48 + Math.floor(WINDOW.w * t);
      else x = WINDOW.centerx - 48;
      clip(ctx, WINDOW, () => ctx.drawImage(spr, x, WINDOW.bottom - 104, 96, 96));
    }
    fill(ctx, [WINDOW.x, WINDOW.bottom - 10, WINDOW.w, 10], [90, 70, 50]);
    rect(ctx, WINDOW, C.white, 2);
  }

  private drawCard(ctx: Ctx) {
    const app = this.run.apps[this.req.app];
    ui.paper(ctx, CARD);
    ctx.drawImage(assets.image("face", this.req.app, [32, 32]), CARD.x + 6, CARD.y + 6, 32, 32);
    ui.text(ctx, app.name, [CARD.x + 44, CARD.y + 4], { size: 20, color: C.ink });
    ui.text(ctx, app.category.replace(/_/g, " "), [CARD.x + 44, CARD.y + 20], { size: 16, color: C.ink_soft });
    ui.text(ctx, app.blurb, [CARD.x + 6, CARD.y + 42], { size: 16, color: C.ink, width: CARD.w - 12 });
  }

  private drawSlip(ctx: Ctx) {
    const r = ui.paper(ctx, SLIP);
    const req = this.req;
    ui.text(ctx, "DATA REQUEST", [r.x + 8, r.y + 6], { size: 8, color: C.ink, kind: "title" });
    ui.text(ctx, `No. ${this.run.day + 1}-${String(this.idx + 1).padStart(2, "0")}`, [r.right - 8, r.y + 4], { size: 16, color: C.ink_soft, align: "right" });
    let y = ui.text(ctx, `Offer: ${req.pitch}`, [r.x + 8, r.y + 20], { size: 20, color: C.ink, width: r.w - 16 });
    line(ctx, C.paper_dark, [r.x + 6, y + 2], [r.right - 6, y + 2], 1);
    y += 6;
    this.rowRects = [];
    for (const [dim, title, text] of vocab.slipRows(req.request)) {
      const top = y;
      ctx.drawImage(assets.image("icon", `dim_${dim}`), r.x + 8, y + 2, 16, 16);
      ui.text(ctx, title, [r.x + 28, y + 2], { size: 16, color: C.ink_soft });
      y = ui.text(ctx, text, [r.x + 102, y], { size: 20, color: C.ink, width: r.w - 108 });
      this.rowRects.push([new Rect(r.x + 4, top, r.w - 8, y - top), dim]);
    }
    if (this.limits.length) {
      line(ctx, C.paper_dark, [r.x + 6, y + 2], [r.right - 6, y + 2], 1);
      y = ui.text(ctx, "Also accepts (LIMIT):", [r.x + 8, y + 4], { size: 16, color: C.ink_soft });
      for (const lim of this.limits) y = ui.text(ctx, `- ${lim.label}`, [r.x + 12, y], { size: 16, color: C.ink, width: r.w - 20 });
    } else ui.text(ctx, "No smaller deal offered.", [r.x + 8, y + 4], { size: 16, color: C.ink_soft });
    if (this.mark) this.drawMark(ctx, r);
  }

  private drawMark(ctx: Ctx, r: Rect) {
    assets.setFont(ctx, 16, "title");
    const tw = ctx.measureText(this.mark!).width;
    const pw = tw + 16, ph = 16 + 12;
    ctx.save();
    ctx.translate(r.centerx + 40, r.bottom - 40);
    ctx.rotate((-12 * Math.PI) / 180);
    ctx.globalAlpha = 215 / 255;
    rect(ctx, [-pw / 2, -ph / 2, pw, ph], [150, 40, 60], 3);
    ui.text(ctx, this.mark!, [0, -ph / 2 + 6], { size: 16, color: [150, 40, 60], kind: "title", align: "center" });
    ctx.restore();
  }

  private drawHelp(ctx: Ctx) {
    if (!this.req || !["talk", "stamped"].includes(this.state) || !this.rowRects.length || this.app.overlays.length) return;
    const m = mouse();
    let target: [Rect, string] | null = null;
    this.rowRects.forEach(([rc, dim], i) => { if (rc.collidepoint(m) || this.helpI === i) target = [rc, dim]; });
    if (!target) {
      if (this.state === "talk" && this.box.finished) {
        ui.text(ctx, "Point at a slip line", [STAMP_X + STAMP_W / 2, 246], { size: 16, color: C.grey, align: "center" });
        ui.text(ctx, "(or TAB) for help", [STAMP_X + STAMP_W / 2, 258], { size: 16, color: C.grey, align: "center" });
      }
      return;
    }
    const [rc, dim] = target as [Rect, string];
    rect(ctx, rc, C.orange, 1);
    const lines = ui.wrap(vocab.DIM_HELP[dim], 16, 290 - 12);
    const tip = new Rect(SLIP.x + 6, rc.bottom + 2, 290, 8 + 16 * lines.length);
    if (tip.bottom > 268) tip.bottom = rc.y - 2;
    ui.box(ctx, tip, C.bg, C.orange, 1);
    ui.text(ctx, lines.join("\n"), [tip.x + 6, tip.y + 3], { size: 16 });
  }
}
