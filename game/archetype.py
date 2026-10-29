"""Early 'first read' archetype, shown after the first shift as a reward.

Requests are tagged role = "benign" (data used for the service, or by a
contractor) or "risky" (advertisers, brokers, sale, AI training). This is only
a first impression; the profile model is what actually counts.
"""

ARCHETYPES = {
    "vault_guardian": ("The Vault Guardian",
                       "You kept the gate shut, even for harmless-looking requests. Your data stays locked up unless there's a very good reason."),
    "context_keeper": ("The Context Keeper",
                       "You let data through when it makes the app work, and stopped it when it was heading to advertisers or brokers. Context is everything to you."),
    "negotiator": ("The Negotiator",
                   "You don't just say yes or no. You look for the smaller deal: less exact, kept for less time, shared with fewer people."),
    "pragmatist": ("The Pragmatist",
                   "You weigh each request on its merits. Sometimes the perk is worth it, sometimes it isn't."),
    "open_book": ("The Open Book",
                  "You're comfortable with most requests, even when data travels far. Convenience usually wins."),
}


def classify(stamps):
    """stamps: list of (role, stamp) with stamp in allow / limit / deny / hold."""
    allowed = {"benign": 0, "risky": 0}
    limited = 0
    for role, stamp in stamps:
        if stamp == "allow":
            allowed[role] += 1
        elif stamp == "limit":
            limited += 1
    if allowed["risky"] >= 2:
        key = "open_book"
    elif limited >= 2:
        key = "negotiator"
    elif allowed["benign"] == 0 and allowed["risky"] == 0:
        key = "vault_guardian"
    elif allowed["risky"] == 0:
        key = "context_keeper"
    else:
        key = "pragmatist"
    name, desc = ARCHETYPES[key]
    return {"id": key, "name": name, "description": desc,
            "allowed_benign": allowed["benign"], "allowed_risky": allowed["risky"], "limited": limited}
