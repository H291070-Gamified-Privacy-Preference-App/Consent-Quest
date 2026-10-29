#!/usr/bin/env python3
"""Validate contract documents (.json or .jsonl) against the schemas and lint vocabulary terms.

Usage:  python validate.py examples/*.json observations.jsonl
Exit code 1 if any document fails schema validation. Vocabulary issues are warnings,
so a new term never blocks the pipeline; it is flagged for adding to vocabulary.json.
"""
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

ROOT = Path(__file__).parent
SCHEMA_DIR = ROOT / "schemas"
KIND_TO_SCHEMA = {
    "observation": "observation.schema.json",
    "scenario_request": "scenario-request.schema.json",
    "detection": "detection.schema.json",
    "decision": "decision.schema.json",
    "profile": "profile.schema.json",
}
SUPPORTED_MAJOR = 0
TERM_DIMENSIONS = {"data", "recipient", "purpose", "retention", "precision", "processing"}


def load_registry():
    resources = []
    for path in SCHEMA_DIR.glob("*.schema.json"):
        schema = json.loads(path.read_text())
        res = Resource.from_contents(schema)
        resources.append((schema["$id"], res))
        resources.append((path.name, res))
    return Registry().with_resources(resources)


REGISTRY = load_registry()
VOCAB = json.loads((ROOT / "vocabulary.json").read_text())
KNOWN = {dim: set(spec["terms"]) for dim, spec in VOCAB["dimensions"].items()}


def validator_for(kind):
    path = SCHEMA_DIR / KIND_TO_SCHEMA[kind]
    schema = json.loads(path.read_text())
    return Draft202012Validator(schema, registry=REGISTRY, format_checker=FormatChecker())


def nearest_known(dim, term):
    parts = term.split(".")
    while parts:
        if ".".join(parts) in KNOWN.get(dim, set()):
            return ".".join(parts)
        parts.pop()
    return None


def lint_terms(obj, path="$"):
    """Yield warnings for dimension values not in the vocabulary."""
    if isinstance(obj, dict):
        for key, val in obj.items():
            p = f"{path}.{key}"
            if key in TERM_DIMENSIONS and isinstance(val, str) and val != "unknown":
                if val not in KNOWN[key]:
                    parent = nearest_known(key, val)
                    hint = f"falls back to '{parent}'" if parent else "no known parent"
                    yield f"{p}: '{val}' not in vocabulary ({hint})"
            elif key == "fixed" and isinstance(val, dict):
                for dim, term in val.items():
                    if dim in KNOWN and term != "unknown" and term not in KNOWN[dim]:
                        yield f"{p}.{dim}: '{term}' not in vocabulary"
            elif key == "targets" and isinstance(val, list):
                for i, t in enumerate(val):
                    dim, term = t.get("dimension"), t.get("term")
                    if dim in KNOWN and term not in KNOWN[dim]:
                        yield f"{p}[{i}]: '{dim}.{term}' not in vocabulary"
            yield from lint_terms(val, p)
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            yield from lint_terms(item, f"{path}[{i}]")


def check(doc, label):
    kind = doc.get("kind")
    if kind not in KIND_TO_SCHEMA:
        return [f"unknown kind {kind!r}"], []
    version = str(doc.get("schema_version", ""))
    errors = []
    if version.split(".")[0].isdigit() and int(version.split(".")[0]) != SUPPORTED_MAJOR:
        errors.append(f"schema_version {version} has an unsupported MAJOR version")
    for err in sorted(validator_for(kind).iter_errors(doc), key=lambda e: list(e.absolute_path)):
        loc = "$" + "".join(f"[{p}]" if isinstance(p, int) else f".{p}" for p in err.absolute_path)
        errors.append(f"{loc}: {err.message}")
    return errors, list(lint_terms(doc))


def iter_docs(path):
    if path.suffix == ".jsonl":
        for n, line in enumerate(path.read_text().splitlines(), 1):
            if line.strip():
                yield f"{path.name}:{n}", json.loads(line)
    else:
        yield path.name, json.loads(path.read_text())


def main(argv):
    failed = 0
    for arg in argv:
        for label, doc in iter_docs(Path(arg)):
            errors, warnings = check(doc, label)
            status = "FAIL" if errors else "ok  "
            print(f"{status} {label} ({doc.get('kind')})")
            for e in errors:
                print(f"     error: {e}")
            for w in warnings:
                print(f"     warn:  {w}")
            failed += bool(errors)
    print(f"\n{failed} document(s) failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
