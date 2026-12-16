/** What the player did with the opening consent banner, and the variables the
 *  fine-print chapter (level4.json) uses to tell them about it. */
import { CONTENT } from "../content";
import { load, save } from "../engine/storage";

export interface BannerResult {
  action: "accept_all" | "reject_all" | "custom" | "dismissed";
  class: "accepted_all" | "partial" | "careful";
  seconds: number;
  opened_manage: boolean;
  tabs_opened: string[];
  terms_scrolled_pct: number;
  clauses_seen: string[];
  purposes: Record<string, boolean>;
  objections: string[];
  terms_rejected: boolean;
  gotchas_accepted: string[];
  banner_version: number;
  at: string;
}

export const BANNER_VERSION = 1;

export function bannerResult(): BannerResult | null {
  return load<BannerResult | null>("banner", null);
}

/** Work out the class and which gotchas were "agreed to". */
export function finalise(r: Omit<BannerResult, "class" | "gotchas_accepted">): BannerResult {
  const b = CONTENT.banner;
  const optional = b.purposes.filter((p: any) => !p.locked).map((p: any) => p.id);
  const allLi = b.legitimate_interest.map((l: any) => l.id);
  const allOff = optional.every((id: string) => !r.purposes[id]);
  const allObjected = allLi.every((id: string) => r.objections.includes(id));
  let cls: BannerResult["class"];
  if (r.action === "accept_all" || r.action === "dismissed") cls = "accepted_all";
  else if (r.action === "reject_all" || (allOff && allObjected)) cls = "careful";
  else cls = "partial";
  const accepted: string[] = [];
  for (const t of b.terms) for (const s of t.sub ?? []) {
    const link = s.linked_to;
    const on = link === "terms" ? !r.terms_rejected
      : link.startsWith("li_") ? !r.objections.includes(link)
      : !!r.purposes[link];
    if (on) accepted.push(s.gotcha);
  }
  return { ...r, class: cls, gotchas_accepted: accepted };
}

export function saveResult(r: BannerResult) { save("banner", r); }

/** Variables for the education engine. */
export function bannerVars(): Record<string, any> {
  const r = bannerResult();
  const b = CONTENT.banner;
  const allG = Object.keys(b.gotchas);
  const clauseText: Record<string, [string, string]> = {};
  for (const t of b.terms) for (const s of t.sub ?? []) clauseText[s.gotcha] = [s.n, s.text];
  const item = (g: string, prefix: string) => ({
    label: `${b.gotchas[g].title}`,
    detail: `${prefix}(Clause ${clauseText[g][0]}) ${b.gotchas[g].explain}`,
  });
  if (!r) return { banner_done: 0, banner_gotchas: allG.map((g) => item(g, "")), gotcha_count: 0, gotcha_total: allG.length };
  const accepted = r.gotchas_accepted;
  const avoided = allG.filter((g) => !accepted.includes(g));
  const actionText: Record<string, string> = {
    accept_all: "clicked 'Accept all & play'", dismissed: "closed the banner with the X (which also counted as yes)",
    reject_all: "clicked 'Reject all'", custom: "saved your own choices",
  };
  return {
    banner_done: 1,
    banner_careful: r.class === "careful" ? 1 : 0,
    banner_partial: r.class === "partial" ? 1 : 0,
    banner_accepted_all: r.class === "accepted_all" ? 1 : 0,
    banner_read: r.clauses_seen.length >= 3 || r.terms_rejected ? 1 : 0,
    banner_terms_rejected: r.terms_rejected ? 1 : 0,
    banner_seconds: Math.max(1, Math.round(r.seconds)),
    banner_action: actionText[r.action],
    banner_manage: r.opened_manage ? "opened 'Manage options'" : "never opened 'Manage options'",
    banner_seen: r.clauses_seen.length,
    gotcha_count: accepted.length,
    gotcha_total: allG.length,
    avoided_count: avoided.length,
    banner_gotchas: accepted.map((g) => item(g, "You agreed. ")),
    banner_avoided: avoided.map((g) => item(g, "You avoided this one. ")),
  };
}
