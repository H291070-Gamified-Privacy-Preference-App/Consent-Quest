import * as assets from "../engine/assets";
import { Ctx, fill } from "../engine/gfx";
import { GameEvent } from "../engine/input";
import { Rect } from "../engine/rect";
import { download, exportZip } from "../data/local";
import { queueSize, sharing } from "../data/remote";
import type { SessionRecorder } from "../records";
import { C, W } from "../settings";
import * as ui from "../ui";
import * as vocab from "../vocab";
import { Scene } from "./scene";
import { TitleScene } from "./title";
import type { App } from "../app";
import { startShift } from "./booth";

/** Most confident, strongest features in one direction (one per label). */
export function topFeatures(features: Record<string, any>, positive: boolean, k = 4): [string, any][] {
  const items = Object.entries(features).filter(([, v]) => (positive ? v.weight > 0 : v.weight < 0));
  items.sort((a, b) => Math.abs(b[1].weight) * (b[1].confidence ?? 0) - Math.abs(a[1].weight) * (a[1].confidence ?? 0));
  const seen = new Set<string>(), out: [string, any][] = [];
  for (const [f, v] of items) {
    const label = vocab.featureLabel(f);
    if (!seen.has(label)) { seen.add(label); out.push([label, v]); }
    if (out.length === k) break;
  }
  return out;
}

export class ResultsScene extends Scene {
  id = "ResultsScene";
  music = "report";
  protect: [string, any][];
  ok: [string, any][];
  buttons: ui.Buttons;

  constructor(app: App, public recorder: SessionRecorder, public profile: any, public again: (() => void) | null = null) {
    super(app);
    this.protect = topFeatures(profile.features, false);
    this.ok = topFeatures(profile.features, true);
    this.buttons = new ui.Buttons([
      new ui.Button([W / 2 - 300, 322, 190, 30], "Play again", "again", ui.NUM_KEYS[0]),
      new ui.Button([W / 2 - 95, 322, 190, 30], "Main menu", "menu", ui.NUM_KEYS[1]),
      new ui.Button([W / 2 + 110, 322, 190, 30], "Download my data", "download", ui.NUM_KEYS[2]),
    ], true);
  }

  leave() { this.app.switch(new TitleScene(this.app)); }

  handle(e: GameEvent) {
    const b = this.buttons.handle(e);
    if (!b) return;
    if (b.value === "again") {
      if (this.again) this.again();
      else startShift(this.app);
    } else if (b.value === "download") download(`consent-quest-${this.recorder.session_id}.zip`, exportZip(this.recorder.session_id));
    else this.app.switch(new TitleScene(this.app));
  }

  draw(ctx: Ctx) {
    ctx.drawImage(assets.image("bg", "results"), 0, 0, 640, 360);
    ui.dim(ctx, 190);
    const ext = this.profile.ext;
    const a = ext.archetype;
    ui.text(ctx, "YOUR PRIVACY PROFILE", [W / 2, 8], { size: 8, color: C.grey, kind: "title", align: "center" });
    if (a) ui.text(ctx, a.name.toUpperCase(), [W / 2, 24], { size: 16, color: C.yellow, kind: "title", align: "center" });
    const c = ext.outcome_counts;
    ui.text(ctx, `${ext.observations_used ?? 0} decisions   |   shared ${c.selected}   |   refused ${c.rejected_all}   |   not sure ${c.unsure}`,
      [W / 2, 46], { size: 20, align: "center" });
    this.column(ctx, new Rect(16, 72, 296, 168), "YOU PROTECT", this.protect, C.red);
    this.column(ctx, new Rect(328, 72, 296, 168), "YOU'RE OK WITH", this.ok, C.green);
    ui.text(ctx, "A quick tally of this session. The real model trains on the saved observations.", [W / 2, 248], { size: 16, color: C.grey, align: "center" });
    ui.text(ctx, `Saved in this browser as ${this.recorder.session_id}`, [W / 2, 266], { size: 16, align: "center" });
    const up = sharing() ? (queueSize() ? `Sending to the research team... (${queueSize()} left)` : "Shared with the research team. Thank you!") : "observations.jsonl  +  profile.json  (download below)";
    ui.text(ctx, up, [W / 2, 282], { size: 16, color: sharing() ? C.green : C.white, align: "center" });
    this.buttons.draw(ctx);
  }

  private column(ctx: Ctx, r: Rect, title: string, rows: [string, any][], color: any) {
    ui.box(ctx, r, C.bg, color);
    ui.text(ctx, title, [r.x + 10, r.y + 8], { size: 8, color, kind: "title" });
    let y = r.y + 26;
    if (!rows.length) ui.text(ctx, "Not enough answers yet.", [r.x + 10, y], { size: 20, color: C.grey });
    for (const [label, v] of rows) {
      if (y + ui.wrap(label, 20, r.w - 70).length * 20 > r.bottom - 4) break;
      y = ui.text(ctx, label, [r.x + 10, y], { size: 20, width: r.w - 70 });
      const strength = Math.abs(v.weight) * (v.confidence ?? 1);
      fill(ctx, [r.right - 56, y - 14, Math.max(4, Math.floor(46 * Math.min(1, strength / 0.75))), 6], color);
      y += 6;
    }
  }
}
