"""Plain-language labels for vocabulary codes, read from contract/vocabulary.json."""
import json

from .settings import CONTRACT_DIR

_V = json.loads((CONTRACT_DIR / "vocabulary.json").read_text())
VERSION = _V["vocabulary_version"]

DIM_TITLES = {
    "data": "What",
    "precision": "How exact",
    "recipient": "Who gets it",
    "purpose": "Why",
    "retention": "How long",
    "processing": "What they do",
}
CARD_ORDER = ["data", "precision", "recipient", "purpose", "retention"]
CORE = ("data", "recipient", "purpose", "retention")


def terms(dim):
    return list(_V["dimensions"].get(dim, {}).get("terms", {}))


def known(dim, term):
    return term == "unknown" or term in _V["dimensions"].get(dim, {}).get("terms", {})


def label(dim, term):
    if term == "unknown":
        return "Not stated"
    table = _V["dimensions"].get(dim, {}).get("terms", {})
    t = term
    while t:  # back off to the nearest known parent
        if t in table:
            return table[t]["label"]
        t = t.rpartition(".")[0]
    return term.replace("_", " ").replace(".", " / ")


def card_rows(alt):
    """[(dimension, title, label)] for an alternative, in display order."""
    return [(d, DIM_TITLES[d], label(d, alt[d])) for d in CARD_ORDER if d in alt]


def feature_label(key):
    """'purpose.advertising.personalised' -> 'Why: Personalised ads'."""
    dim, _, term = key.partition(".")
    return f"{DIM_TITLES.get(dim, dim)}: {label(dim, term)}"
