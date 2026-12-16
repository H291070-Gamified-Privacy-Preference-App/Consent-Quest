/** Seeded random numbers (mulberry32), so night option order can be reproduced like random.Random(seed). */
export function hashString(s: string): number {
  let h = 1779033703 ^ s.length;
  for (let i = 0; i < s.length; i++) {
    h = Math.imul(h ^ s.charCodeAt(i), 3432918353);
    h = (h << 13) | (h >>> 19);
  }
  return h >>> 0;
}

export class Rng {
  private a: number;
  constructor(seed?: number | string | null) {
    if (seed === null || seed === undefined) seed = Math.floor(Math.random() * 2 ** 32);
    this.a = typeof seed === "string" ? hashString(seed) : seed >>> 0;
  }
  random() {
    let t = (this.a += 0x6d2b79f5);
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }
  int(n: number) { return Math.floor(this.random() * n); }
  choice<T>(xs: T[]): T { return xs[this.int(xs.length)]; }
  shuffle<T>(xs: T[]): T[] {
    for (let i = xs.length - 1; i > 0; i--) {
      const j = this.int(i + 1);
      [xs[i], xs[j]] = [xs[j], xs[i]];
    }
    return xs;
  }
  sample<T>(xs: T[], k: number): T[] { return this.shuffle([...xs]).slice(0, k); }
}

export function hexToken(bytes: number): string {
  const a = new Uint8Array(bytes);
  crypto.getRandomValues(a);
  return Array.from(a, (b) => b.toString(16).padStart(2, "0")).join("");
}

/** Byte digest of a name, used for placeholder colours (stands in for md5 in the prototype). */
export function seedBytes(name: string): number[] {
  const out: number[] = [];
  let h = hashString(name);
  for (let i = 0; i < 16; i++) {
    h = Math.imul(h ^ (h >>> 16), 2246822507) ^ Math.imul(i + 1, 3266489909);
    h ^= h >>> 13;
    out.push((h >>> 0) & 255);
  }
  return out;
}
