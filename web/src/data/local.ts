/** The browser's "output/" folder: everything is kept in localStorage.
 *
 *   subject_id                pseudonymous player id, reused across sessions
 *   sessions                  index of sessions [{session_id, mode, started_at, finished}]
 *   obs.<session_id>          observations (one per decision, append-only)
 *   profile.<session_id>      tally-model profile
 *   education_log             chapter completions (not part of the contract)
 *   banner                    what the player did with the opening consent banner
 */
import { strToU8, zipSync } from "fflate";
import { hexToken } from "../engine/rng";
import { load, save } from "../engine/storage";

export interface SessionInfo { session_id: string; mode: string; started_at: string; finished: boolean }

export function subjectId(): string {
  let sid = load<string | null>("subject_id", null);
  if (!sid) {
    sid = "u_" + hexToken(4);
    save("subject_id", sid);
  }
  return sid;
}

export function sessions(): SessionInfo[] {
  return load<SessionInfo[]>("sessions", []);
}

export function addSession(info: SessionInfo) {
  save("sessions", [...sessions(), info]);
}

export function markFinished(session_id: string) {
  save("sessions", sessions().map((s) => (s.session_id === session_id ? { ...s, finished: true } : s)));
}

export function observations(session_id: string): any[] {
  return load<any[]>(`obs.${session_id}`, []);
}

export function appendObservation(session_id: string, doc: any) {
  save(`obs.${session_id}`, [...observations(session_id), doc]);
}

export function profile(session_id: string): any | null {
  return load<any | null>(`profile.${session_id}`, null);
}

export function saveProfile(session_id: string, doc: any) {
  save(`profile.${session_id}`, doc);
}

export function educationLog(): any[] {
  return load<any[]>("education_log", []);
}

export function appendEducation(rec: any) {
  save("education_log", [...educationLog(), rec]);
}

export const jsonl = (docs: any[]) => docs.map((d) => JSON.stringify(d)).join("\n") + (docs.length ? "\n" : "");

/** A zip laid out exactly like the prototype's output/ folder. */
export function exportZip(only?: string): Uint8Array {
  const files: Record<string, Uint8Array> = {};
  files["output/subject_id.txt"] = strToU8(subjectId() + "\n");
  for (const s of sessions()) {
    if (only && s.session_id !== only) continue;
    const obs = observations(s.session_id);
    if (!obs.length) continue;
    files[`output/${s.session_id}/observations.jsonl`] = strToU8(jsonl(obs));
    const p = profile(s.session_id);
    if (p) files[`output/${s.session_id}/profile.json`] = strToU8(JSON.stringify(p, null, 2));
  }
  if (!only) {
    const edu = educationLog();
    if (edu.length) files["output/education_log.jsonl"] = strToU8(jsonl(edu));
    const b = load<any>("banner", null);
    if (b) files["output/consent_banner.json"] = strToU8(JSON.stringify(b, null, 2));
  }
  return zipSync(files);
}

export function download(name: string, data: Uint8Array | string, type = "application/zip") {
  const blob = new Blob([data as BlobPart], { type });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  document.body.appendChild(a);
  a.click();
  setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
}
