/** State for one run of the Gatekeeper campaign (port of game/shift.py).
 *
 *  Day stamp      elicitation = direct      format = single (no limits) or choice
 *                   ALLOW -> selected "req"          (origin requested)
 *                   LIMIT -> selected "limit_<id>"   (origin counter)
 *                   DENY  -> rejected_all
 *                   HOLD  -> unsure   (the request comes back next day, once)
 *  Night choice   elicitation = situated    format = choice, alternatives origin = option
 *  Revision       elicitation = revision    same scenario as the original stamp,
 *                 after a consequence       response.replaces = the stamp it updates
 */
import * as archetype from "./archetype";
import { CONTENT } from "./content";
import { SessionRecorder } from "./records";
import * as vocab from "./vocab";
import { Phone } from "./phone";

export const STAMPS = ["allow", "limit", "deny", "hold"] as const;
export const STAMP_WORD: Record<string, string> = { allow: "ALLOWED", limit: "LIMITED", deny: "DENIED", hold: "ON HOLD" };

const OUTCOME: Record<string, [string, string | null]> = {
  allow: ["selected", "req"], deny: ["rejected_all", null], hold: ["unsure", null], limit: ["selected", null],
};

const clone = <T>(x: T): T => JSON.parse(JSON.stringify(x));

export class ShiftRun {
  campaign: any;
  apps: Record<string, any>;
  people: Record<string, any>;
  town: any;
  recorder: SessionRecorder;
  day = 0;
  decisions: Record<string, any> = {};
  held: string[] = [];
  nightDone = new Set<string>();
  seen: string[] = [];
  nightsSkipped: number[] = [];
  archetype: any = null;
  requests: Record<string, any> = {};
  phone: Phone;

  constructor() {
    this.campaign = clone(CONTENT.campaign);
    this.apps = CONTENT.apps.apps;
    this.people = CONTENT.apps.people;
    this.town = CONTENT.town;
    this.recorder = new SessionRecorder("ses", "gatekeeper");
    for (const d of this.campaign.days) for (const r of d.requests) this.requests[r.id] = r;
    this.validate();
    this.phone = new Phone(this);
  }

  private validate() {
    const problems: string[] = [];
    for (const d of this.campaign.days) {
      for (const r of d.requests)
        for (const a of this.scenarioFor(r).alternatives) problems.push(...vocab.checkAlternative(a).map((p) => `${r.id}: ${p}`));
      for (const ev of d.night.events)
        for (const a of ev.alternatives) problems.push(...vocab.checkAlternative(a).map((p) => `${ev.id}: ${p}`));
      for (const c of d.night.consequences) {
        for (const rid of Object.keys(c.when)) if (!(rid in this.requests)) problems.push(`${c.id}: unknown request ${rid}`);
        if (c.revise && !(c.revise in this.requests)) problems.push(`${c.id}: unknown revise target`);
      }
    }
    if (problems.length) throw new Error("campaign.json problems:\n  " + problems.join("\n  "));
  }

  get today() { return this.campaign.days[this.day]; }
  get lastDay() { return this.day === this.campaign.days.length - 1; }

  /** [display name, face name, voice] for an app id or a person id. */
  speaker(who: string): [string, string, number] {
    if (who in this.apps) return [this.apps[who].name, who, this.apps[who].voice ?? 1];
    const p = this.people[who] ?? { name: who };
    return [p.name, who, p.voice ?? 1];
  }

  scenarioFor(req: any) {
    const app = this.apps[req.app];
    const alts: any[] = [{ ...req.request, id: "req", origin: "requested" }];
    for (const lim of req.limits ?? []) {
      alts.push({ ...req.request, ...lim.changes, id: `limit_${lim.id}`, origin: "counter", label: lim.label });
    }
    return {
      scenario_id: req.scenario_id,
      format: alts.length > 1 ? "choice" : "single",
      setting: { service_category: app.category, narrative_id: req.id, framing: "neutral" },
      alternatives: alts,
    };
  }

  /** Today's requests: yesterday's held requests first. */
  queue() {
    const returning = this.held.map((r) => ({ ...this.requests[r], returning: true }));
    this.held = [];
    return [...returning, ...this.today.requests.map((r: any) => ({ ...r }))];
  }

  // --- recording --------------------------------------------------------------
  stamp(req: any, stamp: string, limitId: string | null = null, rtMs: number | null = null) {
    const scn = this.scenarioFor(req);
    const [outcome, base] = OUTCOME[stamp];
    const choice = stamp === "limit" ? `limit_${limitId}` : base;
    const returning = !!req.returning;
    const doc = this.recorder.record(scn, outcome, choice, rtMs, {
      phase: "day", day: this.day + 1, stamp, returning,
      consequences_seen: [...this.seen], campaign: this.campaign.campaign_id,
    }, "direct");
    if (stamp === "hold" && !returning && !this.lastDay) this.held.push(req.id);
    this.decisions[req.id] = { stamp, choice, obs_id: doc.id, scenario: scn, day: this.day + 1, role: req.role ?? "risky" };
    this.phone.onStamp(req, stamp);
    return doc;
  }

  nightChoice(event: any, outcome: string, choice: string | null, order: string[], rtMs: number | null = null) {
    const scn = {
      scenario_id: event.scenario_id, format: "choice",
      setting: { service_category: event.service_category ?? "other", narrative_id: event.id, framing: "neutral" },
      alternatives: event.alternatives.map((a: any) => ({ ...a, origin: "option" })),
    };
    this.nightDone.add(event.id);
    const doc = this.recorder.record(scn, outcome, choice, rtMs, {
      phase: "night", day: this.day + 1, location: event.at, display_order: order,
      consequences_seen: [...this.seen], campaign: this.campaign.campaign_id,
    }, "situated");
    this.phone.onNightChoice(event, outcome, choice);
    return doc;
  }

  revise(requestId: string, stamp: string, limitId: string | null = null, rtMs: number | null = null, trigger: string | null = null) {
    const prev = this.decisions[requestId];
    const scn = clone(prev.scenario);
    const [outcome, base] = OUTCOME[stamp];
    const choice = stamp === "limit" ? `limit_${limitId}` : base;
    const doc = this.recorder.record(scn, outcome, choice, rtMs, {
      phase: "night", day: this.day + 1, stamp, previous_stamp: prev.stamp, trigger,
      consequences_seen: [...this.seen], campaign: this.campaign.campaign_id,
    }, "revision", prev.obs_id);
    this.decisions[requestId] = { ...prev, stamp, choice, obs_id: doc.id };
    if (stamp !== prev.stamp) this.phone.onStamp(this.requests[requestId], stamp, true);
    return doc;
  }

  // --- night ----------------------------------------------------------------------
  consequences() {
    return this.today.night.consequences.filter((c: any) =>
      Object.entries(c.when).every(([rid, stamps]) => (stamps as string[]).includes(this.decisions[rid]?.stamp)));
  }

  see(cid: string) {
    if (!this.seen.includes(cid)) this.seen.push(cid);
  }

  endDayOne() {
    const day1 = Object.values(this.decisions).filter((d: any) => d.day === 1);
    this.archetype = archetype.classify(day1.map((d: any) => [d.role, d.stamp]));
    return this.archetype;
  }

  /** Skip tonight entirely (Settings or the gate log). Nothing is recorded for the night. */
  skipNight() {
    this.nightsSkipped.push(this.day + 1);
  }

  finish() {
    const stamps: Record<string, number> = {};
    for (const d of Object.values(this.decisions) as any[]) stamps[d.stamp] = (stamps[d.stamp] ?? 0) + 1;
    const ext: any = {
      archetype: this.archetype ?? this.endDayOne(),
      campaign: this.campaign.campaign_id,
      stamp_counts: stamps,
      consequences_seen: this.seen,
    };
    if (this.nightsSkipped.length) ext.nights_skipped = this.nightsSkipped;
    return this.recorder.writeProfile(ext);
  }
}
