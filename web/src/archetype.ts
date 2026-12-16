/** Early 'first read' archetype, shown after the first shift (port of game/archetype.py). */
const ARCHETYPES: Record<string, [string, string]> = {
  vault_guardian: ["The Vault Guardian",
    "You kept the gate shut, even for harmless-looking requests. Your data stays locked up unless there's a very good reason."],
  context_keeper: ["The Context Keeper",
    "You let data through when it makes the app work, and stopped it when it was heading to advertisers or brokers. Context is everything to you."],
  negotiator: ["The Negotiator",
    "You don't just say yes or no. You look for the smaller deal: less exact, kept for less time, shared with fewer people."],
  pragmatist: ["The Pragmatist",
    "You weigh each request on its merits. Sometimes the perk is worth it, sometimes it isn't."],
  open_book: ["The Open Book",
    "You're comfortable with most requests, even when data travels far. Convenience usually wins."],
};

export function classify(stamps: [string, string][]) {
  const allowed: Record<string, number> = { benign: 0, risky: 0 };
  let limited = 0;
  for (const [role, stamp] of stamps) {
    if (stamp === "allow") allowed[role] += 1;
    else if (stamp === "limit") limited += 1;
  }
  let key: string;
  if (allowed.risky >= 2) key = "open_book";
  else if (limited >= 2) key = "negotiator";
  else if (allowed.benign === 0 && allowed.risky === 0) key = "vault_guardian";
  else if (allowed.risky === 0) key = "context_keeper";
  else key = "pragmatist";
  const [name, description] = ARCHETYPES[key];
  return { id: key, name, description, allowed_benign: allowed.benign, allowed_risky: allowed.risky, limited };
}
