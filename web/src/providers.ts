/** Where Calibrate scenarios come from (port of game/providers.py).
 *  The game only calls provider.nextScenario(history, request). Whatever the source,
 *  its output is checked by validateScenario() before it is shown. */
import { CONTENT } from "./content";
import { Rng } from "./engine/rng";
import * as vocab from "./vocab";

export function validateScenario(s: any): string[] {
  const errs = ["scenario_id", "format", "alternatives"].filter((k) => !(k in s)).map((k) => `missing ${k}`);
  if (errs.length) return errs;
  const alts = s.alternatives;
  if (s.format === "single" && alts.length !== 1) errs.push("single format needs exactly 1 alternative");
  if (s.format === "pairwise" && alts.length !== 2) errs.push("pairwise format needs exactly 2 alternatives");
  const ids = alts.map((a: any) => a.id);
  if (new Set(ids).size !== ids.length) errs.push("alternative ids must be unique");
  for (const a of alts) {
    for (const d of vocab.CORE) if (!(d in a)) errs.push(`${a.id}: missing ${d}`);
    for (const d of ["data", "recipient", "purpose", "retention", "precision"])
      if (d in a && !vocab.known(d, a[d])) errs.push(`${a.id}: unknown ${d} term '${a[d]}'`);
  }
  return errs;
}

export interface ScenarioProvider { name: string; length: number; nextScenario(history: any[], request?: any): any | null }

export class BankProvider implements ScenarioProvider {
  name = "bank";
  items: any[];
  private i = 0;
  constructor(limit: number | null, seed: number | null) {
    this.items = JSON.parse(JSON.stringify(CONTENT.calibration.scenarios));
    for (const s of this.items) {
      const p = validateScenario(s);
      if (p.length) throw new Error(`scenarios.json: ${s.scenario_id}: ${p}`);
    }
    new Rng(seed).shuffle(this.items);
    if (limit) this.items = this.items.slice(0, limit);
  }
  get length() { return this.items.length; }
  nextScenario() {
    if (this.i >= this.items.length) return null;
    return JSON.parse(JSON.stringify(this.items[this.i++]));
  }
}

const SERVICES: Record<string, [string, string, string, string, string]> = {
  navigation: ["Waypoint", "waypoint", "city_street", "location.precise", "Waypoint can get you across town. It has two ways to pay for it."],
  fitness: ["Pulse", "pulse", "gym", "health", "Pulse wants your workout data to unlock coaching."],
  shopping: ["Cartly", "cartly", "market", "financial.purchases", "Cartly wants to remember what you buy."],
  social_media: ["Chatter", "chatter", "plaza", "social", "Chatter wants access to your friend list."],
  news: ["Daily Byte", "dailybyte", "cafe", "browsing.history", "Daily Byte wants to know what you read."],
};
const VARY: Record<string, string[]> = {
  recipient: ["first_party", "processor", "third_party", "third_party.advertiser", "third_party.data_broker"],
  purpose: ["service", "personalisation", "analytics", "advertising.personalised", "research.ai_training", "sale"],
  retention: ["session", "short", "long", "indefinite"],
};

/** Template generator: holds everything fixed except one or two dimensions. */
export class GeneratedProvider implements ScenarioProvider {
  name = "generated";
  private n = 0;
  private rng: Rng;
  constructor(public limit = 12, seed: number | null = null) { this.rng = new Rng(seed); }
  get length() { return this.limit; }
  nextScenario() {
    if (this.n >= this.limit) return null;
    this.n++;
    const cat = this.rng.choice(Object.keys(SERVICES));
    const [name, portrait, bg, data, intro] = SERVICES[cat];
    const base = { data, recipient: "first_party", purpose: "service", retention: "short" };
    const dims = this.rng.sample(Object.keys(VARY), this.rng.choice([1, 1, 2]));
    const a: any = { ...base }, b: any = { ...base };
    for (const d of dims) { const [x, y] = this.rng.sample(VARY[d], 2); a[d] = x; b[d] = y; }
    Object.assign(a, { id: "a", pitch: "Offer one" });
    Object.assign(b, { id: "b", pitch: "Offer two" });
    const s = {
      scenario_id: `gen_${cat}_${String(this.n).padStart(3, "0")}`, format: "pairwise",
      setting: { service_category: cat, narrative_id: "generated", framing: "neutral", ext: { varied: dims } },
      requester: { name, portrait }, background: bg, intro, alternatives: [a, b],
    };
    if (validateScenario(s).length) throw new Error("generator produced an invalid scenario");
    return s;
  }
}

/** Future: ask a language model for the next scenario (see the prototype's LLMProvider plan). */
export class LLMProvider implements ScenarioProvider {
  name = "llm";
  constructor(private fallback: ScenarioProvider) {}
  get length() { return this.fallback.length; }
  nextScenario(history: any[], request?: any) { return this.fallback.nextScenario(history, request); }
}

export function makeProvider(kind = "bank", rounds: number | null = null, seed: number | null = null): ScenarioProvider {
  if (kind === "generated") return new GeneratedProvider(rounds ?? 12, seed);
  const bank = new BankProvider(rounds, seed);
  return kind === "llm" ? new LLMProvider(bank) : bank;
}
