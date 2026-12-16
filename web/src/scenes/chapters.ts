import * as assets from "../engine/assets";
import { Ctx } from "../engine/gfx";
import { GameEvent, isCancel } from "../engine/input";
import { chapters } from "../content";
import { educationLog } from "../data/local";
import { C, W } from "../settings";
import * as ui from "../ui";
import { Scene } from "./scene";
import { FINE_PRINT, finePrintWaiting, TitleScene } from "./title";
import type { App } from "../app";
import { EducationScene } from "./education";

export function completed() {
  return new Set(educationLog().map((r) => r.level));
}

export class ChapterSelect extends Scene {
  id = "ChapterSelect";
  music = "school";
  buttons: ui.Buttons;
  items = chapters();

  constructor(app: App) {
    super(app);
    const done = completed();
    const n = this.items.length;
    const h = n > 3 ? 44 : 46, step = n > 3 ? 50 : 56;
    const btns = this.items.map(([fname, d], i) => {
      let mark = done.has(d.level_id) ? "  [done]" : "";
      if (d.level_id === FINE_PRINT && finePrintWaiting()) mark = "  [NEW!]";
      return new ui.Button([120, 66 + i * step, 400, h], `Chapter ${i + 1}: ${d.title}${mark}`, fname, ui.NUM_KEYS[i], 20, d.tagline ?? null);
    });
    btns.push(new ui.Button([220, 66 + n * step, 200, 28], "Back", null));
    this.buttons = new ui.Buttons(btns);
  }

  handle(e: GameEvent) {
    const b = this.buttons.handle(e);
    if (isCancel(e) || (b && b.value === null)) this.app.switch(new TitleScene(this.app));
    else if (b) this.app.switch(new EducationScene(this.app, b.value));
  }

  draw(ctx: Ctx) {
    ctx.drawImage(assets.image("bg", "academy"), 0, 0, 640, 360);
    ui.dim(ctx, 140);
    ui.text(ctx, "THE ACADEMY", [W / 2, 24], { size: 16, color: C.yellow, kind: "title", align: "center" });
    ui.text(ctx, "Learn how data deals work, from both sides of the counter.", [W / 2, 44], { size: 20, align: "center" });
    this.buttons.draw(ctx);
  }
}
