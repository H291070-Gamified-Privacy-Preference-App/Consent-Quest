/** Pause menu, Settings, confirmation dialog and the in-game phone. */
import * as assets from "../engine/assets";
import * as audio from "../engine/audio";
import { Ctx, fill, rect } from "../engine/gfx";
import { GameEvent, isCancel, isConfirm, isKey } from "../engine/input";
import { Rect } from "../engine/rect";
import { wipe } from "../engine/storage";
import { download, exportZip } from "../data/local";
import { configured, consent, deleteRemote, setConsent } from "../data/remote";
import { prefs, savePrefs } from "../prefs";
import { C, W } from "../settings";
import * as ui from "../ui";
import { Overlay, Scene } from "./scene";
import type { App } from "../app";

// --- confirm -----------------------------------------------------------------------------
export class ConfirmOverlay extends Overlay {
  kind = "confirm";
  buttons: ui.Buttons;
  constructor(app: App, public title: string, public body: string, yes: string, no: string,
              public onYes: () => void, public danger = false) {
    super(app);
    this.buttons = new ui.Buttons([
      new ui.Button([W / 2 - 200, 250, 190, 32], no, "no", ui.NUM_KEYS[0]),
      new ui.Button([W / 2 + 10, 250, 190, 32], yes, "yes", ui.NUM_KEYS[1], 20, null, danger ? C.red : null),
    ], true);
  }
  handle(e: GameEvent) {
    if (isCancel(e) || isKey(e, "escape")) { this.close(); return; }
    const b = this.buttons.handle(e);
    if (!b) return;
    this.close();
    if (b.value === "yes") this.onYes();
  }
  draw(ctx: Ctx) {
    ui.dim(ctx, 190);
    const r = ui.box(ctx, [W / 2 - 230, 70, 460, 226], C.bg, this.danger ? C.red : C.yellow);
    ui.text(ctx, this.title, [r.centerx, r.y + 12], { size: 16, color: this.danger ? C.red : C.yellow, kind: "title", align: "center" });
    ui.text(ctx, this.body, [r.x + 20, r.y + 40], { size: 20, width: r.w - 40 });
    this.buttons.draw(ctx);
  }
}

// --- pause ---------------------------------------------------------------------------------
export class PauseOverlay extends Overlay {
  kind = "pause";
  buttons: ui.Buttons;
  constructor(app: App, private scene: Scene & { leave?: () => void }) {
    super(app);
    const items: [string, string][] = [["Resume", "resume"], ["Settings", "settings"]];
    if (scene.run) items.push(["Phone", "phone"]);
    if (scene.leave) items.push([scene.run || scene.leaveMessage.startsWith("Stopped") ? "Stop and go to the menu" : "Leave chapter", "leave"]);
    this.buttons = new ui.Buttons(items.map(([l, v], i) => new ui.Button([W / 2 - 120, 110 + i * 44, 240, 36], l, v, ui.NUM_KEYS[i])));
  }
  handle(e: GameEvent) {
    if (isKey(e, "escape") || isCancel(e)) { this.close(); return; }
    const b = this.buttons.handle(e);
    if (!b) return;
    this.close();
    if (b.value === "settings") this.app.openOverlay(new SettingsOverlay(this.app));
    else if (b.value === "phone") this.app.hooks.phone();
    else if (b.value === "leave") this.scene.leave!();
  }
  draw(ctx: Ctx) {
    ui.dim(ctx, 170);
    ui.box(ctx, [W / 2 - 150, 60, 300, 70 + this.buttons.length * 44], C.bg, C.yellow);
    ui.text(ctx, "PAUSED", [W / 2, 74], { size: 16, color: C.yellow, kind: "title", align: "center" });
    this.buttons.draw(ctx);
    if (this.scene.leaveMessage.includes("saved")) ui.text(ctx, "Everything you've answered so far is already saved.", [W / 2, 320], { size: 16, color: C.grey, align: "center" });
  }
}

// --- settings ---------------------------------------------------------------------------------
type Row = { id: string; label: string; kind: "slider" | "toggle" | "cycle" | "action"; get?: () => any; set?: (v: any) => void; help?: string; danger?: boolean };

const SPEEDS: [string, number][] = [["Slow", 25], ["Normal", 40], ["Fast", 80], ["Instant", 999]];

export class SettingsOverlay extends Overlay {
  kind = "settings";
  rows: Row[];
  focus = 0;
  rect = new Rect(W / 2 - 230, 4, 460, 352);
  rowRects: Rect[] = [];

  constructor(app: App) {
    super(app);
    const rows: Row[] = [
      { id: "master", label: "Master volume", kind: "slider", get: () => prefs.master, set: (v) => { prefs.master = v; } },
      { id: "music", label: "Music", kind: "slider", get: () => prefs.music, set: (v) => { prefs.music = v; } },
      { id: "sfx", label: "Sound effects", kind: "slider", get: () => prefs.sfx, set: (v) => { prefs.sfx = v; audio.sfx("select"); } },
      { id: "speed", label: "Text speed", kind: "cycle", get: () => SPEEDS.findIndex(([, s]) => s === prefs.textSpeed), set: (i) => { prefs.textSpeed = SPEEDS[i][1]; } },
      { id: "fullscreen", label: "Fullscreen", kind: "toggle", get: () => !!document.fullscreenElement, set: () => toggleFullscreen() },
      { id: "nights", label: "Skip night walks (Work a shift)", kind: "toggle", get: () => prefs.skipNights, set: (v) => { prefs.skipNights = v; },
        help: "Go straight from one day shift to the next. You'll miss the story and the night-time choices." },
    ];
    if (configured()) rows.push({ id: "share", label: "Share play data with research", kind: "toggle", get: () => !!consent()?.given, set: (v) => setConsent(v),
      help: "Turning this off stops all uploads from now on." });
    rows.push(
      { id: "download", label: "Download my data (.zip)", kind: "action" },
      { id: "reset", label: "Reset all saved data...", kind: "action", danger: true },
      { id: "back", label: "Back", kind: "action" },
    );
    this.rows = rows;
  }

  private change(row: Row, dir: number) {
    if (row.kind === "slider") row.set!(Math.round(Math.max(0, Math.min(1, row.get!() + dir * 0.1)) * 10) / 10);
    else if (row.kind === "cycle") { const i = Math.max(0, row.get!()); row.set!((i + dir + SPEEDS.length) % SPEEDS.length); }
    else if (row.kind === "toggle") row.set!(!row.get!());
    savePrefs();
    audio.sfx("move");
  }

  private activate(row: Row) {
    if (row.kind !== "action") { this.change(row, 1); return; }
    audio.sfx("select");
    if (row.id === "back") this.close();
    else if (row.id === "download") download("consent-quest-data.zip", exportZip());
    else if (row.id === "reset") {
      const remote = configured() && consent()?.given;
      this.app.openOverlay(new ConfirmOverlay(this.app, "RESET EVERYTHING?",
        "This deletes everything this game saved in this browser: your sessions, chapter progress, settings and player ID. The game will restart from the very beginning." +
        (remote ? " It also asks the research server to delete what you shared." : "") + " This can't be undone.",
        "Delete everything", "Cancel", () => void resetAll(), true));
    }
  }

  handle(e: GameEvent) {
    if (isKey(e, "escape") || isCancel(e)) { this.close(); return; }
    if (e.type === "keydown") {
      if (["arrowup", "w"].includes(e.key)) { this.focus = (this.focus + this.rows.length - 1) % this.rows.length; audio.sfx("move"); }
      else if (["arrowdown", "s"].includes(e.key)) { this.focus = (this.focus + 1) % this.rows.length; audio.sfx("move"); }
      else if (["arrowleft", "a"].includes(e.key) && this.rows[this.focus].kind !== "action") this.change(this.rows[this.focus], -1);
      else if (["arrowright", "d"].includes(e.key) && this.rows[this.focus].kind !== "action") this.change(this.rows[this.focus], 1);
      else if (isConfirm(e)) this.activate(this.rows[this.focus]);
      return;
    }
    if (e.type === "mousemove") this.rowRects.forEach((r, i) => { if (r.collidepoint(e.pos)) this.focus = i; });
    if (e.type === "mousedown") {
      const i = this.rowRects.findIndex((r) => r.collidepoint(e.pos));
      if (i < 0) { if (!this.rect.collidepoint(e.pos)) this.close(); return; }
      this.focus = i;
      const row = this.rows[i], r = this.rowRects[i];
      if (row.kind === "slider") {
        const sx = r.x + 230, sw = r.w - 250;
        if (e.pos[0] >= sx - 14) {
          row.set!(Math.round(Math.max(0, Math.min(1, (e.pos[0] - sx) / sw)) * 10) / 10);
          savePrefs();
          audio.sfx("move");
        }
      } else if (row.kind === "cycle") this.change(row, e.pos[0] < r.x + 230 + (r.w - 250) / 2 ? -1 : 1);
      else this.activate(row);
    }
  }

  draw(ctx: Ctx) {
    ui.dim(ctx, 180);
    const r = ui.box(ctx, this.rect, C.bg, C.yellow);
    ui.text(ctx, "SETTINGS", [r.centerx, r.y + 10], { size: 16, color: C.yellow, kind: "title", align: "center" });
    this.rowRects = [];
    let y = r.y + 32;
    this.rows.forEach((row, i) => {
      const h = row.kind === "action" ? 21 : 23;
      const rr = new Rect(r.x + 12, y, r.w - 24, h);
      this.rowRects.push(rr);
      const on = i === this.focus;
      if (on) { rect(ctx, rr, C.yellow, 1); ui.arrow(ctx, rr.x + 4, rr.centery); }
      const col = row.danger ? C.red : on ? C.yellow : C.white;
      ui.text(ctx, row.label, [rr.x + 14, rr.y + 2], { size: 20, color: col });
      const sx = rr.x + 230, sw = rr.w - 250;
      if (row.kind === "slider") {
        const v = row.get!();
        for (let k = 0; k < 10; k++) fill(ctx, [sx + k * (sw / 10) + 1, rr.y + 6, sw / 10 - 3, 11], k < Math.round(v * 10) ? (on ? C.yellow : C.white) : C.dark);
        ui.text(ctx, `${Math.round(v * 100)}%`, [rr.right - 6, rr.y + 2], { size: 16, color: C.grey, align: "right" });
      } else if (row.kind === "toggle") {
        const v = row.get!();
        ui.text(ctx, v ? "< ON >" : "< OFF >", [sx + sw / 2, rr.y + 2], { size: 20, color: v ? C.green : C.grey, align: "center" });
      } else if (row.kind === "cycle") {
        const i2 = Math.max(0, row.get!());
        ui.text(ctx, `< ${SPEEDS[i2][0]} >`, [sx + sw / 2, rr.y + 2], { size: 20, color: on ? C.yellow : C.white, align: "center" });
      }
      y += h + 2;
    });
    const help = this.rows[this.focus].help;
    ui.text(ctx, help ?? "Arrows to change, Z to select, X to close. M mutes any time.", [r.x + 16, y + 6], { size: 16, color: C.grey, width: r.w - 32 });
  }
}

export function toggleFullscreen() {
  if (document.fullscreenElement) void document.exitFullscreen();
  else void document.documentElement.requestFullscreen?.().catch(() => {});
}

async function resetAll() {
  if (configured() && consent()?.given) await deleteRemote();
  wipe();
  location.reload();
}

// --- phone -------------------------------------------------------------------------------------
const PHONE = new Rect(W / 2 - 92, 12, 184, 336);
const SCREEN = new Rect(PHONE.x + 8, PHONE.y + 26, PHONE.w - 16, PHONE.h - 52);

export class PhoneOverlay extends Overlay {
  kind = "phone";
  screen = "home";
  focus = 0;
  scroll = 0;
  iconRects: Rect[] = [];
  backRect = new Rect(SCREEN.x, SCREEN.bottom - 20, 60, 18);
  lightRect = new Rect(SCREEN.x + 30, SCREEN.y + 90, SCREEN.w - 60, 60);

  get shift() { return (this.app.scene as Scene).run!; }
  get phone() { return this.shift.phone; }

  private open(app: string) {
    audio.sfx("select");
    if (app === "settings") { this.app.openOverlay(new SettingsOverlay(this.app)); return; }
    this.screen = app;
    this.scroll = 0;
    this.phone.markRead(app);
  }

  private back() {
    audio.sfx("cancel");
    if (this.screen === "home") this.close();
    else this.screen = "home";
  }

  handle(e: GameEvent) {
    if (isKey(e, "escape", "p")) { this.close(); return; }
    if (isCancel(e)) { this.back(); return; }
    const apps = this.phone.apps();
    if (this.screen === "home") {
      if (e.type === "keydown") {
        const mv: Record<string, number> = { arrowleft: -1, a: -1, arrowright: 1, d: 1, arrowup: -2, w: -2, arrowdown: 2, s: 2 };
        if (e.key in mv) { this.focus = (this.focus + mv[e.key] + apps.length) % apps.length; audio.sfx("move"); }
        else if (isConfirm(e)) this.open(apps[this.focus].id);
        else { const n = ui.NUM_KEYS.indexOf(e.key); if (n >= 0 && n < apps.length) this.open(apps[n].id); }
      } else if (e.type === "mousemove") this.iconRects.forEach((r, i) => { if (r.collidepoint(e.pos)) this.focus = i; });
      else if (e.type === "mousedown") {
        const i = this.iconRects.findIndex((r) => r.collidepoint(e.pos));
        if (i >= 0) this.open(apps[i].id);
        else if (!PHONE.collidepoint(e.pos)) this.close();
      }
      return;
    }
    if (e.type === "mousedown") {
      if (this.backRect.collidepoint(e.pos)) { this.back(); return; }
      if (!PHONE.collidepoint(e.pos)) { this.close(); return; }
      if (this.screen === "flashlight" && this.lightRect.collidepoint(e.pos)) this.toggleLight();
      return;
    }
    if (e.type === "wheel") this.scroll = Math.max(0, this.scroll + Math.sign(e.dy));
    if (e.type === "keydown") {
      if (["arrowdown", "s"].includes(e.key)) this.scroll++;
      else if (["arrowup", "w"].includes(e.key)) this.scroll = Math.max(0, this.scroll - 1);
      else if (isConfirm(e) && this.screen === "flashlight") this.toggleLight();
    }
  }

  private toggleLight() {
    this.phone.flashlight = !this.phone.flashlight;
    audio.sfx("select");
  }

  draw(ctx: Ctx) {
    ui.dim(ctx, 140);
    fill(ctx, PHONE, [24, 24, 32]);
    rect(ctx, PHONE, C.grey, 2);
    fill(ctx, [PHONE.centerx - 16, PHONE.y + 8, 32, 4], C.dark);
    fill(ctx, SCREEN, [10, 12, 24]);
    ui.text(ctx, `${this.shift.today.name}`, [SCREEN.x + 4, SCREEN.y + 2], { size: 16, color: C.grey });
    ui.text(ctx, "P: close", [SCREEN.right - 4, SCREEN.y + 2], { size: 16, color: C.grey, align: "right" });
    if (this.screen === "home") this.drawHome(ctx);
    else {
      const app = this.phone.apps().find((a) => a.id === this.screen);
      ui.text(ctx, (app?.label ?? this.screen).toUpperCase(), [SCREEN.x + 6, SCREEN.y + 20], { size: 8, color: app?.color ?? C.white, kind: "title" });
      if (this.screen === "permissions") this.drawPermissions(ctx);
      else if (this.screen === "flashlight") this.drawFlashlight(ctx);
      else this.drawNotes(ctx, this.screen);
      ui.box(ctx, this.backRect, C.bg, C.white, 1);
      ui.text(ctx, "< Back", [this.backRect.x + 6, this.backRect.y + 1], { size: 16 });
    }
  }

  private drawHome(ctx: Ctx) {
    const apps = this.phone.apps();
    this.iconRects = [];
    apps.forEach((a, i) => {
      const cx = SCREEN.x + 14 + (i % 2) * 80, cy = SCREEN.y + 26 + Math.floor(i / 2) * 66;
      const r = new Rect(cx, cy, 72, 60);
      this.iconRects.push(r);
      const on = i === this.focus;
      if (on) rect(ctx, r, C.yellow, 1);
      fill(ctx, [r.centerx - 16, r.y + 6, 32, 32], a.color);
      rect(ctx, [r.centerx - 16, r.y + 6, 32, 32], C.bg, 2);
      ui.text(ctx, a.label.slice(0, 1), [r.centerx, r.y + 10], { size: 24, color: C.bg, align: "center" });
      ui.text(ctx, a.label, [r.centerx, r.y + 40], { size: 16, color: on ? C.yellow : C.white, align: "center" });
      const n = this.phone.unreadFor(a.id);
      if (n) {
        fill(ctx, [r.centerx + 10, r.y + 2, 14, 12], C.red);
        ui.text(ctx, String(n), [r.centerx + 17, r.y + 0], { size: 16, align: "center" });
      }
    });
    ui.text(ctx, "Arrows + Z to open", [SCREEN.centerx, SCREEN.bottom - 18], { size: 16, color: C.grey, align: "center" });
  }

  private drawNotes(ctx: Ctx, app: string) {
    const notes = this.phone.notes.filter((n) => n.app === app);
    const top = SCREEN.y + 34, bottom = SCREEN.bottom - 24;
    if (!notes.length) { ui.text(ctx, "Nothing here yet.", [SCREEN.x + 6, top + 4], { size: 16, color: C.grey }); return; }
    this.scroll = Math.min(this.scroll, notes.length - 1);
    let y = top;
    for (const n of notes.slice(this.scroll)) {
      const lines = ui.wrap(n.text, 16, SCREEN.w - 20);
      const h = 20 + lines.length * 16;
      if (y + h > bottom) break;
      if (app === "photos") {
        fill(ctx, [SCREEN.x + 6, y, SCREEN.w - 12, h], [40, 40, 52]);
        fill(ctx, [SCREEN.x + 10, y + 4, 24, 14], C.orange);
      } else rect(ctx, [SCREEN.x + 4, y, SCREEN.w - 8, h], C.dark, 1);
      ui.text(ctx, n.from, [SCREEN.x + (app === "photos" ? 40 : 8), y + 2], { size: 16, color: app === "calls" ? C.green : C.yellow });
      ui.text(ctx, n.when, [SCREEN.right - 8, y + 2], { size: 16, color: C.grey, align: "right" });
      ui.text(ctx, lines.join("\n"), [SCREEN.x + 8, y + 18], { size: 16 });
      y += h + 4;
    }
    if (notes.length > 1) ui.text(ctx, "Up/down to scroll", [SCREEN.right - 4, SCREEN.bottom - 18], { size: 16, color: C.grey, align: "right" });
  }

  private drawPermissions(ctx: Ctx) {
    const entries = Object.entries(this.phone.stamps);
    let y = SCREEN.y + 36;
    if (!entries.length) ui.text(ctx, "No apps have asked yet.", [SCREEN.x + 6, y], { size: 16, color: C.grey });
    for (const [app, stamp] of entries.slice(this.scroll)) {
      if (y > SCREEN.bottom - 40) break;
      ui.text(ctx, this.shift.apps[app].name, [SCREEN.x + 8, y], { size: 16 });
      ui.text(ctx, stamp.toUpperCase(), [SCREEN.right - 8, y], { size: 16, color: C.grey, align: "right" });
      y += 18;
    }
    ui.text(ctx, "Your current stamps. Some can change after you see what they did.", [SCREEN.x + 6, SCREEN.bottom - 58], { size: 16, color: C.grey, width: SCREEN.w - 12 });
  }

  private drawFlashlight(ctx: Ctx) {
    const on = this.phone.flashlight;
    const r = this.lightRect;
    fill(ctx, r, on ? [240, 240, 200] : C.dark);
    rect(ctx, r, C.white, 2);
    ui.text(ctx, on ? "ON" : "OFF", [r.centerx, r.y + 20], { size: 20, color: on ? C.bg : C.white, align: "center" });
    const st = this.phone.stamps.brightbeam;
    ui.text(ctx, "Works in town at night (F).", [SCREEN.x + 6, r.bottom + 10], { size: 16, color: C.grey, width: SCREEN.w - 12 });
    if (st) ui.text(ctx, `Location access: ${st.toUpperCase()}`, [SCREEN.x + 6, r.bottom + 30], { size: 16, color: C.grey, width: SCREEN.w - 12 });
    assets.missing; // keep import (icons may be added later)
  }
}
