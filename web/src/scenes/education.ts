/** Visual-novel engine for education chapters (port of game/scenes/education.py).
 *
 * Node types: say, choice, reveal, toggle, lesson, end, plus (web build) branch.
 *   branch   {"if": "var", "then": "node_id", "else": "node_id"}   jumps on a truthy var
 *   reveal   may use "items_from": "<var>" to build its items at run time
 * Any node may set "bg", "music", "hud" and "set". Text can use {var} placeholders.
 */
import * as assets from "../engine/assets";
import * as audio from "../engine/audio";
import { Ctx, line } from "../engine/gfx";
import { GameEvent, isConfirm } from "../engine/input";
import { chapter } from "../content";
import { appendEducation } from "../data/local";
import { uploadEvent } from "../data/remote";
import { now } from "../records";
import { C, W } from "../settings";
import * as ui from "../ui";
import { Scene } from "./scene";
import { drawMenuButton, menuClicked } from "./hud";
import { bannerVars } from "../intro/bannerResult";
import type { App } from "../app";
import { ChapterSelect } from "./chapters";

const COL_X = 136, COL_W = 488;

export class EducationScene extends Scene {
  id = "EducationScene";
  script: any;
  nodes: any[];
  index: Record<string, number> = {};
  chars: Record<string, any>;
  vars: Record<string, any>;
  bg: string;
  hud: Record<string, string> = {};
  sprite: string | null = null;
  box = new ui.TextBox();
  detail: any = null;
  continueBtn: ui.Button | null = null;
  buttons: ui.Buttons | ui.Button[] = [];
  i = 0;
  node: any;
  mode = "say";
  after: any = null;
  queue: [string | null, string][] = [];
  items: any[] = [];
  private bannerKeys = new Set<string>();

  constructor(app: App, public file: string) {
    super(app);
    this.script = chapter(file);
    this.nodes = this.script.nodes;
    this.nodes.forEach((n, i) => { if ("id" in n) this.index[n.id] = i; });
    this.chars = this.script.characters ?? {};
    const bv = bannerVars();
    this.bannerKeys = new Set(Object.keys(bv));
    this.vars = { ...(this.script.vars ?? {}), ...bv };
    this.bg = this.script.start_bg ?? "academy";
    this.music = this.script.music ?? "school";
    this.leaveMessage = "";
    this.goto(0);
  }

  // --- flow ----------------------------------------------------------------
  fmt(text: any) {
    return String(text).replace(/\{(\w+)\}/g, (m, k) => (k in this.vars ? String(this.vars[k]) : m));
  }

  say(speaker: string | null, text: string) {
    const ch = speaker ? this.chars[speaker] ?? {} : {};
    this.sprite = speaker ? ch.sprite ?? speaker : null;
    this.box.set(ch.name ?? speaker ?? "", this.fmt(text), speaker ? ch.face ?? speaker : null, ch.voice ?? 1);
  }

  apply(changes: Record<string, number> | undefined) {
    for (const [k, v] of Object.entries(changes ?? {})) this.vars[k] = (this.vars[k] ?? 0) + v;
  }

  goto(target: string | number) {
    this.i = typeof target === "string" ? this.index[target] : target;
    const node = (this.node = this.nodes[this.i]);
    if (node.type === "branch") {
      this.goto(this.vars[node.if] ? node.then : node.else ?? this.i + 1);
      return;
    }
    this.bg = node.bg ?? this.bg;
    if ("music" in node) audio.music(node.music);
    this.hud = node.hud ?? this.hud;
    this.apply(node.set);
    this.mode = node.type;
    this.buttons = [];
    this.continueBtn = null;
    const spk = node.speaker ?? null;
    if (this.mode === "say") this.say(spk, node.text);
    else if (this.mode === "choice") {
      this.say(spk, node.prompt);
      this.buttons = new ui.Buttons(this.column(node.options.map((o: any) => this.fmt(o.text)), COL_W, 36, 16, 262, 8, true));
    } else if (this.mode === "reveal") {
      this.say(spk, node.prompt);
      this.detail = null;
      this.items = node.items_from ? (this.vars[node.items_from] as any[]) ?? [] : node.items;
      if (!this.items.length) this.items = node.items_empty ?? [{ label: "(nothing)", detail: "Nothing to show here." }];
      const n = this.items.length;
      const h = n > 7 ? 24 : n > 5 ? 30 : 42, gap = n > 7 ? 3 : n > 5 ? 4 : 6;
      const items = this.column(this.items.map((it: any) => this.fmt(it.label)), 244, h, 16, 262, gap, false, n > 5 ? 16 : 20);
      this.continueBtn = new ui.Button([392, 222, 232, 32], "Continue", "continue");
      this.continueBtn.enabled = false;
      this.buttons = new ui.Buttons([...items, this.continueBtn]);
    } else if (this.mode === "toggle") {
      this.say(spk, node.prompt);
      const opts = this.column(node.options.map((o: any) => this.fmt(o.text)), COL_W, 34, 16, 226);
      this.continueBtn = new ui.Button([COL_X + COL_W - 160, 230, 160, 30], "Confirm", "confirm");
      this.continueBtn.enabled = false;
      this.buttons = new ui.Buttons([...opts, this.continueBtn]);
    } else if (this.mode === "lesson") {
      this.sprite = null;
      audio.sfx("reveal");
      this.continueBtn = new ui.Button([W / 2 - 80, 318, 160, 32], "Continue", "continue");
      this.buttons = new ui.Buttons([this.continueBtn]);
    } else if (this.mode === "end") this.finish();
  }

  advance(target?: any) {
    target = target ?? this.node.next;
    this.goto(target !== undefined && target !== null ? target : this.i + 1);
  }

  feedback(lines: [string | null, string][], target: any) {
    lines = lines.filter(([, t]) => t);
    this.after = target;
    this.queue = lines;
    this.buttons = [];
    if (!lines.length) { this.advance(target); return; }
    this.mode = "feedback";
    this.say(...this.queue.shift()!);
  }

  finish() {
    const rec = { level: this.script.level_id, completed_at: now(), vars: this.plainVars() };
    appendEducation(rec); // not part of the contract
    uploadEvent("education_complete", rec);
    this.app.switch(new ChapterSelect(this.app));
  }

  private plainVars() {
    const out: Record<string, any> = {};
    for (const [k, v] of Object.entries(this.vars)) if (typeof v !== "object" && !this.bannerKeys.has(k)) out[k] = v;
    return out;
  }

  private column(labels: string[], w = COL_W, h = 36, top = 16, bottom = 262, gap = 8, hotkeys = false, size = 20) {
    const total = labels.length * h + (labels.length - 1) * gap;
    let y = top + Math.max(0, Math.floor((bottom - top - total) / 2));
    return labels.map((t, n) => {
      const b = new ui.Button([COL_X, y, w, h], t, n, hotkeys ? ui.NUM_KEYS[n] : null, size);
      y += h + gap;
      return b;
    });
  }

  leave() {
    this.app.switch(new ChapterSelect(this.app));
  }

  // --- events -------------------------------------------------------------------
  handle(e: GameEvent) {
    if (this.mode !== "lesson" && menuClicked(e, 296)) { this.app.hooks.pause(); return; }
    if (this.mode === "say" || this.mode === "feedback") {
      if (isConfirm(e) && this.box.advance()) {
        if (this.mode === "feedback" && this.queue.length) this.say(...this.queue.shift()!);
        else if (this.mode === "feedback") this.advance(this.after);
        else this.advance();
      }
      return;
    }
    if (["choice", "reveal", "toggle"].includes(this.mode) && !this.box.finished) {
      if (isConfirm(e)) {
        this.box.advance();
        if (e.type === "keydown") return;
      }
    }
    const node = this.node;
    const b = (this.buttons as ui.Buttons).handle ? (this.buttons as ui.Buttons).handle(e) : null;
    if (!b) return;
    if (this.mode === "choice") {
      const opt = node.options[b.value];
      this.apply(opt.set);
      const spk = opt.feedback_speaker ?? node.speaker ?? null;
      this.feedback([[spk, opt.feedback]], opt.next ?? node.next);
    } else if (this.mode === "reveal") {
      if (b === this.continueBtn) { this.advance(); return; }
      b.visited = true;
      this.detail = this.items[b.value];
      audio.sfx("reveal");
      this.continueBtn!.enabled = [...(this.buttons as ui.Buttons)].filter((x) => x !== this.continueBtn).every((x) => x.visited);
    } else if (this.mode === "toggle") {
      const opts = [...(this.buttons as ui.Buttons)].filter((x) => x !== this.continueBtn);
      if (b === this.continueBtn) {
        const picked = opts.filter((x) => x.selected).map((x) => node.options[x.value]);
        for (const opt of picked) this.apply(opt.set);
        const spk = node.speaker ?? null;
        const lines: [string | null, string][] = picked.map((o: any) => [spk, `${o.text}: ${o.feedback ?? ""}`]);
        lines.push([spk, node.after]);
        this.feedback(lines, node.next);
        return;
      }
      const count = opts.filter((x) => x.selected).length;
      if (b.selected || count < (node.max ?? 1)) b.selected = !b.selected;
      this.continueBtn!.enabled = opts.filter((x) => x.selected).length === (node.max ?? 1);
    } else if (this.mode === "lesson") this.advance();
  }

  update(dt: number) { this.box.update(dt); }

  // --- drawing ------------------------------------------------------------------
  draw(ctx: Ctx) {
    ctx.drawImage(assets.image("bg", this.bg), 0, 0, 640, 360);
    if (this.sprite && this.mode !== "lesson") ctx.drawImage(assets.image("sprite", this.sprite), 20, 266 - 96, 96, 96);
    if (this.mode === "lesson") this.drawLesson(ctx);
    else {
      if (this.mode === "reveal") this.drawReveal(ctx);
      if ((this.buttons as ui.Buttons).draw) (this.buttons as ui.Buttons).draw(ctx);
      this.box.draw(ctx, this.mode === "say" || this.mode === "feedback");
    }
    this.drawHud(ctx);
    if (this.mode !== "lesson") drawMenuButton(ctx, 296);
  }

  private drawReveal(ctx: Ctx) {
    const r = ui.paper(ctx, [392, 30, 232, 184]);
    if (this.detail) {
      const y = ui.text(ctx, this.fmt(this.detail.label), [r.x + 8, r.y + 6], { size: 16, color: C.ink_soft, width: r.w - 16 });
      const size = this.fmt(this.detail.detail).length > 220 ? 16 : 20;
      ui.text(ctx, this.fmt(this.detail.detail), [r.x + 8, y + 6], { size, color: C.ink, width: r.w - 16 });
    } else ui.text(ctx, "Pick an item on the left.", [r.x + 8, r.y + 6], { size: 20, color: C.ink_soft, width: r.w - 16 });
  }

  private drawLesson(ctx: Ctx) {
    ui.dim(ctx, 170);
    const r = ui.paper(ctx, [40, 12, 560, 296]);
    const y = ui.text(ctx, this.fmt(this.node.title).toUpperCase(), [r.centerx, r.y + 12], { size: 8, color: C.ink, kind: "title", align: "center" });
    line(ctx, C.orange, [r.x + 40, y + 5], [r.right - 40, y + 5], 2);
    const body = this.fmt(this.node.body);
    ui.text(ctx, body, [r.x + 20, y + 12], { size: body.length > 520 ? 16 : 20, color: C.ink, width: r.w - 40 });
    (this.buttons as ui.Buttons).draw(ctx);
  }

  private drawHud(ctx: Ctx) {
    const entries = Object.entries(this.hud);
    if (!entries.length) return;
    const lines = entries.map(([v, label]) => `${label}: ${this.vars[v] ?? 0}`);
    const w = Math.max(...lines.map((l) => assets.textWidth(l, 20))) + 16;
    const r = ui.box(ctx, [W - w - 8, 4, w, 6 + 18 * lines.length], C.bg, C.yellow);
    ui.text(ctx, lines.join("\n"), [r.x + 8, r.y + 2], { size: 20, color: C.yellow, gap: -2 });
  }
}
