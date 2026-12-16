/** Writes contract documents (schema v0.2.0), identical to game/records.py.
 *
 *   observations   one per decision, appended immediately
 *   profile        written at the end of a session by a simple tally model
 */
import { addSession, appendObservation, markFinished, saveProfile, subjectId } from "./data/local";
import { uploadDoc } from "./data/remote";
import { validateDoc } from "./data/validate";
import { hexToken } from "./engine/rng";
import { GAME_VERSION, SCHEMA_VERSION } from "./settings";
import * as vocab from "./vocab";

const ALT_KEYS = ["id", "origin", "data", "recipient", "purpose", "retention", "precision", "processing",
  "retention_period", "recipient_name", "recipient_domain", "ext"];
const SETTING_KEYS = ["service_category", "narrative_id", "framing", "ext"];
const PRODUCER = { component: "game", version: GAME_VERSION };

export function now() {
  return new Date().toISOString().replace(/\.\d{3}Z$/, "Z");
}

const pick = (o: any, keys: string[]) => Object.fromEntries(Object.entries(o).filter(([k]) => keys.includes(k)));

/** Keep only contract fields; presentation fields (labels, lines, art) are dropped. */
export function toSchemaScenario(content: any, ext?: any, elicitation?: string) {
  const out: any = { scenario_id: content.scenario_id, format: content.format };
  if (elicitation) out.elicitation = elicitation;
  if (content.setting) out.setting = pick(content.setting, SETTING_KEYS);
  out.alternatives = content.alternatives.map((a: any) => pick(a, ALT_KEYS));
  if (ext) out.ext = ext;
  return out;
}

function stampNow() {
  const d = new Date(), p = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}_${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`;
}

export class SessionRecorder {
  session_id: string;
  subject_id: string;
  observations: any[] = [];

  constructor(prefix = "ses", mode = "gatekeeper") {
    this.session_id = `${prefix}_${stampNow()}_${hexToken(2)}`;
    this.subject_id = subjectId();
    addSession({ session_id: this.session_id, mode, started_at: now(), finished: false });
  }

  record(contentScenario: any, outcome: string, choice: string | null = null, responseTimeMs: number | null = null,
         scenarioExt?: any, elicitation?: string, replaces?: string, requestId?: string) {
    const rnd = this.observations.length;
    const response: any = { outcome };
    if (outcome === "selected") response.choice = choice;
    if (responseTimeMs !== null && responseTimeMs !== undefined) response.response_time_ms = Math.max(0, Math.floor(responseTimeMs));
    if (replaces) response.replaces = replaces;
    const doc: any = {
      schema_version: SCHEMA_VERSION,
      kind: "observation",
      id: `obs_${this.session_id.slice(this.session_id.indexOf("_") + 1)}_${String(rnd).padStart(3, "0")}`,
      subject_id: this.subject_id,
      created_at: now(),
      producer: PRODUCER,
      source: "game",
      session_id: this.session_id,
      round: rnd,
      scenario: toSchemaScenario(contentScenario, scenarioExt, elicitation),
      response,
    };
    if (requestId) doc.request_id = requestId;
    const problems = validateDoc(doc);
    if (problems.length) console.error("observation fails the contract", doc.id, problems);
    appendObservation(this.session_id, doc); // append-only, written per decision
    uploadDoc(doc);
    this.observations.push(doc);
    return doc;
  }

  writeProfile(extraExt: any = {}) {
    const profile = tallyProfile(this.observations, this.subject_id, this.session_id);
    Object.assign(profile.ext, extraExt);
    saveProfile(this.session_id, profile);
    markFinished(this.session_id);
    uploadDoc(profile);
    return profile;
  }
}

// --- placeholder model --------------------------------------------------------
export function featuresOf(alt: any): Set<string> {
  const feats = new Set<string>();
  for (const dim of ["data", "recipient", "purpose", "retention", "precision"]) {
    const term = alt[dim];
    if (!term || term === "unknown") continue;
    const parts = term.split(".");
    for (let i = 1; i <= parts.length; i++) feats.add(`${dim}.${parts.slice(0, i).join(".")}`);
  }
  return feats;
}

/** Drop observations that a later one replaces (revisions). */
export function currentObservations(observations: any[]) {
  const replaced = new Set(observations.map((o) => o.response.replaces));
  return observations.filter((o) => !replaced.has(o.id));
}

const r3 = (x: number) => Math.round(x * 1000) / 1000;
const union = (sets: Set<string>[]) => new Set(sets.flatMap((s) => [...s]));

/** +1 for features of what was chosen, -1 for what was turned down.
 *  With several alternatives only the features that differ count. */
export function tallyProfile(observations: any[], subject: string, sessionId: string) {
  const obs = currentObservations(observations);
  const score: Record<string, number> = {}, n: Record<string, number> = {};
  const bump = (f: string, d: number) => { score[f] = (score[f] ?? 0) + d; n[f] = (n[f] ?? 0) + 1; };
  const counts: Record<string, number> = { selected: 0, rejected_all: 0, unsure: 0 };
  for (const ob of obs) {
    const alts = ob.scenario.alternatives, resp = ob.response;
    counts[resp.outcome] += 1;
    const fsets: Record<string, Set<string>> = Object.fromEntries(alts.map((a: any) => [a.id, featuresOf(a)]));
    if (resp.outcome === "unsure") continue;
    if (resp.outcome === "rejected_all") {
      for (const f of union(Object.values(fsets))) bump(f, -1);
      continue;
    }
    const chosen = fsets[resp.choice];
    const others = alts.length > 1 ? union(Object.entries(fsets).filter(([k]) => k !== resp.choice).map(([, s]) => s)) : new Set<string>();
    const pos = alts.length === 1 ? chosen : new Set([...chosen].filter((f) => !others.has(f)));
    const neg = alts.length === 1 ? new Set<string>() : new Set([...others].filter((f) => !chosen.has(f)));
    for (const f of pos) bump(f, 1);
    for (const f of neg) bump(f, -1);
  }
  const decisive = counts.selected + counts.rejected_all;
  const features: Record<string, any> = {};
  for (const f of Object.keys(score).sort()) {
    features[f] = { weight: r3(score[f] / n[f]), confidence: r3(n[f] / (n[f] + 3)), n: n[f] };
  }
  const trained_on: any = { observation_count: observations.length };
  if (observations.length) trained_on.last_observation_id = observations[observations.length - 1].id;
  trained_on.vocabulary_version = vocab.VERSION;
  return {
    schema_version: SCHEMA_VERSION,
    kind: "profile",
    id: `prof_${sessionId.slice(sessionId.indexOf("_") + 1)}`,
    subject_id: subject,
    created_at: now(),
    producer: PRODUCER,
    model: { name: "tally_baseline", version: "0.2.0",
             params: { confidence: "n/(n+3)", parents_included: true, revisions: "latest_wins" } },
    trained_on,
    bias: decisive ? r3((counts.selected - counts.rejected_all) / decisive) : 0.0,
    features,
    ext: { session_id: sessionId, outcome_counts: counts, observations_used: obs.length } as any,
  };
}
