/** Images and fonts, with pixel-art placeholders (port of game/assets.py).
 *
 * Lookup order for every file: assets_local/ then assets/ (both one level above web/).
 * Files are found at build time, so adding art means rebuilding (npm run dev picks it up live).
 *
 *   bg      backgrounds/<name>.png   640x360
 *   sprite  sprites/<name>.png       96x96
 *   face    faces/<name>.png         48x48
 *   icon    icons/<name>.png         16x16
 */
import { C, RGB } from "../settings";
import { Ctx, blit, css, fill, offscreen, polygon, rect, shade } from "./gfx";
import { seedBytes } from "./rng";

const shared = import.meta.glob("../../../assets/**/*.{png,ttf,ogg,wav,mp3}", { eager: true, query: "?url", import: "default" }) as Record<string, string>;
const local = import.meta.glob("../../../assets_local/**/*.{png,ttf,ogg,wav,mp3}", { eager: true, query: "?url", import: "default" }) as Record<string, string>;

const FILES: Record<string, string> = {};
for (const [k, v] of Object.entries(shared)) FILES[k.replace("../../../assets/", "")] = v;
for (const [k, v] of Object.entries(local)) FILES[k.replace("../../../assets_local/", "")] = v; // local wins

export function find(rel: string): string | null {
  return FILES[rel] ?? null;
}

export const KINDS: Record<string, [string, [number, number]]> = {
  bg: ["backgrounds", [640, 360]],
  sprite: ["sprites", [96, 96]],
  face: ["faces", [48, 48]],
  icon: ["icons", [16, 16]],
};

export const missing: Record<string, string> = {};
const loaded: Record<string, HTMLImageElement> = {};
const cache: Record<string, CanvasImageSource> = {};

// --- fonts -------------------------------------------------------------------
export const FONT_FAMILY = { body: "CQBody", title: "CQTitle" } as const;
export type FontKind = keyof typeof FONT_FAMILY;

export async function loadFonts() {
  for (const [kind, fam] of Object.entries(FONT_FAMILY)) {
    const url = find(`fonts/${kind}.ttf`);
    if (!url) { missing[`assets/fonts/${kind}.ttf`] = "pixel .ttf"; continue; }
    const face = new FontFace(fam, `url(${url})`);
    await face.load();
    document.fonts.add(face);
  }
}

export function setFont(ctx: Ctx, size: number, kind: FontKind = "body") {
  ctx.font = `${size}px ${FONT_FAMILY[kind]}, monospace`;
}

/** Width of a string in canvas pixels (pygame font.size()[0]). */
let measureCtx: Ctx | null = null;
export function textWidth(s: string, size: number, kind: FontKind = "body") {
  if (!measureCtx) measureCtx = document.createElement("canvas").getContext("2d")!;
  setFont(measureCtx, size, kind);
  return measureCtx.measureText(s).width;
}

// --- images -----------------------------------------------------------------------
export async function preloadImages() {
  const jobs = Object.entries(FILES)
    .filter(([k]) => k.endsWith(".png"))
    .map(([k, url]) => new Promise<void>((res) => {
      const img = new Image();
      img.onload = () => { loaded[k] = img; res(); };
      img.onerror = () => res();
      img.src = url;
    }));
  await Promise.all(jobs);
}

export function has(kind: string, name: string) {
  return !!loaded[`${KINDS[kind][0]}/${name}.png`];
}

export function image(kind: string, name: string, size?: [number, number]): CanvasImageSource {
  const [folder, def] = KINDS[kind];
  const sz = size ?? def;
  const key = `${kind}|${name}|${sz[0]}x${sz[1]}`;
  if (cache[key]) return cache[key];
  const img = loaded[`${folder}/${name}.png`];
  let out: CanvasImageSource;
  if (img) {
    if (img.width === sz[0] && img.height === sz[1]) out = img;
    else { // nearest-neighbour rescale keeps pixel art crisp
      const [c, ctx] = offscreen(sz[0], sz[1], 1);
      ctx.drawImage(img, 0, 0, sz[0], sz[1]);
      out = c;
    }
  } else {
    missing[`assets/${folder}/${name}.png`] = `${def[0]}x${def[1]} PNG`;
    out = placeholder(kind, name, sz);
  }
  cache[key] = out;
  return out;
}

export function col(name: string, lo = 70, span = 140): RGB {
  const h = seedBytes(name);
  return [lo + (h[0] % span), lo + (h[1] % span), lo + (h[2] % span)];
}

function label(ctx: Ctx, s: string, x: number, y: number, color: RGB, align: CanvasTextAlign, size = 16) {
  setFont(ctx, size);
  ctx.fillStyle = css(color);
  ctx.textAlign = align;
  ctx.textBaseline = "bottom";
  ctx.fillText(s, x, y);
}

function placeholder(kind: string, name: string, [w, h]: [number, number]): CanvasImageSource {
  const c = col(name);
  if (kind === "bg") return bgPlaceholder(name, [w, h], c);
  const [cv, ctx] = offscreen(w, h);
  if (kind === "sprite" || kind === "face") {
    const g = Math.max(2, Math.floor(w / 24));
    const bx = Math.floor(w / 5), by = Math.floor(h / 3), bw = Math.floor((w * 3) / 5), bh = Math.floor((h * 2) / 3);
    fill(ctx, [bx, by, bw, bh], c);
    rect(ctx, [bx, by, bw, bh], shade(c, 0.6), g);
    const s = seedBytes(name);
    const ey = by + Math.floor(bh / 3);
    for (const ex of [bx + Math.floor(bw / 3), bx + Math.floor((bw * 2) / 3)]) {
      fill(ctx, [ex - g * 2, ey - g * 2, g * 3, g * 4], C.white);
      fill(ctx, [ex - g + (s[3] % 2) * g, ey - g, g * 2, g * 2], C.bg);
    }
    const my = by + Math.floor((bh * 2) / 3), cx = bx + Math.floor(bw / 2);
    const mouth = s[4] % 3;
    if (mouth === 0) fill(ctx, [cx - g * 3, my, g * 6, g], C.bg);
    else if (mouth === 1) fill(ctx, [cx - g * 2, my, g * 4, g * 2], C.bg);
    else for (let i = 0; i < 3; i++) fill(ctx, [cx - g * 3 + i * g * 2, my + (i % 2) * g, g * 2, g], C.bg);
    if (kind === "sprite") {
      const t = s[5] % 3;
      if (t === 0) {
        fill(ctx, [cx - Math.floor(g / 2), by - g * 5, g, g * 5], shade(c, 0.6));
        fill(ctx, [cx - g, by - g * 6, g * 2, g * 2], C.yellow);
      } else if (t === 1) {
        for (const ex of [bx + g * 2, bx + bw - g * 4]) fill(ctx, [ex, by - g * 3, g * 2, g * 4], c);
      } else fill(ctx, [bx + g, by - g * 3, bw - g * 2, g * 3], shade(c, 0.45));
      label(ctx, name.toUpperCase().slice(0, 10), w / 2, h, C.white, "center");
    }
    return cv;
  }
  // icon
  fill(ctx, [0, 0, w, h], c);
  rect(ctx, [0, 0, w, h], shade(c, 0.55), 1);
  const letter = (name.includes("_") ? name.split("_").slice(1).join("_") : name).slice(0, 1).toUpperCase();
  setFont(ctx, Math.max(10, h - 2));
  ctx.fillStyle = css(C.white);
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(letter, w / 2, h / 2 + 1);
  return cv;
}

function bgPlaceholder(name: string, [w, h]: [number, number], c: RGB) {
  const [cv, ctx] = offscreen(w, h, 2);
  const bands = 6;
  for (let i = 0; i < bands; i++) fill(ctx, [0, Math.floor((h * i) / bands), w, Math.floor(h / bands) + 1], shade(c, 0.12 + 0.07 * i));
  const s = seedBytes(name);
  let x = 0, i = 0;
  while (x < w) {
    const bw = 24 + (s[i % 16] % 40);
    const bh = 40 + (s[(i + 5) % 16] % 90);
    fill(ctx, [x, h - bh, bw - 4, bh], shade(c, 0.3));
    for (let wy = h - bh + 6; wy < h - 6; wy += 10)
      for (let wx = x + 4; wx < x + bw - 8; wx += 8)
        if (s[(wx + wy) % 16] % 3 === 0) fill(ctx, [wx, wy, 3, 4], shade(C.yellow, 0.55));
    x += bw;
    i++;
  }
  label(ctx, `BG: ${name}`, 4, h - 2, C.grey, "left");
  return cv;
}

export { blit, polygon };

export function missingReport(): string {
  const lines = Object.entries(missing).sort().map(([p, s]) => `${p.padEnd(40)} ${s}`);
  return lines.join("\n");
}
