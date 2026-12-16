/** Window, 640x360 canvas scaled to fit, main loop, overlays (port of game/app.py). */
import * as audio from "./engine/audio";
import { Ctx } from "./engine/gfx";
import { GameEvent, held, keyName, setMouse } from "./engine/input";
import { H, W } from "./settings";
import { Overlay, Scene } from "./scenes/scene";

export class App {
  canvas: HTMLCanvasElement;
  ctx: Ctx;
  scene!: Scene;
  overlays: Overlay[] = [];
  /** True while an HTML layer (the consent banner) owns the keyboard. */
  domActive = false;
  private last = performance.now();
  frame = 0;

  constructor(canvas: HTMLCanvasElement) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d")!;
    this.resize();
    window.addEventListener("resize", () => this.resize());
    document.addEventListener("fullscreenchange", () => this.resize());
    this.bindInput();
  }

  resize() {
    const vw = window.innerWidth, vh = window.innerHeight;
    const s = Math.max(0.5, Math.min(vw / W, vh / H));
    const cw = Math.floor(W * s), ch = Math.floor(H * s);
    this.canvas.style.width = `${cw}px`;
    this.canvas.style.height = `${ch}px`;
    const dpr = window.devicePixelRatio || 1;
    this.canvas.width = Math.round(cw * dpr);
    this.canvas.height = Math.round(ch * dpr);
  }

  switch(scene: Scene) {
    this.scene = scene;
    if (scene.music !== null) audio.music(scene.music);
  }

  openOverlay(o: Overlay) { this.overlays.push(o); }
  closeOverlay(o: Overlay) { this.overlays = this.overlays.filter((x) => x !== o); }
  get top(): Scene { return this.overlays[this.overlays.length - 1] ?? this.scene; }

  private toCanvas(e: MouseEvent | PointerEvent): [number, number] {
    const r = this.canvas.getBoundingClientRect();
    return [Math.floor(((e.clientX - r.left) / r.width) * W), Math.floor(((e.clientY - r.top) / r.height) * H)];
  }

  private bindInput() {
    window.addEventListener("keydown", (e) => {
      audio.unlock();
      if (this.domActive) return;
      const key = keyName(e);
      if (["arrowup", "arrowdown", "arrowleft", "arrowright", "space", "tab", "backspace"].includes(key)) e.preventDefault();
      if (e.repeat && !key.startsWith("arrow")) return;
      held.add(key);
      this.dispatch({ type: "keydown", key });
    });
    window.addEventListener("keyup", (e) => held.delete(keyName(e)));
    window.addEventListener("blur", () => held.clear());
    this.canvas.addEventListener("pointerdown", (e) => {
      audio.unlock();
      audio.resumeMusic();
      if (this.domActive) return;
      const pos = this.toCanvas(e);
      setMouse(pos);
      this.dispatch({ type: "mousemove", pos });
      this.dispatch({ type: "mousedown", pos, button: e.button });
    });
    this.canvas.addEventListener("pointermove", (e) => {
      if (this.domActive) return;
      const pos = this.toCanvas(e);
      setMouse(pos);
      this.dispatch({ type: "mousemove", pos });
    });
    this.canvas.addEventListener("wheel", (e) => {
      if (this.domActive) return;
      this.dispatch({ type: "wheel", pos: this.toCanvas(e), dy: e.deltaY });
    }, { passive: true });
    this.canvas.addEventListener("contextmenu", (e) => e.preventDefault());
  }

  /** Global keys first (M mute, Esc pause, P phone), then the top overlay or the scene. */
  dispatch(e: GameEvent) {
    if (e.type === "keydown") {
      audio.resumeMusic();
      if (e.key === "m") { audio.toggleMute(); return; }
      if (e.key === "escape" && !this.overlays.length && this.scene.pausable) { this.hooks.pause(); return; }
      if (e.key === "p" && this.scene.run && !this.overlays.some((o) => o.kind === "phone")) {
        if (!this.overlays.length) { this.hooks.phone(); return; }
      }
    }
    this.top.handle(e);
  }

  /** Filled in by main.ts to avoid import cycles. */
  hooks = { pause: () => {}, phone: () => {}, settings: () => {} };

  step(dt: number) {
    this.frame++;
    this.scene.update(dt);
    for (const o of this.overlays) o.update(dt);
    this.scene.run?.phone.update(dt);
    const k = this.canvas.width / W;
    const ctx = this.ctx;
    ctx.setTransform(k, 0, 0, k, 0, 0);
    ctx.imageSmoothingEnabled = false;
    ctx.fillStyle = "#000";
    ctx.fillRect(0, 0, W, H);
    this.scene.draw(ctx);
    for (const o of this.overlays) o.draw(ctx);
  }

  run() {
    const tick = (t: number) => {
      const dt = Math.min(0.05, (t - this.last) / 1000);
      this.last = t;
      this.step(dt);
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }
}
