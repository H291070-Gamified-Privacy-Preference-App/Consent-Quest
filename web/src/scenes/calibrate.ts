/** Calibrate (preview of Mode 3). Port of game/scenes/calibrate.py. */
import * as assets from "../engine/assets";
import * as audio from "../engine/audio";
import { Ctx, fill } from "../engine/gfx";
import { GameEvent } from "../engine/input";
import { Rng } from "../engine/rng";
import { makeProvider, ScenarioProvider } from "../providers";
import { SessionRecorder } from "../records";
import { ARGS, C } from "../settings";
import * as ui from "../ui";
import * as vocab from "../vocab";
import { Scene } from "./scene";
import { drawMenuButton, menuClicked } from "./hud";
import { TitleScene } from "./title";
import { ResultsScene } from "./results";
import type { App } from "../app";

const ROUNDS = 8;

export class CalibrateScene extends Scene {
  id = "CalibrateScene";
  music = "school";
  rng = new Rng(ARGS.seed);
  recorder = new SessionRecorder("cal", "calibrate");
  provider: ScenarioProvider;
  total: number;
  n = 0;
  pause = 0;
  cur: any;
  order: string[] = [];
  shown: any[] = [];
  diff = new Set<string>();
  t0 = 0;
  buttons: ui.Buttons = new ui.Buttons();

  constructor(app: App) {
    super(app);
    this.leaveMessage = "Stopped. Answers so far are saved.";
    this.provider = makeProvider(ARGS.provider, ARGS.rounds ?? ROUNDS, ARGS.seed);
    this.total = Math.min(ARGS.rounds ?? ROUNDS, this.provider.length);
    this.next();
  }

  private next() {
    const scn = this.n < this.total ? this.provider.nextScenario(this.recorder.observations) : null;
    if (!scn) {
      const profile = this.recorder.writeProfile({ mode: "calibrate_preview", provider: this.provider.name });
      this.app.switch(new ResultsScene(this.app, this.recorder, profile, () => this.app.switch(new CalibrateScene(this.app))));
      return;
    }
    this.cur = scn;
    for (const a of scn.alternatives) a.origin ??= "option";
    this.order = this.rng.shuffle(scn.alternatives.map((a: any) => a.id));
    const by = Object.fromEntries(scn.alternatives.map((a: any) => [a.id, a]));
    this.shown = this.order.map((i) => by[i]);
    const alts = scn.alternatives;
    this.diff = new Set(vocab.SLIP_ORDER.filter((d) => new Set(alts.map((a: any) => a[d] ?? (d === "precision" ? "exact" : null))).size > 1));
    const opts: [string, any][] = [["Deal A", ["selected", this.order[0]]], ["Deal B", ["selected", this.order[1]]],
      ["Neither", ["rejected_all", null]], ["Not sure", ["unsure", null]]];
    this.buttons = new ui.Buttons(opts.map(([t, v], i) => new ui.Button([16 + i * 154, 312, 146, 36], t, v, ui.NUM_KEYS[i])), true);
    this.t0 = performance.now();
  }

  leave() { this.app.switch(new TitleScene(this.app, this.leaveMessage)); }

  handle(e: GameEvent) {
    if (menuClicked(e, 296)) { this.app.hooks.pause(); return; }
    if (this.pause > 0) return;
    const b = this.buttons.handle(e);
    if (b) {
      const [outcome, choice] = b.value;
      this.recorder.record(this.cur, outcome, choice, performance.now() - this.t0,
        { phase: "calibrate_preview", display_order: this.order, provider: this.provider.name }, "direct");
      audio.sfx("stamp");
      b.selected = true;
      this.pause = 0.3;
      this.n++;
    }
  }

  update(dt: number) {
    if (this.pause > 0) {
      this.pause -= dt;
      if (this.pause <= 0) this.next();
    }
  }

  draw(ctx: Ctx) {
    ctx.drawImage(assets.image("bg", this.cur.background ?? "bazaar"), 0, 0, 640, 360);
    ui.dim(ctx, 120);
    ui.text(ctx, `CALIBRATE (PREVIEW)  ${Math.min(this.n + 1, this.total)}/${this.total}`, [8, 2], { size: 20, color: C.yellow });
    const req = this.cur.requester ?? {};
    const r = ui.box(ctx, [8, 24, 624, 58]);
    ctx.drawImage(assets.image("face", req.portrait ?? "stall"), r.x + 5, r.y + 5, 48, 48);
    ui.text(ctx, req.name ?? "", [r.x + 60, r.y + 4], { size: 20, color: C.yellow });
    ui.text(ctx, this.cur.intro ?? "", [r.x + 60, r.y + 20], { size: 20, width: r.w - 70 });
    this.shown.forEach((alt, i) => this.card(ctx, alt, 8 + i * 316, "DEAL " + "AB"[i]));
    this.buttons.draw(ctx);
    drawMenuButton(ctx, 296);
  }

  private card(ctx: Ctx, alt: any, x: number, title: string) {
    const r = ui.paper(ctx, [x, 90, 308, 214]);
    ui.text(ctx, title, [r.x + 8, r.y + 6], { size: 8, color: C.ink, kind: "title" });
    let y = ui.text(ctx, alt.pitch ?? "", [r.x + 8, r.y + 18], { size: 20, color: C.ink_soft, width: r.w - 16 }) + 4;
    for (const [dim, t, text] of vocab.slipRows(alt)) {
      if (this.diff.has(dim)) fill(ctx, [r.x + 2, y + 2, 3, 14], C.orange);
      ui.text(ctx, t, [r.x + 8, y], { size: 16, color: C.ink_soft });
      y = ui.text(ctx, text, [r.x + 96, y], { size: 20, color: C.ink, width: r.w - 104 });
    }
  }
}
