/** Music and sound effects with synthesized chiptune placeholders (port of game/audio.py).
 *
 * Replace a placeholder by adding a file (assets_local/ is checked before assets/):
 *   bgm/<name>.ogg | .wav | .mp3   looping music
 *   sfx/<name>.wav | .ogg          one-shot sound
 * Volumes: master x music / master x sfx, set from Settings and saved.
 */
import { find, missing } from "./assets";

const RATE = 22050;
let ctx: AudioContext | null = null;
let master: GainNode, musicGain: GainNode, sfxGain: GainNode;
let muted = false;
let musicName: string | null = null;
let musicSrc: AudioBufferSourceNode | null = null;
const buffers: Record<string, AudioBuffer> = {};
const pending: Record<string, Promise<AudioBuffer | null>> = {};

export const volume = { master: 0.8, music: 0.45, sfx: 0.7 };

export function init() {
  if (ctx) return;
  try {
    ctx = new AudioContext();
    master = ctx.createGain();
    musicGain = ctx.createGain();
    sfxGain = ctx.createGain();
    musicGain.connect(master);
    sfxGain.connect(master);
    master.connect(ctx.destination);
    applyVolume();
  } catch {
    ctx = null;
  }
}

/** Browsers start audio only after a click or key press. */
export function unlock() {
  init();
  if (ctx && ctx.state === "suspended") void ctx.resume();
}

export function applyVolume() {
  if (!ctx) return;
  master.gain.value = muted ? 0 : volume.master;
  musicGain.gain.value = volume.music;
  sfxGain.gain.value = volume.sfx;
}

export function setVolumes(v: Partial<typeof volume>) {
  Object.assign(volume, v);
  applyVolume();
}

export function toggleMute() {
  muted = !muted;
  applyVolume();
  return muted;
}
export const isMuted = () => muted;

// --- tiny synthesizer ---------------------------------------------------------
const NOTE: Record<string, number> = Object.fromEntries(
  ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"].map((n, i) => [n, i]));

export function hz(note: string) {
  const name = note.slice(0, -1), octave = Number(note.slice(-1));
  return 440 * 2 ** ((NOTE[name] + 12 * (octave + 1) - 69) / 12);
}

type Wave = number | "noise" | "tri";
type Voice = [Wave, [number, number, number, number][]];

function pcm(voices: Voice[], seconds: number): Float32Array {
  const n = Math.floor(seconds * RATE);
  const buf = new Float32Array(n);
  for (const [kind, notes] of voices) {
    for (const [start, dur, f, vol] of notes) {
      const a = Math.floor(start * RATE), b = Math.min(n, Math.floor((start + dur) * RATE));
      const ln = Math.max(1, b - a);
      for (let i = a; i < b; i++) {
        const t = i / RATE;
        const env = Math.min(1, (i - a) / 80) * (1 - (i - a) / ln) ** 0.6;
        let s: number;
        if (kind === "noise") s = Math.random() * 2 - 1;
        else if (kind === "tri") { const p = (f * t) % 1; s = p < 0.5 ? 4 * p - 1 : 3 - 4 * p; }
        else s = (f * t) % 1 < kind ? 1 : -1;
        buf[i] += s * vol * env;
      }
    }
  }
  for (let i = 0; i < n; i++) buf[i] = Math.max(-1, Math.min(1, buf[i])) * 0.915;
  return buf;
}

const SFX: Record<string, () => Voice[]> = {
  blip: () => [[0.5, [[0, 0.035, 660, 0.25]]]],
  select: () => [[0.25, [[0, 0.04, 880, 0.3], [0.04, 0.05, 1320, 0.3]]]],
  move: () => [[0.5, [[0, 0.03, 520, 0.2]]]],
  cancel: () => [[0.5, [[0, 0.05, 440, 0.3], [0.05, 0.06, 330, 0.3]]]],
  stamp: () => [["noise", [[0, 0.09, 0, 0.6]]], ["tri", [[0, 0.15, 70, 0.9]]]],
  reveal: () => [[0.25, ["C5", "E5", "G5", "C6"].map((n, i) => [i * 0.05, 0.06, hz(n), 0.3] as [number, number, number, number])]],
  slide: () => [["noise", [[0, 0.18, 0, 0.18]]]],
  buzz: () => [[0.5, [0, 1, 2].map((i) => [i * 0.12, 0.08, 110, 0.35] as [number, number, number, number])]],
  door: () => [["noise", [[0, 0.06, 0, 0.4]]], ["tri", [[0.02, 0.1, 110, 0.6]]]],
  bell: () => [[0.25, [[0, 0.35, hz("E6"), 0.25], [0.1, 0.35, hz("B5"), 0.2]]]],
  fanfare: () => [[0.5, ["C5", "E5", "G5", "C6"].map((n, i) => [i * 0.1, i < 3 ? 0.12 : 0.4, hz(n), 0.3] as [number, number, number, number])]],
  ring: () => [[0.5, [0, 1, 2, 3].map((i) => [i * 0.09, 0.07, i % 2 ? hz("E6") : hz("C6"), 0.22] as [number, number, number, number])]],
};

type Song = [number, [string, "M" | "m"][], (number | null)[]];
const SONGS: Record<string, Song> = {
  title: [84, [["A3", "m"], ["F3", "M"], ["C3", "M"], ["G3", "M"]], [0, 2, 4, null, 7, 4, 2, null]],
  school: [112, [["C3", "M"], ["A3", "m"], ["F3", "M"], ["G3", "M"]], [0, 4, 7, 4, 2, 4, 9, 7]],
  shady: [96, [["D3", "m"], ["D3", "m"], ["A#2", "M"], ["A2", "M"]], [0, null, 3, 5, null, 3, 2, null]],
  day: [126, [["G3", "M"], ["E3", "m"], ["C3", "M"], ["D3", "M"]], [0, 2, 4, 2, 7, 4, 2, 4]],
  night: [76, [["E3", "m"], ["C3", "M"], ["G3", "M"], ["D3", "M"]], [4, null, 2, null, 0, null, null, 2]],
  report: [100, [["F3", "M"], ["G3", "M"], ["E3", "m"], ["A3", "m"]], [0, 4, 7, 9, 7, 4, 2, null]],
};
const STEPS = { M: [0, 2, 4, 5, 7, 9, 11, 12, 14, 16], m: [0, 2, 3, 5, 7, 8, 10, 12, 14, 15] };

function songPcm(name: string) {
  const [tempo, bars, pattern] = SONGS[name] ?? SONGS.title;
  const beat = 60 / tempo / 2;
  const lead: [number, number, number, number][] = [], bass: typeof lead = [], arp: typeof lead = [];
  let t = 0;
  for (let rep = 0; rep < 2; rep++) {
    for (const [root, q] of bars) {
      const base = hz(root);
      pattern.forEach((step, k) => {
        if (step !== null) {
          const st = STEPS[q][step % STEPS[q].length] + (rep === 1 && k % 4 === 3 ? 12 : 0);
          lead.push([t + k * beat, beat * 0.9, base * 4 * 2 ** (st / 12), 0.16]);
        }
        arp.push([t + k * beat, beat * 0.5, base * 2 * 2 ** (STEPS[q][(k * 2) % 5] / 12), 0.05]);
      });
      for (let k = 0; k < 4; k++) bass.push([t + k * 2 * beat, beat * 1.8, base, 0.35]);
      t += pattern.length * beat;
    }
  }
  return pcm([[0.25, lead], [0.5, arp], ["tri", bass]], t);
}

function toBuffer(data: Float32Array): AudioBuffer {
  const b = ctx!.createBuffer(1, data.length, RATE);
  b.copyToChannel(data as Float32Array<ArrayBuffer>, 0);
  return b;
}

function fileFor(folder: string, name: string) {
  for (const ext of [".ogg", ".wav", ".mp3"]) {
    const u = find(`${folder}/${name}${ext}`);
    if (u) return u;
  }
  return null;
}

async function decode(url: string): Promise<AudioBuffer | null> {
  try {
    const r = await fetch(url);
    return await ctx!.decodeAudioData(await r.arrayBuffer());
  } catch {
    return null;
  }
}

function getBuffer(key: string, folder: string, name: string, synth: () => Float32Array): AudioBuffer | null {
  if (buffers[key]) return buffers[key];
  const url = fileFor(folder, name);
  if (url) {
    pending[key] ??= decode(url).then((b) => { if (b) buffers[key] = b; return b; });
    return null;
  }
  missing[`assets/${folder}/${name}.${folder === "bgm" ? "ogg" : "wav"}`] = folder === "bgm" ? "looping music" : "short sound effect";
  buffers[key] = toBuffer(synth());
  return buffers[key];
}

function play(buf: AudioBuffer, gain: number, dest: GainNode, rate = 1) {
  const src = ctx!.createBufferSource();
  src.buffer = buf;
  src.playbackRate.value = rate;
  const g = ctx!.createGain();
  g.gain.value = gain;
  src.connect(g).connect(dest);
  src.start();
  return src;
}

export function sfx(name: string, vol = 1) {
  if (!ctx || muted) return;
  const buf = getBuffer(`sfx:${name}`, "sfx", name, () => pcm((SFX[name] ?? SFX.blip)(), 0.5));
  if (buf) play(buf, vol, sfxGain);
}

/** Text-typing blip; pitch gives each speaker a voice. */
export function blip(pitch = 1) {
  if (!ctx || muted) return;
  const file = fileFor("sfx", "blip");
  if (file) {
    const buf = getBuffer("sfx:blip", "sfx", "blip", () => new Float32Array(1));
    if (buf) play(buf, 0.6, sfxGain, pitch);
    return;
  }
  const key = `blip:${pitch.toFixed(2)}`;
  missing["assets/sfx/blip.wav"] = "text blip (pitch is varied per speaker)";
  buffers[key] ??= toBuffer(pcm([[0.5, [[0, 0.035, 520 * pitch, 0.22]]]], 0.05));
  play(buffers[key], 0.6, sfxGain);
}

/** Start looping a track; does nothing if it is already playing. */
export function music(name: string | null) {
  if (name === musicName) return;
  musicName = name;
  if (!ctx) return;
  startMusic();
}

function startMusic() {
  if (!ctx) return;
  if (musicSrc) { try { musicSrc.stop(); } catch { /* already stopped */ } musicSrc = null; }
  const name = musicName;
  if (!name) return;
  const buf = getBuffer(`bgm:${name}`, "bgm", name, () => songPcm(name));
  if (buf) {
    musicSrc = play(buf, 1, musicGain);
    musicSrc.loop = true;
  } else {
    void pending[`bgm:${name}`]?.then(() => { if (musicName === name && !musicSrc) startMusic(); });
  }
}

/** Called once audio is unlocked so the current scene's track starts. */
export function resumeMusic() {
  if (ctx && !musicSrc) startMusic();
}
