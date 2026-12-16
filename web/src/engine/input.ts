/** Input events in canvas pixels, shaped like the pygame events the prototype used. */
export type GameEvent =
  | { type: "keydown"; key: string }
  | { type: "mousedown"; pos: [number, number]; button: number }
  | { type: "mousemove"; pos: [number, number] }
  | { type: "wheel"; pos: [number, number]; dy: number };

/** Normalised key names: "z", "enter", "space", "escape", "arrowup", "1", ... */
export function keyName(e: KeyboardEvent) {
  if (e.key === " ") return "space";
  return e.key.toLowerCase();
}

export const held = new Set<string>();
let mousePos: [number, number] = [-1, -1];
export const mouse = () => mousePos;
export const setMouse = (p: [number, number]) => { mousePos = p; };

export const CONFIRM = ["z", "enter", "space"];
export const CANCEL = ["x", "backspace"];
export const NUM_KEYS = ["1", "2", "3", "4", "5", "6", "7", "8", "9"];

export const isKey = (e: GameEvent, ...keys: string[]) => e.type === "keydown" && keys.includes(e.key);
export const isConfirm = (e: GameEvent) => (e.type === "keydown" && CONFIRM.includes(e.key)) || (e.type === "mousedown" && e.button === 0);
export const isCancel = (e: GameEvent) => e.type === "keydown" && CANCEL.includes(e.key);
