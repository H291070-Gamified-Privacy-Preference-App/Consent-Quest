#!/usr/bin/env python3
"""Validate game output against the contract schemas and lint vocabulary terms.

    python tools/validate.py                       # latest session in output/
    python tools/validate.py output/ses_*/*.json*  # specific files (.json or .jsonl)

Exit code 1 if any document fails schema validation. Unknown vocabulary terms are warnings.
"""
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_DIR = ROOT / "contract" / "schemas"
KIND_TO_SCHEMA = {
    "observation": "observation.schema.json",
    "scenario_request": "scenario-request.schema.json",
    "profile": "profile.schema.json",
}
TERM_DIMS = {"data", "recipient", "purpose", "retention", "precision", "processing"}


def registry():
    res = []
    for p in SCHEMA_DIR.glob("*.schema.json"):
        schema = json.loads(p.read_text())
        r = Resource.from_contents(schema)
        res += [(schema["$id"], r), (p.name, r)]
    return Registry().with_resources(res)


REG = registry()
VOCAB = json.loads((ROOT / "contract" / "vocabulary.json").read_text())
KNOWN = {d: set(s["terms"]) for d, s in VOCAB["dimensions"].items()}
VALIDATORS = {k: Draft202012Validator(json.loads((SCHEMA_DIR / f).read_text()), registry=REG,
                                      format_checker=FormatChecker())
              for k, f in KIND_TO_SCHEMA.items()}


def lint(obj, path="$"):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in TERM_DIMS and isinstance(v, str) and v != "unknown" and v not in KNOWN[k]:
                yield f"{path}.{k}: '{v}' not in vocabulary"
            yield from lint(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, x in enumerate(obj):
            yield from lint(x, f"{path}[{i}]")


def docs(path):
    if path.suffix == ".jsonl":
        for n, line in enumerate(path.read_text().splitlines(), 1):
            if line.strip():
                yield f"{path.name}:{n}", json.loads(line)
    else:
        yield path.name, json.loads(path.read_text())


def main(args):
    if not args:
        sessions = sorted((p.parent for p in (ROOT / "output").glob("*/observations.jsonl")),
                          key=lambda d: d.stat().st_mtime)
        if not sessions:
            print("No sessions in output/. Play a shift (or Calibrate) first.")
            return 1
        args = [str(p) for p in sorted(sessions[-1].glob("*.json*"))]
        print(f"Validating {sessions[-1].name}")
    failed = total = 0
    for a in args:
        for label, doc in docs(Path(a)):
            total += 1
            v = VALIDATORS.get(doc.get("kind"))
            errs = [f"unknown kind {doc.get('kind')!r}"] if v is None else [
                f"{'/'.join(map(str, e.absolute_path)) or '$'}: {e.message}" for e in v.iter_errors(doc)]
            warns = list(lint(doc))
            if errs or warns:
                print(f"{'FAIL' if errs else 'ok  '} {label}")
                for e in errs:
                    print(f"     error: {e}")
                for w in warns:
                    print(f"     warn:  {w}")
            failed += bool(errs)
    print(f"{total - failed}/{total} documents valid")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
