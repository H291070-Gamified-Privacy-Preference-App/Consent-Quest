/** The REAL research-consent screen. Deliberately plain: one honest page, two equal buttons,
 *  nothing pre-selected, and a clear way to change your mind later. */
import { Ctx, fill } from "../engine/gfx";
import { GameEvent } from "../engine/input";
import { CONTENT } from "../content";
import { setConsent } from "../data/remote";
import { uploadEvent } from "../data/remote";
import { bannerResult } from "../intro/bannerResult";
import { C, W } from "../settings";
import * as ui from "../ui";
import { Scene } from "./scene";
import { TitleScene } from "./title";
import type { App } from "../app";

export class ResearchConsentScene extends Scene {
  id = "ResearchConsentScene";
  music = "title";
  pausable = false;
  buttons: ui.Buttons;
  c = CONTENT.researchConsent;

  constructor(app: App) {
    super(app);
    this.buttons = new ui.Buttons([
      new ui.Button([W / 2 - 300, 314, 290, 40], this.c.no, false, null, 20),
      new ui.Button([W / 2 + 10, 314, 290, 40], this.c.yes, true, null, 20),
    ], true);
    this.buttons.focus = -1 as any; // nothing pre-selected
  }

  handle(e: GameEvent) {
    if (e.type === "keydown" && (this.buttons.focus as number) < 0 && ["arrowleft", "arrowright", "a", "d"].includes(e.key)) {
      this.buttons.focus = ["arrowleft", "a"].includes(e.key) ? 0 : 1;
      return;
    }
    if (e.type === "keydown" && (this.buttons.focus as number) < 0) return;
    const b = this.buttons.handle(e);
    if (!b) return;
    setConsent(b.value);
    if (b.value) {
      const r = bannerResult();
      if (r) uploadEvent("consent_banner", r);
    }
    this.app.switch(new TitleScene(this.app, b.value ? "Thank you! You can change this any time in Settings." : "Okay. Everything stays on this device."));
  }

  draw(ctx: Ctx) {
    fill(ctx, [0, 0, 640, 360], [18, 20, 30]);
    const r = ui.paper(ctx, [40, 6, 560, 300]);
    ui.text(ctx, this.c.title.toUpperCase(), [r.centerx, r.y + 10], { size: 8, color: C.ink, kind: "title", align: "center" });
    let y = ui.text(ctx, this.c.intro, [r.x + 16, r.y + 26], { size: 16, color: C.ink, width: r.w - 32 }) + 4;
    for (const [head, body] of this.c.sections as [string, string][]) {
      ui.text(ctx, head, [r.x + 16, y], { size: 16, color: C.ink_soft });
      y = ui.text(ctx, body, [r.x + 120, y], { size: 16, color: C.ink, width: r.w - 136 }) + 3;
    }
    const items = this.buttons.items;
    items.forEach((b, i) => b.draw(ctx, i === this.buttons.focus));
  }
}
