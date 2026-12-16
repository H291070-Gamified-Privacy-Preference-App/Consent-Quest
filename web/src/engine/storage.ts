/** Everything the game keeps lives in localStorage under "cq." keys (the web version of output/). */
const P = "cq.";

export function load<T>(key: string, fallback: T): T {
  try {
    const v = localStorage.getItem(P + key);
    return v === null ? fallback : (JSON.parse(v) as T);
  } catch {
    return fallback;
  }
}

export function save(key: string, value: unknown) {
  try {
    localStorage.setItem(P + key, JSON.stringify(value));
  } catch (e) {
    console.warn("storage full or unavailable", e);
  }
}

export function remove(key: string) {
  try { localStorage.removeItem(P + key); } catch { /* ignore */ }
}

export function keys(prefix = ""): string[] {
  const out: string[] = [];
  try {
    for (let i = 0; i < localStorage.length; i++) {
      const k = localStorage.key(i);
      if (k && k.startsWith(P + prefix)) out.push(k.slice(P.length));
    }
  } catch { /* ignore */ }
  return out;
}

/** Remove every key the game wrote (Settings > Reset). */
export function wipe(keep: string[] = []) {
  for (const k of keys()) if (!keep.includes(k)) remove(k);
}
