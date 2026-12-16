/** End-of-shift gate log, the first-read archetype after day 1, and the choice to skip the night. */
import * as assets from "../engine/assets";
import * as audio from "../engine/audio";
import { Ctx } from "../engine/gfx";
import { GameEvent } from "../engine/input";
import { prefs } from "../prefs";
import { C, W } from "../settings";
import { STAMP_WORD, ShiftRun } from "../shift";
import * as ui from "../ui";
import { Scene } from "./scene";
import { drawMenuButton, drawPhoneButton, menuClicked, phoneClicked } from "./hud";
import { TitleScene } from "./title";
import type { App } from "../app";
import { TownScene } from "./town";
import { ResultsScene } from "./results";
import { BoothScene } from "./booth";

export class GateLogScene extends Scene {
  id = "GateLogScene";
  music = "report";
  rows: [string, string, string][] = [];
  arch: any = null;
  page = 0;
  buttons: ui.Buttons;

  constructor(app: App, public run: ShiftRun) {
    super(app);
    this.leaveMessage = "Shift stopped. Stamps so far are saved.";
    const day = run.day + 1;
    for (const ob of run.recorder.observations) {
      const ext = ob.scenario.ext ?? {};
      if (ext.phase === "day" && ext.day === day) {
        const req = run.requests[ob.scenario.setting.narrative_id];
        let label = "";
        if (ext.stamp === "limit") {
          const lim = ob.response.choice.replace(/^limit_/, "");
          label = req.limits.find((l: any) => l.id === lim).label;
        }
        this.rows.push([run.apps[req.app].name, STAMP_WORD[ext.stamp], label]);
      }
    }
    this.arch = day === 1 ? run.endDayOne() : null;
    this.buttons = this.makeButtons();
  }

  private lastPage() { return !this.arch || this.page === 1; }

  private makeButtons() {
    if (!this.lastPage()) return new ui.Buttons([new ui.Button([W / 2 - 110, 318, 220, 32], "Continue", "go")]);
    const last = this.run.lastDay;
    const b = new ui.Buttons([
      new ui.Button([W / 2 - 230, 318, 220, 32], "Walk into town tonight", "night", ui.NUM_KEYS[0], 20),
      new ui.Button([W / 2 + 10, 318, 220, 32], last ? "Skip to my profile" : "Skip to the next shift", "skip", ui.NUM_KEYS[1], 20),
    ], true);
    if (prefs.skipNights) b.focus = 1;
    return b;
  }

  leave() { this.app.switch(new TitleScene(this.app, this.leaveMessage)); }

  handle(e: GameEvent) {
    if (phoneClicked(e)) { this.app.hooks.phone(); return; }
    if (menuClicked(e)) { this.app.hooks.pause(); return; }
    const b = this.buttons.handle(e);
    if (!b) return;
    if (b.value === "go") { this.page = 1; this.buttons = this.makeButtons(); return; }
    if (b.value === "night") { this.app.switch(new TownScene(this.app, this.run)); return; }
    // skip the night: nothing is recorded for it, and the profile notes which nights were skipped
    this.run.skipNight();
    audio.sfx("door");
    if (this.run.lastDay) {
      const profile = this.run.finish();
      this.app.switch(new ResultsScene(this.app, this.run.recorder, profile));
    } else {
      this.run.day += 1;
      this.app.switch(new BoothScene(this.app, this.run));
    }
  }

  draw(ctx: Ctx) {
    ctx.drawImage(assets.image("bg", "booth"), 0, 0, 640, 360);
    ui.dim(ctx, 170);
    if (this.page === 0) {
      const r = ui.paper(ctx, [100, 16, 440, 292]);
      ui.text(ctx, `GATE LOG - ${this.run.today.name.toUpperCase()}`, [r.centerx, r.y + 10], { size: 8, color: C.ink, kind: "title", align: "center" });
      let y = r.y + 30;
      for (const [name, word, label] of this.rows) {
        ui.text(ctx, name, [r.x + 16, y], { size: 20, color: C.ink });
        ui.text(ctx, word, [r.x + 150, y], { size: 20, color: [150, 40, 60] });
        y = label ? ui.text(ctx, label, [r.x + 240, y + 2], { size: 16, color: C.ink_soft, width: r.w - 256 }) : y + 20;
        y += 4;
      }
      ui.text(ctx, "No score, no pay docked: every stamp is a fair answer.", [r.centerx, r.bottom - 22], { size: 16, color: C.ink_soft, align: "center" });
    } else {
      const a = this.arch;
      const r = ui.box(ctx, [80, 30, 480, 270], C.bg, C.yellow);
      ctx.drawImage(assets.image("icon", `arch_${a.id}`, [64, 64]), r.centerx - 32, r.y + 16, 64, 64);
      ui.text(ctx, "First read on you:", [r.centerx, r.y + 88], { size: 20, color: C.grey, align: "center" });
      ui.text(ctx, a.name.toUpperCase(), [r.centerx, r.y + 112], { size: 16, color: C.yellow, kind: "title", align: "center" });
      ui.text(ctx, a.description, [r.x + 24, r.y + 146], { size: 20, width: r.w - 48 });
      ui.text(ctx, "Two more shifts will sharpen this picture.", [r.centerx, r.bottom - 28], { size: 16, color: C.grey, align: "center" });
    }
    drawPhoneButton(ctx, this.run);
    drawMenuButton(ctx);
    this.buttons.draw(ctx);
  }
}
