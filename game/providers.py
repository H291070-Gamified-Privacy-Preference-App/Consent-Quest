"""Where extraction-mode scenarios come from.

The game only ever calls provider.next_scenario(history, request). Today that
is a hand-written bank or a template generator; later it can be an AI that
reads the model's scenario_request and writes a new scenario. Whatever the
source, its output is checked by validate_scenario() before it is shown, so a
bad generation can never reach the player or the observation log.

Content scenario format (superset of the schema's scenario object):
{
  "scenario_id": "scn_nav_ai",
  "format": "pairwise" | "single",
  "setting": {"service_category": "navigation", "narrative_id": "...", "framing": "neutral"},
  "requester": {"name": "Waypoint", "portrait": "waypoint"},   # presentation only
  "background": "city_street",                                  # presentation only
  "intro": "One or two sentences of story.",                    # presentation only
  "alternatives": [
    {"id": "a", "pitch": "short perk text", "data": "...", "recipient": "...",
     "purpose": "...", "retention": "...", "precision": "...(optional)", "ext": {...}}
  ]
}
"""
import copy
import json
import random

from . import vocab
from .settings import CONTENT_DIR


def validate_scenario(s):
    """Return a list of problems; empty means the scenario is safe to show."""
    errs = []
    for key in ("scenario_id", "format", "alternatives"):
        if key not in s:
            errs.append(f"missing {key}")
    if errs:
        return errs
    alts = s["alternatives"]
    if s["format"] == "single" and len(alts) != 1:
        errs.append("single format needs exactly 1 alternative")
    if s["format"] == "pairwise" and len(alts) != 2:
        errs.append("pairwise format needs exactly 2 alternatives")
    ids = [a.get("id") for a in alts]
    if len(set(ids)) != len(ids):
        errs.append("alternative ids must be unique")
    for a in alts:
        for dim in vocab.CORE:
            if dim not in a:
                errs.append(f"{a.get('id')}: missing {dim}")
        for dim in ("data", "recipient", "purpose", "retention", "precision"):
            if dim in a and not vocab.known(dim, a[dim]):
                errs.append(f"{a.get('id')}: unknown {dim} term '{a[dim]}'")
    return errs


def load_bank(filename):
    data = json.loads((CONTENT_DIR / "calibration" / filename).read_text())
    items = data["scenarios"]
    for s in items:
        problems = validate_scenario(s)
        if problems:
            raise ValueError(f"{filename}: {s.get('scenario_id')}: {problems}")
    return items


class ScenarioProvider:
    name = "base"

    def next_scenario(self, history, request=None):
        """history: observation documents so far. request: optional scenario_request
        document from the model. Return a content scenario dict, or None when done."""
        raise NotImplementedError


class BankProvider(ScenarioProvider):
    """Hand-written scenarios from content/extraction/scenarios.json."""
    name = "bank"

    def __init__(self, filename="scenarios.json", limit=None, seed=None):
        self.items = load_bank(filename)
        random.Random(seed).shuffle(self.items)
        if limit:
            self.items = self.items[:limit]
        self.i = 0

    def __len__(self):
        return len(self.items)

    def next_scenario(self, history, request=None):
        if self.i >= len(self.items):
            return None
        self.i += 1
        return copy.deepcopy(self.items[self.i - 1])


SERVICES = {
    "navigation": ("Waypoint", "waypoint", "city_street", "location.precise",
                   "Waypoint can get you across town. It has two ways to pay for it."),
    "fitness": ("Pulse", "pulse", "gym", "health",
                "Pulse wants your workout data to unlock coaching."),
    "shopping": ("Cartly", "cartly", "market", "financial.purchases",
                 "Cartly wants to remember what you buy."),
    "social_media": ("Chatter", "chatter", "plaza", "social",
                     "Chatter wants access to your friend list."),
    "news": ("Daily Byte", "dailybyte", "cafe", "browsing.history",
             "Daily Byte wants to know what you read."),
}
VARY = {
    "recipient": ["first_party", "processor", "third_party", "third_party.advertiser", "third_party.data_broker"],
    "purpose": ["service", "personalisation", "analytics", "advertising.personalised", "research.ai_training", "sale"],
    "retention": ["session", "short", "long", "indefinite"],
}


class GeneratedProvider(ScenarioProvider):
    """Template generator: holds everything fixed except one or two dimensions.
    A stand-in for AI generation that already follows the same contract."""
    name = "generated"

    def __init__(self, limit=12, seed=None):
        self.limit = limit
        self.rng = random.Random(seed)
        self.n = 0

    def __len__(self):
        return self.limit

    def next_scenario(self, history, request=None):
        if self.n >= self.limit:
            return None
        self.n += 1
        cat = self.rng.choice(list(SERVICES))
        name, portrait, bg, data, intro = SERVICES[cat]
        base = {"data": data, "recipient": "first_party", "purpose": "service", "retention": "short"}
        dims = self.rng.sample(list(VARY), k=self.rng.choice([1, 1, 2]))
        a, b = dict(base), dict(base)
        for d in dims:
            x, y = self.rng.sample(VARY[d], 2)
            a[d], b[d] = x, y
        a.update(id="a", pitch="Offer one")
        b.update(id="b", pitch="Offer two")
        s = {"scenario_id": f"gen_{cat}_{self.n:03d}", "format": "pairwise",
             "setting": {"service_category": cat, "narrative_id": "generated", "framing": "neutral",
                         "ext": {"varied": dims}},
             "requester": {"name": name, "portrait": portrait}, "background": bg,
             "intro": intro, "alternatives": [a, b]}
        assert not validate_scenario(s)
        return s


class TutorialProvider(ScenarioProvider):
    """The preference model's 10 tutorial questions, in the same order for every
    player (content/calibration/tutorial.json, written by tools/make_tutorial.py).
    They give the model its starting point before it chooses questions itself."""
    name = "tutorial"

    def __init__(self, filename="tutorial.json"):
        data = json.loads((CONTENT_DIR / "calibration" / filename).read_text())
        self.title = data.get("title", "TUTORIAL")
        self.intro_lines = data.get("intro_lines", [])
        self.items = load_bank(filename)  # validated, never shuffled
        self.i = 0

    def __len__(self):
        return len(self.items)

    def next_scenario(self, history, request=None):
        if self.i >= len(self.items):
            return None
        self.i += 1
        return copy.deepcopy(self.items[self.i - 1])


class LLMProvider(ScenarioProvider):
    """Future: ask a language model for the next scenario.

    Plan:
      1. Build a prompt from the scenario_request (targets + constraints), the
         allowed vocabulary codes (contract/vocabulary.json) and 2-3 examples
         from scenarios.json.
      2. Ask for JSON in the content scenario format above.
      3. Run validate_scenario(); on failure retry once, then fall back to
         self.fallback so the session never stalls.
      4. Keep the prompt and model id in setting.ext so generated rounds can
         be audited later.
    """
    name = "llm"

    def __init__(self, fallback):
        self.fallback = fallback

    def __len__(self):
        return len(self.fallback)

    def next_scenario(self, history, request=None):
        return self.fallback.next_scenario(history, request)


def make_provider(kind="bank", rounds=None, seed=None):
    if kind == "tutorial":
        return TutorialProvider()
    if kind == "generated":
        return GeneratedProvider(limit=rounds or 12, seed=seed)
    bank = BankProvider(limit=rounds, seed=seed)
    return LLMProvider(fallback=bank) if kind == "llm" else bank
