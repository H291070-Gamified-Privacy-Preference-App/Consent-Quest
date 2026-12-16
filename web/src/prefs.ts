/** Player settings, saved in the browser. */
import * as audio from "./engine/audio";
import { load, save } from "./engine/storage";

export interface Prefs {
  master: number;      // 0..1
  music: number;       // 0..1
  sfx: number;         // 0..1
  textSpeed: number;   // characters per second; 200+ = instant
  skipNights: boolean; // Gatekeeper: go straight from one day shift to the next
}

const DEFAULTS: Prefs = { master: 0.8, music: 0.45, sfx: 0.7, textSpeed: 40, skipNights: false };

export const prefs: Prefs = { ...DEFAULTS, ...load<Partial<Prefs>>("settings", {}) };

export function savePrefs() {
  save("settings", prefs);
  audio.setVolumes({ master: prefs.master, music: prefs.music, sfx: prefs.sfx });
}

export function resetPrefs() {
  Object.assign(prefs, DEFAULTS);
  savePrefs();
}
