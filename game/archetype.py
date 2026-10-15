"""Cold-start 'sorting' result from the five quick-fire questions.

Each quiz scenario is tagged role = "benign" (data used for the service or by
a contractor) or "risky" (advertisers, brokers, sale, AI training). The
archetype is only a first impression shown as an early reward; the main
rounds and the real model refine it.
"""

ARCHETYPES = {
    "vault_guardian": ("The Vault Guardian",
                       "You turned down almost every deal, even the harmless-looking ones. Your data stays locked up unless there's a very good reason."),
    "context_keeper": ("The Context Keeper",
                       "You share when it makes the service work, and refuse when it goes to advertisers, brokers or AI training. Context is everything to you."),
    "pragmatist": ("The Pragmatist",
                   "You weigh each deal on its merits: sometimes the perk is worth it, sometimes it isn't."),
    "open_book": ("The Open Book",
                  "You're comfortable with most deals, even when data travels far. Convenience usually wins."),
}


def classify(quiz_scenarios, quiz_observations):
    roles = {s["scenario_id"]: s.get("role", "risky") for s in quiz_scenarios}
    benign = risky = 0
    for ob in quiz_observations:
        if ob["response"]["outcome"] != "selected":
            continue
        if roles.get(ob["scenario"]["scenario_id"]) == "benign":
            benign += 1
        else:
            risky += 1
    if risky >= 2:
        key = "open_book"
    elif benign >= 1 and risky == 0:
        key = "context_keeper"
    elif benign == 0 and risky == 0:
        key = "vault_guardian"
    else:
        key = "pragmatist"
    name, desc = ARCHETYPES[key]
    return {"id": key, "name": name, "description": desc,
            "accepted_benign": benign, "accepted_risky": risky}
