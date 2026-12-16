// Global constants. Mirrors game/settings.py in the pygame prototype.

export const W = 640;
export const H = 360;
export const TITLE = "Consent Quest";

export const GAME_VERSION = "0.3.0";   // web build
export const SCHEMA_VERSION = "0.2.0"; // contract version the game writes (unchanged from the prototype)

export const TEXT_SPEED = 40; // typewriter characters per second (default; Settings can change it)

export type RGB = [number, number, number];

// Undertale-like palette: black, white, one warm highlight.
export const C: Record<string, RGB> = {
  bg: [0, 0, 0],
  white: [255, 255, 255],
  grey: [150, 150, 160],
  dark: [40, 40, 52],
  yellow: [255, 230, 70],
  orange: [255, 150, 40],
  red: [230, 60, 60],
  green: [90, 220, 120],
  blue: [90, 170, 255],
  paper: [238, 226, 196],
  paper_dark: [196, 180, 146],
  ink: [40, 30, 30],
  ink_soft: [110, 92, 80],
};

// URL flags mirror the prototype's command line: ?seed=42&provider=generated&rounds=6
const q = new URLSearchParams(typeof location !== "undefined" ? location.search : "");
export const ARGS = {
  seed: q.has("seed") ? Number(q.get("seed")) : null,
  provider: (q.get("provider") as "bank" | "generated" | "llm" | null) ?? "bank",
  rounds: q.has("rounds") ? Number(q.get("rounds")) : null,
  test: q.has("test"), // used by the bot playtest: skips the intro banner and real consent unless asked
};
