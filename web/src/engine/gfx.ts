/** Drawing helpers over a 2D canvas context, named after the pygame calls they replace.
 *  Every scene draws in canvas pixels (640x360); App scales the context to the window. */
import { Rect, RectLike } from "./rect";
import type { RGB } from "../settings";

export type Ctx = CanvasRenderingContext2D;
export type Color = RGB | [number, number, number, number] | string;

export function css(c: Color): string {
  if (typeof c === "string") return c;
  return c.length === 4 ? `rgba(${c[0]},${c[1]},${c[2]},${c[3] / 255})` : `rgb(${c[0]},${c[1]},${c[2]})`;
}

export function shade(c: RGB, f: number): RGB {
  return c.map((v) => Math.max(0, Math.min(255, Math.floor(v * f)))) as RGB;
}

export function fill(ctx: Ctx, r: RectLike, c: Color) {
  const R = Rect.from(r);
  ctx.fillStyle = css(c);
  ctx.fillRect(R.x, R.y, R.w, R.h);
}

/** pygame.draw.rect(surf, c, r, width): the border is drawn inside the rect. width 0 = filled. */
export function rect(ctx: Ctx, r: RectLike, c: Color, width = 0) {
  const R = Rect.from(r);
  if (!width) return fill(ctx, R, c);
  ctx.fillStyle = css(c);
  ctx.fillRect(R.x, R.y, R.w, width);
  ctx.fillRect(R.x, R.bottom - width, R.w, width);
  ctx.fillRect(R.x, R.y, width, R.h);
  ctx.fillRect(R.right - width, R.y, width, R.h);
}

export function line(ctx: Ctx, c: Color, a: [number, number], b: [number, number], width = 1) {
  ctx.strokeStyle = css(c);
  ctx.lineWidth = width;
  ctx.beginPath();
  ctx.moveTo(a[0], a[1]);
  ctx.lineTo(b[0], b[1]);
  ctx.stroke();
}

export function polyline(ctx: Ctx, c: Color, pts: [number, number][], width = 1) {
  ctx.strokeStyle = css(c);
  ctx.lineWidth = width;
  ctx.beginPath();
  pts.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])));
  ctx.stroke();
}

export function polygon(ctx: Ctx, c: Color, pts: [number, number][]) {
  ctx.fillStyle = css(c);
  ctx.beginPath();
  pts.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])));
  ctx.closePath();
  ctx.fill();
}

export function circle(ctx: Ctx, c: Color, x: number, y: number, r: number) {
  ctx.fillStyle = css(c);
  ctx.beginPath();
  ctx.arc(x, y, r, 0, Math.PI * 2);
  ctx.fill();
}

export function blit(ctx: Ctx, img: CanvasImageSource, x: number, y: number, w?: number, h?: number, flip = false) {
  const iw = w ?? (img as HTMLImageElement).width;
  const ih = h ?? (img as HTMLImageElement).height;
  if (flip) {
    ctx.save();
    ctx.translate(x + iw, y);
    ctx.scale(-1, 1);
    ctx.drawImage(img, 0, 0, iw, ih);
    ctx.restore();
  } else {
    ctx.drawImage(img, x, y, iw, ih);
  }
}

export function clip(ctx: Ctx, r: Rect, draw: () => void) {
  ctx.save();
  ctx.beginPath();
  ctx.rect(r.x, r.y, r.w, r.h);
  ctx.clip();
  draw();
  ctx.restore();
}

/** A pixel-sized offscreen canvas drawn at `res` times resolution, so text in placeholders stays sharp. */
export function offscreen(w: number, h: number, res = 4): [HTMLCanvasElement, Ctx] {
  const c = document.createElement("canvas");
  c.width = w * res;
  c.height = h * res;
  const ctx = c.getContext("2d")!;
  ctx.scale(res, res);
  ctx.imageSmoothingEnabled = false;
  return [c, ctx];
}
