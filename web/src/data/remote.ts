/** Optional upload to the research database (Supabase / PostgREST).
 *
 * Nothing is sent unless BOTH are true:
 *   1. the build has VITE_SUPABASE_URL and VITE_SUPABASE_PUBLISHABLE_KEY, and
 *   2. the player said yes on the real research-consent screen.
 * Rows wait in a queue in localStorage and are retried, so playing offline loses nothing.
 * The publishable key can only INSERT (see web/supabase/schema.sql); nobody can read data with it.
 */
import { load, save } from "../engine/storage";
import { hexToken } from "../engine/rng";
import { subjectId } from "./local";
import { validateDoc } from "./validate";
import { GAME_VERSION } from "../settings";

const URL_ = (import.meta.env.VITE_SUPABASE_URL as string | undefined)?.replace(/\/$/, "");
// New Supabase projects give a publishable key (sb_publishable_...); older ones an "anon" key (eyJ...). Either works.
const KEY = (import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY ?? import.meta.env.VITE_SUPABASE_ANON_KEY) as string | undefined;

/** Publishable keys go in the apikey header only; legacy anon keys (JWTs) also go in Authorization. */
function headers(): Record<string, string> {
  const h: Record<string, string> = { apikey: KEY!, "Content-Type": "application/json" };
  if (KEY!.startsWith("eyJ")) h.Authorization = `Bearer ${KEY}`;
  return h;
}

export const configured = () => !!(URL_ && KEY);

export interface Consent { given: boolean; at: string; version: string }
export const CONSENT_VERSION = "1";

export function consent(): Consent | null {
  return load<Consent | null>("research_consent", null);
}

export function setConsent(given: boolean) {
  save("research_consent", { given, at: new Date().toISOString(), version: CONSENT_VERSION });
  if (given) void flush();
  else save("upload_queue", []);
}

export const sharing = () => configured() && !!consent()?.given;

/** A secret only this browser knows; it lets the player ask the server to delete their rows. */
export function deletionSecret(): string {
  let s = load<string | null>("delete_secret", null);
  if (!s) { s = hexToken(16); save("delete_secret", s); }
  return s;
}

async function sha256(s: string) {
  const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return Array.from(new Uint8Array(b), (x) => x.toString(16).padStart(2, "0")).join("");
}

type Row = { table: string; row: any };

function enqueue(item: Row) {
  if (!sharing()) return;
  save("upload_queue", [...load<Row[]>("upload_queue", []), item]);
  void flush();
}

export function queueSize() { return load<Row[]>("upload_queue", []).length; }

/** A contract document (observation or profile). Invalid documents are kept locally but never uploaded. */
export function uploadDoc(doc: any) {
  const problems = validateDoc(doc);
  if (problems.length) {
    console.error("not uploading invalid document", doc.id, problems);
    return;
  }
  const table = doc.kind === "observation" ? "observations" : "profiles";
  enqueue({ table, row: { id: doc.id, subject_id: doc.subject_id, session_id: doc.session_id ?? doc.ext?.session_id ?? null, created_at: doc.created_at, game_version: GAME_VERSION, doc } });
}

/** Non-contract events: chapter completions, the consent-banner result. */
export function uploadEvent(kind: string, data: any) {
  enqueue({ table: "events", row: { id: `evt_${hexToken(8)}`, subject_id: subjectId(), kind, created_at: new Date().toISOString(), game_version: GAME_VERSION, data } });
}

let flushing = false;
export async function flush() {
  if (!sharing() || flushing) return;
  flushing = true;
  try {
    await registerSubject();
    let q = load<Row[]>("upload_queue", []);
    while (q.length) {
      const { table, row } = q[0];
      const r = await fetch(`${URL_}/rest/v1/${table}`, {
        method: "POST",
        headers: { ...headers(), Prefer: "return=minimal" },
        body: JSON.stringify(row),
      });
      if (!r.ok && r.status !== 409) { console.warn("upload failed", r.status, await r.text()); break; }
      q = load<Row[]>("upload_queue", []).slice(1);
      save("upload_queue", q);
    }
  } catch (e) {
    console.warn("offline, will retry", e);
  } finally {
    flushing = false;
  }
}

async function registerSubject() {
  if (load<boolean>("subject_registered", false)) return;
  const r = await fetch(`${URL_}/rest/v1/subjects`, {
    method: "POST",
    headers: { ...headers(), Prefer: "return=minimal" },
    body: JSON.stringify({ subject_id: subjectId(), secret_hash: await sha256(deletionSecret()), consent_version: CONSENT_VERSION }),
  });
  if (r.ok || r.status === 409) save("subject_registered", true);
}

/** Ask the server to delete everything uploaded for this player. Returns true on success. */
export async function deleteRemote(): Promise<boolean> {
  if (!configured() || !load<boolean>("subject_registered", false)) return true;
  try {
    const r = await fetch(`${URL_}/rest/v1/rpc/delete_my_data`, {
      method: "POST",
      headers: headers(),
      body: JSON.stringify({ p_subject_id: subjectId(), p_secret: deletionSecret() }),
    });
    return r.ok;
  } catch {
    return false;
  }
}

if (typeof window !== "undefined") {
  window.addEventListener("online", () => void flush());
  setInterval(() => void flush(), 30000);
}
