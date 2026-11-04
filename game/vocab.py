"""Plain-language labels for vocabulary codes, read from contract/vocabulary.json."""
import json

from .settings import CONTRACT_DIR

_V = json.loads((CONTRACT_DIR / "vocabulary.json").read_text())
VERSION = _V["vocabulary_version"]

DIM_TITLES = {
    "data": "WHAT",
    "precision": "HOW EXACT",
    "recipient": "WHO GETS IT",
    "purpose": "WHY",
    "retention": "HOW LONG",
    "processing": "WHAT THEY DO",
}
DIM_HELP = {
    "data": "The kind of personal data the app wants.",
    "precision": "How detailed it is. A city says less than a street; a total says nothing about you alone.",
    "recipient": "Who receives it. The app itself, a contractor working for the app, another company, or the public.",
    "purpose": "What it will be used for. Making the app work is different from ads, selling it, or training AI.",
    "retention": "How long it is kept before it is deleted.",
}
SLIP_ORDER = ["data", "precision", "recipient", "purpose", "retention"]
CORE = ("data", "recipient", "purpose", "retention")
CHECKED = ("data", "recipient", "purpose", "retention", "precision")


def known(dim, term):
    return term == "unknown" or term in _V["dimensions"].get(dim, {}).get("terms", {})


def check_alternative(alt):
    errs = [f"missing {d}" for d in CORE if d not in alt]
    errs += [f"unknown {d} term '{alt[d]}'" for d in CHECKED if d in alt and not known(d, alt[d])]
    return errs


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


def slip_rows(alt):
    """[(dimension, title, label)] in display order. Precision defaults to Exact."""
    rows = []
    for d in SLIP_ORDER:
        if d == "precision":
            rows.append((d, DIM_TITLES[d], label(d, alt.get("precision", "exact"))))
        elif d in alt:
            rows.append((d, DIM_TITLES[d], label(d, alt[d])))
    return rows


def feature_label(key):
    """'purpose.advertising.personalised' -> 'WHY: Personalised ads'."""
    dim, _, term = key.partition(".")
    return f"{DIM_TITLES.get(dim, dim)}: {label(dim, term)}"
