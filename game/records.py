"""Writes contract documents (schema v0.1.0).

observations.jsonl  one observation per answered round, appended immediately
profile.json        written at the end of a session by a simple tally model

The tally model is a placeholder so the game can show results and produce a
valid profile. The real preference model consumes observations.jsonl and
replaces it; observations are the source of truth.
"""
import json
import secrets
from collections import defaultdict
from datetime import datetime, timezone

from . import vocab
from .settings import GAME_VERSION, OUTPUT_DIR, SCHEMA_VERSION

ALT_KEYS = {"id", "data", "recipient", "purpose", "retention", "precision", "processing",
            "retention_period", "recipient_name", "recipient_domain", "ext"}
SETTING_KEYS = {"service_category", "narrative_id", "framing", "ext"}
PRODUCER = {"component": "game", "version": GAME_VERSION}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def subject_id():
    """Pseudonymous id kept on this machine so several sessions belong to one player."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / "subject_id.txt"
    if path.exists():
        return path.read_text().strip()
    sid = "u_" + secrets.token_hex(4)
    path.write_text(sid + "\n")
    return sid


def to_schema_scenario(content, ext=None):
    """Strip presentation fields (pitch, intro, art) from a content scenario."""
    out = {"scenario_id": content["scenario_id"], "format": content["format"]}
    if content.get("setting"):
        out["setting"] = {k: v for k, v in content["setting"].items() if k in SETTING_KEYS}
    out["alternatives"] = [{k: v for k, v in a.items() if k in ALT_KEYS}
                           for a in content["alternatives"]]
    if ext:
        out["ext"] = ext
    return out


class SessionRecorder:
    def __init__(self):
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.session_id = f"ses_{stamp}_{secrets.token_hex(2)}"
        self.subject_id = subject_id()
        self.dir = OUTPUT_DIR / self.session_id
        self.dir.mkdir(parents=True, exist_ok=True)
        self.obs_path = self.dir / "observations.jsonl"
        self.profile_path = self.dir / "profile.json"
        self.observations = []

    def record(self, content_scenario, outcome, choice=None, response_time_ms=None,
               scenario_ext=None, request_id=None):
        rnd = len(self.observations)
        response = {"outcome": outcome}
        if outcome == "selected":
            response["choice"] = choice
        if response_time_ms is not None:
            response["response_time_ms"] = int(response_time_ms)
        doc = {
            "schema_version": SCHEMA_VERSION,
            "kind": "observation",
            "id": f"obs_{self.session_id[4:]}_{rnd:03d}",
            "subject_id": self.subject_id,
            "created_at": now(),
            "producer": PRODUCER,
            "source": "game",
            "session_id": self.session_id,
            "round": rnd,
            "scenario": to_schema_scenario(content_scenario, scenario_ext),
            "response": response,
        }
        if request_id:
            doc["request_id"] = request_id
        with self.obs_path.open("a", encoding="utf-8") as f:  # append-only, flushed per round
            f.write(json.dumps(doc, ensure_ascii=False) + "\n")
        self.observations.append(doc)
        return doc

    def write_profile(self, archetype=None):
        profile = tally_profile(self.observations, self.subject_id, self.session_id)
        if archetype:
            profile["ext"]["archetype"] = archetype
        self.profile_path.write_text(json.dumps(profile, indent=2, ensure_ascii=False))
        return profile


# --- placeholder model ------------------------------------------------------

def features_of(alt):
    """Feature keys for an alternative, including parents: location.precise also counts as location."""
    feats = set()
    for dim in ("data", "recipient", "purpose", "retention", "precision"):
        term = alt.get(dim)
        if not term or term == "unknown":
            continue
        parts = term.split(".")
        for i in range(1, len(parts) + 1):
            feats.add(f"{dim}.{'.'.join(parts[:i])}")
    return feats


def tally_profile(observations, subject, session_id):
    """+1 for features of what was chosen, -1 for what was turned down.
    In a pairwise round only the features that differ between offers count."""
    score, n = defaultdict(float), defaultdict(int)
    counts = {"selected": 0, "rejected_all": 0, "unsure": 0}
    for ob in observations:
        alts = ob["scenario"]["alternatives"]
        resp = ob["response"]
        counts[resp["outcome"]] += 1
        fsets = {a["id"]: features_of(a) for a in alts}
        if resp["outcome"] == "unsure":
            continue
        if resp["outcome"] == "rejected_all":
            for f in set().union(*fsets.values()):
                score[f] -= 1
                n[f] += 1
            continue
        chosen = fsets[resp["choice"]]
        others = set().union(*(s for k, s in fsets.items() if k != resp["choice"]))
        if len(alts) == 1:
            pos, neg = chosen, set()
        else:
            pos, neg = chosen - others, others - chosen
        for f in pos:
            score[f] += 1
            n[f] += 1
        for f in neg:
            score[f] -= 1
            n[f] += 1
    decisive = counts["selected"] + counts["rejected_all"]
    features = {f: {"weight": round(score[f] / n[f], 3),
                    "confidence": round(n[f] / (n[f] + 3), 3),
                    "n": n[f]} for f in sorted(score)}
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "profile",
        "id": f"prof_{session_id[4:]}",
        "subject_id": subject,
        "created_at": now(),
        "producer": PRODUCER,
        "model": {"name": "tally_baseline", "version": "0.1.0",
                  "params": {"confidence": "n/(n+3)", "parents_included": True}},
        "trained_on": {"observation_count": len(observations),
                       **({"last_observation_id": observations[-1]["id"]} if observations else {}),
                       "vocabulary_version": vocab.VERSION},
        "bias": round((counts["selected"] - counts["rejected_all"]) / decisive, 3) if decisive else 0.0,
        "features": features,
        "ext": {"session_id": session_id, "outcome_counts": counts},
    }
