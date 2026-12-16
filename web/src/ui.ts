/** Pixel UI kit: text, boxes, keyboard/mouse button groups and the dialogue box (port of game/ui.py).
 *
 * Controls everywhere: arrow keys / WASD move, Z / Enter / Space confirm,
 * X / Backspace cancel, number keys pick a button directly, mouse and touch work too.
 */
import * as assets from "./engine/assets";
import * as audio from "./engine/audio";
import { Color, Ctx, css, fill, polygon, polyline, rect } from "./engine/gfx";
import { CONFIRM, GameEvent, NUM_KEYS } from "./engine/input";
import { Rect, RectLike } from "./engine/rect";
import { C, RGB, TEXT_SPEED } from "./settings";
import { prefs } from "./prefs";

export { NUM_KEYS };

export function wrap(text: string, size: number, width: number, kind: assets.FontKind = "body"): string[] {
  const lines: string[] = [];
  for (const para of String(text).split("\n")) {
    let cur = "";
    for (const word of para.split(" ")) {
      const trial = cur ? `${cur} ${word}` : word;
      if (assets.textWidth(trial, size, kind) <= width) cur = trial;
      else {
        if (cur) lines.push(cur);
        cur = word;
      }
    }
    lines.push(cur);
  }
  return lines;
}

type Align = "left" | "center" | "right";
interface TextOpts { size?: number; color?: Color; kind?: assets.FontKind; width?: number; align?: Align; gap?: number }

/** Draw (optionally wrapped) text; returns the y just below it. Line height = font size, like pygame. */
export function text(ctx: Ctx, s: string, pos: [number, number], o: TextOpts = {}): number {
  const size = o.size ?? 20, kind = o.kind ?? "body";
  let [x, y] = pos;
  const lines = o.width ? wrap(s, size, o.width, kind) : String(s).split("\n");
  assets.setFont(ctx, size, kind);
  ctx.fillStyle = css(o.color ?? C.white);
  ctx.textBaseline = "top";
  ctx.textAlign = o.align ?? "left";
  const dy = kind === "body" ? -Math.round(size * 0.05) : 0;
  for (const ln of lines) {
    ctx.fillText(ln, x, y + dy);
    y += size + (o.gap ?? 0);
  }
  return y;
}

export function box(ctx: Ctx, r: RectLike, fillC?: Color, border?: Color, width = 2): Rect {
  const R = Rect.from(r);
  fill(ctx, R, fillC ?? C.bg);
  rect(ctx, R, border ?? C.white, width);
  return R;
}

export function paper(ctx: Ctx, r: RectLike): Rect {
  const R = Rect.from(r);
  fill(ctx, R, C.paper);
  rect(ctx, R, C.paper_dark, 2);
  fill(ctx, [R.right - 3, R.y + 4, 2, R.h - 6], C.paper_dark);
  return R;
}

export function dim(ctx: Ctx, alpha = 150) {
  fill(ctx, [0, 0, 640, 360], [0, 0, 0, alpha]);
}

export function arrow(ctx: Ctx, x: number, y: number, color?: Color) {
  polygon(ctx, color ?? C.yellow, [[x, y - 4], [x + 5, y], [x, y + 4]]);
}

export class Button {
  rect: Rect;
  enabled = true;
  selected = false;
  visited = false;
  constructor(r: RectLike, public label: string, public value: any = null, public hotkey: string | null = null,
              public size = 20, public sub: string | null = null, public color: RGB | null = null) {
    this.rect = Rect.from(r);
  }

  draw(ctx: Ctx, focused = false) {
    const on = focused && this.enabled;
    const border = on || this.selected ? C.yellow : this.enabled ? C.white : C.dark;
    fill(ctx, this.rect, this.selected ? [60, 50, 10] : C.bg);
    rect(ctx, this.rect, border, 2);
    const col = !this.enabled ? C.grey : on ? C.yellow : this.color ?? C.white;
    const lines = wrap(this.label, this.size, this.rect.w - 22);
    const subH = this.sub ? 16 : 0;
    let y = this.rect.centery - Math.floor((lines.length * this.size + subH) / 2);
    for (const ln of lines) {
      text(ctx, ln, [this.rect.centerx, y], { size: this.size, color: col, align: "center" });
      y += this.size;
    }
    if (this.sub) text(ctx, this.sub, [this.rect.centerx, y], { size: 16, color: C.grey, align: "center" });
    const num = this.hotkey ? NUM_KEYS.indexOf(this.hotkey) : -1;
    if (num >= 0) text(ctx, String(num + 1), [this.rect.x + 4, this.rect.y + 1], { size: 16, color: C.grey });
    if (on) arrow(ctx, num < 0 ? this.rect.x + 4 : this.rect.x - 8, this.rect.centery);
    if (this.visited) {
      const cx = this.rect.right - 12, cy = this.rect.centery;
      polyline(ctx, C.green, [[cx - 4, cy], [cx - 1, cy + 3], [cx + 5, cy - 4]], 2);
    }
  }
}

/** A focusable group. handle() returns the activated Button or null. */
export class Buttons {
  focus = 0;
  constructor(public items: Button[] = [], public horizontal = false) { this.fix(); }
  [Symbol.iterator]() { return this.items[Symbol.iterator](); }
  get length() { return this.items.length; }

  private fix() {
    if (this.items.length && !this.items[this.focus % this.items.length].enabled) this.move(1, true);
  }

  move(d: number, quiet = false) {
    const n = this.items.length;
    for (let i = 0; i < n; i++) {
      this.focus = (((this.focus + d) % n) + n) % n;
      if (this.items[this.focus].enabled) break;
    }
    if (!quiet) audio.sfx("move");
  }

  handle(e: GameEvent): Button | null {
    if (!this.items.length) return null;
    if (e.type === "mousemove") {
      this.items.forEach((b, i) => { if (b.enabled && b.rect.collidepoint(e.pos)) this.focus = i; });
      return null;
    }
    if (e.type === "mousedown") {
      if (e.button !== 0) return null;
      for (let i = 0; i < this.items.length; i++) {
        const b = this.items[i];
        if (b.enabled && b.rect.collidepoint(e.pos)) { this.focus = i; return this.fire(b); }
      }
      return null;
    }
    if (e.type !== "keydown") return null;
    const back = this.horizontal ? ["arrowleft", "a"] : ["arrowup", "w"];
    const fwd = this.horizontal ? ["arrowright", "d"] : ["arrowdown", "s"];
    if (back.includes(e.key)) this.move(-1);
    else if (fwd.includes(e.key)) this.move(1);
    else if (CONFIRM.includes(e.key)) {
      const b = this.items[this.focus];
      return b.enabled ? this.fire(b) : null;
    } else {
      for (const b of this.items) {
        if (b.enabled && b.hotkey !== null && e.key === b.hotkey) {
          this.focus = this.items.indexOf(b);
          return this.fire(b);
        }
      }
    }
    return null;
  }

  private fire(b: Button) {
    audio.sfx("select");
    return b;
  }

  draw(ctx: Ctx) {
    this.fix();
    this.items.forEach((b, i) => b.draw(ctx, i === this.focus));
  }
}

/** Undertale-style box: optional face on the left, '* ' text, typewriter,
 *  automatic paging when text is longer than three lines. */
export class TextBox {
  rect: Rect;
  speaker = "";
  face: string | null = null;
  voice = 1;
  pages: string[][] = [[""]];
  page = 0;
  lines: string[] = [""];
  total = 0;
  shown = 0;
  private last = 0;

  constructor(r: RectLike = [8, 270, 624, 84]) {
    this.rect = Rect.from(r);
    this.set("", "");
  }

  set(speaker: string | null, s: string, face: string | null = null, voice = 1, star = true) {
    this.speaker = speaker ?? "";
    this.face = face;
    this.voice = voice;
    const left = face ? 64 : 12;
    const lines = wrap((star ? "* " : "") + String(s), 20, this.rect.w - left - 16);
    this.pages = [];
    for (let i = 0; i < lines.length; i += 3) this.pages.push(lines.slice(i, i + 3));
    if (!this.pages.length) this.pages = [[""]];
    this.page = 0;
    this.startPage();
  }

  private startPage() {
    this.lines = this.pages[this.page];
    this.total = this.lines.reduce((n, l) => n + l.length, 0);
    this.shown = 0;
    this.last = 0;
  }

  get done() { return this.shown >= this.total; }
  get finished() { return this.done && this.page === this.pages.length - 1; }
  skip() { this.shown = this.total; }

  /** Confirm pressed: finish typing, or turn the page. Returns true when the whole text is read. */
  advance(): boolean {
    if (!this.done) { this.skip(); return false; }
    if (this.page < this.pages.length - 1) { this.page++; this.startPage(); return false; }
    return true;
  }

  update(dt: number) {
    if (this.done) return;
    const speed = prefs.textSpeed >= 200 ? 1e9 : prefs.textSpeed || TEXT_SPEED;
    this.shown = Math.min(this.total, this.shown + dt * speed);
    if (Math.floor(this.shown / 2) > this.last) {
      this.last = Math.floor(this.shown / 2);
      audio.blip(this.voice);
    }
  }

  draw(ctx: Ctx, hint = true, now = performance.now()) {
    const r = box(ctx, this.rect);
    let x = r.x + 12;
    if (this.face) {
      ctx.drawImage(assets.image("face", this.face), r.x + 8, r.y + Math.floor((r.h - 48) / 2), 48, 48);
      x = r.x + 64;
    }
    if (this.speaker) {
      const label = this.speaker.toUpperCase();
      const tw = Math.ceil(assets.textWidth(label, 16));
      const tr = box(ctx, [r.x + 8, r.y - 9, tw + 10, 14], C.bg, C.yellow, 1);
      text(ctx, label, [tr.x + 5, tr.y - 1], { size: 16, color: C.yellow });
    }
    let left = Math.floor(this.shown);
    let y = r.y + 8;
    for (const ln of this.lines) {
      if (left <= 0) break;
      text(ctx, ln.slice(0, left), [x, y], { size: 20 });
      left -= ln.length;
      y += 20;
    }
    if (this.done && hint && Math.floor(now / 400) % 2) arrow(ctx, r.right - 14, r.bottom - 10);
  }
}
