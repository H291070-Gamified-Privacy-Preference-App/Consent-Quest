"""State for one run of the Gatekeeper campaign (the extraction mode).

How gameplay maps to the contract (schema v0.2.0):

  Day stamp      elicitation = direct      format = single (no limits) or choice
                   ALLOW -> selected "req"          (origin requested)
                   LIMIT -> selected "limit_<id>"   (origin counter)
                   DENY  -> rejected_all
                   HOLD  -> unsure   (the request comes back next day, once)
  Night choice   elicitation = situated    format = choice, alternatives origin = option
  Revision       elicitation = revision    same scenario as the original stamp,
                 after a consequence       response.replaces = the stamp it updates
"""
import copy
import json

from . import archetype, vocab
from .records import SessionRecorder
from .settings import CONTENT_DIR

STAMPS = ("allow", "limit", "deny", "hold")
STAMP_WORD = {"allow": "ALLOWED", "limit": "LIMITED", "deny": "DENIED", "hold": "ON HOLD"}


def load(name):
    return json.loads((CONTENT_DIR / "shift" / name).read_text())


class ShiftRun:
    def __init__(self, campaign="campaign.json"):
        self.campaign = load(campaign)
        reg = load("apps.json")
        self.apps, self.people = reg["apps"], reg["people"]
        self.town = load("town.json")
        self.recorder = SessionRecorder("ses")
        self.day = 0                      # index into campaign["days"]
        self.decisions = {}               # request id -> {stamp, choice, obs_id, scenario, day}
        self.held = []                    # request ids to re-ask next day
        self.night_done = set()           # night event ids answered
        self.seen = []                    # consequence ids seen, in order
        self.archetype = None
        self.requests = {r["id"]: r for d in self.campaign["days"] for r in d["requests"]}
        self._validate()

    # --- content helpers ---------------------------------------------------
    def _validate(self):
        problems = []
        for d in self.campaign["days"]:
            for r in d["requests"]:
                for a in self.scenario_for(r)["alternatives"]:
                    problems += [f"{r['id']}: {p}" for p in vocab.check_alternative(a)]
            for ev in d["night"]["events"]:
                for a in ev["alternatives"]:
                    problems += [f"{ev['id']}: {p}" for p in vocab.check_alternative(a)]
            for c in d["night"]["consequences"]:
                for rid in c["when"]:
                    if rid not in self.requests:
                        problems.append(f"{c['id']}: unknown request {rid}")
                if c.get("revise") and c["revise"] not in self.requests:
                    problems.append(f"{c['id']}: unknown revise target")
        if problems:
            raise ValueError("campaign.json problems:\n  " + "\n  ".join(problems))

    @property
    def today(self):
        return self.campaign["days"][self.day]

    @property
    def last_day(self):
        return self.day == len(self.campaign["days"]) - 1

    def speaker(self, who):
        """(display name, face name, voice) for an app id or a person id."""
        if who in self.apps:
            return self.apps[who]["name"], who, self.apps[who].get("voice", 1.0)
        p = self.people.get(who, {"name": who})
        return p["name"], (who if who not in ("you", "phone") else who), p.get("voice", 1.0)

    def scenario_for(self, req):
        app = self.apps[req["app"]]
        base = dict(req["request"], id="req", origin="requested")
        alts = [base]
        for lim in req.get("limits", []):
            alt = dict(req["request"], **lim["changes"], id=f"limit_{lim['id']}", origin="counter")
            alt["label"] = lim["label"]
            alts.append(alt)
        return {
            "scenario_id": req["scenario_id"],
            "format": "choice" if len(alts) > 1 else "single",
            "setting": {"service_category": app["category"], "narrative_id": req["id"], "framing": "neutral"},
            "alternatives": alts,
        }

    def queue(self):
        """Today's requests: yesterday's held requests first."""
        returning = [dict(self.requests[r], returning=True) for r in self.held]
        self.held = []
        return returning + [dict(r) for r in self.today["requests"]]

    # --- recording ------------------------------------------------------------
    def stamp(self, req, stamp, limit_id=None, rt_ms=None):
        scn = self.scenario_for(req)
        outcome, choice = {
            "allow": ("selected", "req"),
            "limit": ("selected", f"limit_{limit_id}"),
            "deny": ("rejected_all", None),
            "hold": ("unsure", None),
        }[stamp]
        returning = bool(req.get("returning"))
        doc = self.recorder.record(
            scn, outcome, choice, rt_ms, elicitation="direct",
            scenario_ext={"phase": "day", "day": self.day + 1, "stamp": stamp, "returning": returning,
                          "consequences_seen": list(self.seen), "campaign": self.campaign["campaign_id"]})
        if stamp == "hold" and not returning and not self.last_day:
            self.held.append(req["id"])
        self.decisions[req["id"]] = {"stamp": stamp, "choice": choice, "obs_id": doc["id"],
                                     "scenario": scn, "day": self.day + 1, "role": req.get("role", "risky")}
        return doc

    def night_choice(self, event, outcome, choice, order, rt_ms=None):
        app_cat = event.get("service_category", "other")
        scn = {"scenario_id": event["scenario_id"], "format": "choice",
               "setting": {"service_category": app_cat, "narrative_id": event["id"], "framing": "neutral"},
               "alternatives": [dict(a, origin="option") for a in event["alternatives"]]}
        self.night_done.add(event["id"])
        return self.recorder.record(
            scn, outcome, choice, rt_ms, elicitation="situated",
            scenario_ext={"phase": "night", "day": self.day + 1, "location": event["at"],
                          "display_order": order, "consequences_seen": list(self.seen),
                          "campaign": self.campaign["campaign_id"]})

    def revise(self, request_id, stamp, limit_id=None, rt_ms=None, trigger=None):
        prev = self.decisions[request_id]
        scn = copy.deepcopy(prev["scenario"])
        outcome, choice = {"allow": ("selected", "req"), "limit": ("selected", f"limit_{limit_id}"),
                           "deny": ("rejected_all", None), "hold": ("unsure", None)}[stamp]
        doc = self.recorder.record(
            scn, outcome, choice, rt_ms, elicitation="revision", replaces=prev["obs_id"],
            scenario_ext={"phase": "night", "day": self.day + 1, "stamp": stamp,
                          "previous_stamp": prev["stamp"], "trigger": trigger,
                          "consequences_seen": list(self.seen), "campaign": self.campaign["campaign_id"]})
        self.decisions[request_id] = dict(prev, stamp=stamp, choice=choice, obs_id=doc["id"])
        return doc

    # --- night ---------------------------------------------------------------
    def consequences(self):
        out = []
        for c in self.today["night"]["consequences"]:
            if all(self.decisions.get(rid, {}).get("stamp") in stamps for rid, stamps in c["when"].items()):
                out.append(c)
        return out

    def see(self, cid):
        if cid not in self.seen:
            self.seen.append(cid)

    def end_day_one(self):
        day1 = [d for d in self.decisions.values() if d["day"] == 1]
        self.archetype = archetype.classify([(d["role"], d["stamp"]) for d in day1])
        return self.archetype

    def finish(self):
        stamps = {}
        for d in self.decisions.values():
            stamps[d["stamp"]] = stamps.get(d["stamp"], 0) + 1
        return self.recorder.write_profile({
            "archetype": self.archetype or self.end_day_one(),
            "campaign": self.campaign["campaign_id"],
            "stamp_counts": stamps,
            "consequences_seen": self.seen,
        })
