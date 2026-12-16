import * as assets from "../engine/assets";
import { Ctx } from "../engine/gfx";
import { GameEvent } from "../engine/input";
import { educationLog, sessions } from "../data/local";
import { load } from "../engine/storage";
import { C, W } from "../settings";
import * as ui from "../ui";
import { Scene } from "./scene";
import type { App } from "../app";
import { ChapterSelect } from "./chapters";
import { startShift } from "./booth";
import { CalibrateScene } from "./calibrate";

export const FINE_PRINT = "edu_04_fine_print";

/** True once the player has done something else and the fine-print chapter is waiting. */
export function finePrintWaiting() {
  if (!load<any>("banner", null)) return false;
  const done = new Set(educationLog().map((r) => r.level));
  if (done.has(FINE_PRINT)) return false;
  return done.size > 0 || sessions().some((s) => s.finished);
}

export class TitleScene extends Scene {
  id = "TitleScene";
  music = "title";
  pausable = false;
  buttons: ui.Buttons;

  constructor(app: App, public message: string | null = null) {
    super(app);
    const x = W / 2 - 130, w = 260;
    const items: [string, string, string | null][] = [
      ["Learn", "learn", "Education: four story chapters"],
      ["Work a shift", "shift", "Play: guard your data gate"],
      ["Calibrate", "calibrate", "Preview: quick-fire questions"],
      ["Settings", "settings", null],
    ];
    this.buttons = new ui.Buttons(items.map(([label, value, sub], i) =>
      new ui.Button([x, 150 + i * 46, w, 38], label, value, ui.NUM_KEYS[i], 20, sub)));
  }

  handle(e: GameEvent) {
    const b = this.buttons.handle(e);
    if (!b) return;
    if (b.value === "learn") this.app.switch(new ChapterSelect(this.app));
    else if (b.value === "shift") startShift(this.app);
    else if (b.value === "calibrate") this.app.switch(new CalibrateScene(this.app));
    else this.app.hooks.settings();
  }

  draw(ctx: Ctx) {
    ctx.drawImage(assets.image("bg", "title"), 0, 0, 640, 360);
    ui.dim(ctx, 120);
    ui.text(ctx, "CONSENT QUEST", [W / 2 + 2, 52], { size: 24, color: C.dark, kind: "title", align: "center" });
    ui.text(ctx, "CONSENT QUEST", [W / 2, 50], { size: 24, color: C.yellow, kind: "title", align: "center" });
    ui.text(ctx, "Know the deal. Guard the gate. Find your lines.", [W / 2, 96], { size: 20, align: "center" });
    this.buttons.draw(ctx);
    if (finePrintWaiting()) {
      const blink = Math.floor(performance.now() / 500) % 2;
      ui.box(ctx, [W / 2 - 170, 118, 340, 22], C.bg, blink ? C.orange : C.yellow, 1);
      ui.text(ctx, "! 1 unread notice from Questoria Legal (see Learn)", [W / 2, 119], { size: 16, color: C.orange, align: "center" });
    }
    if (this.message) ui.text(ctx, this.message, [W / 2, 334], { size: 16, color: C.green, align: "center" });
    else ui.text(ctx, "Arrows + Z to choose   X back   Esc pause   M mute", [W / 2, 340], { size: 16, color: C.grey, align: "center" });
  }
}
