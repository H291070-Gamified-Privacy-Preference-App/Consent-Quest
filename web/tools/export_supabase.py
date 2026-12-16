#!/usr/bin/env python3
"""Export everything players shared, laid out exactly like the prototype's output/ folder,
so the model team can keep reading observations.jsonl files.

    set SUPABASE_URL=https://YOUR-PROJECT.supabase.co
    set SUPABASE_SECRET_KEY=sb_secret_...   (Project Settings > API Keys > Secret keys; never put it in the game)
    python tools/export_supabase.py --out export/

Result:
    export/<subject_id>/<session_id>/observations.jsonl   one observation per line, in round order
    export/<subject_id>/<session_id>/profile.json
    export/<subject_id>/education_log.jsonl
    export/<subject_id>/consent_banner.json
    export/all_observations.jsonl                         every observation, one file
Then check it with the contract's validator:  python ../contract/validate.py export/*/*/observations.jsonl
Only the Python standard library is needed.
"""
import argparse
import json
import os
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path


def auth(key):
    """New secret keys (sb_secret_...) go in apikey only; legacy service_role JWTs also in Authorization."""
    return {"apikey": key, **({"Authorization": f"Bearer {key}"} if key.startswith("eyJ") else {})}


def fetch(base, key, table, order):
    rows, start, page = [], 0, 1000
    while True:
        req = urllib.request.Request(f"{base}/rest/v1/{table}?select=*&order={order}",
                                     headers=auth(key) | {"Range-Unit": "items", "Range": f"{start}-{start + page - 1}"})
        with urllib.request.urlopen(req) as r:
            batch = json.loads(r.read())
        rows += batch
        if len(batch) < page:
            return rows
        start += page


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="export")
    a = p.parse_args()
    base = os.environ.get("SUPABASE_URL", "").rstrip("/")
    key = os.environ.get("SUPABASE_SECRET_KEY") or os.environ.get("SUPABASE_SERVICE_KEY", "")
    if not base or not key:
        sys.exit("Set SUPABASE_URL and SUPABASE_SECRET_KEY first (see web/supabase/SETUP.md).")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    obs = fetch(base, key, "observations", "session_id,created_at")
    by_session = defaultdict(list)
    for r in obs:
        by_session[(r["subject_id"], r["session_id"])].append(r["doc"])
    with (out / "all_observations.jsonl").open("w", encoding="utf-8") as allf:
        for (subject, session), docs in sorted(by_session.items()):
            docs.sort(key=lambda d: d["round"])
            d = out / subject / session
            d.mkdir(parents=True, exist_ok=True)
            with (d / "observations.jsonl").open("w", encoding="utf-8") as f:
                for doc in docs:
                    line = json.dumps(doc, ensure_ascii=False) + "\n"
                    f.write(line)
                    allf.write(line)

    for r in fetch(base, key, "profiles", "created_at"):
        d = out / r["subject_id"] / (r["session_id"] or r["doc"].get("ext", {}).get("session_id", "unknown"))
        d.mkdir(parents=True, exist_ok=True)
        (d / "profile.json").write_text(json.dumps(r["doc"], indent=2, ensure_ascii=False), encoding="utf-8")

    edu = defaultdict(list)
    for r in fetch(base, key, "events", "created_at"):
        d = out / r["subject_id"]
        d.mkdir(parents=True, exist_ok=True)
        if r["kind"] == "education_complete":
            edu[r["subject_id"]].append(r["data"])
        elif r["kind"] == "consent_banner":
            (d / "consent_banner.json").write_text(json.dumps(r["data"], indent=2), encoding="utf-8")
    for subject, recs in edu.items():
        (out / subject / "education_log.jsonl").write_text("".join(json.dumps(x) + "\n" for x in recs), encoding="utf-8")

    players = {s for s, _ in by_session}
    print(f"{len(obs)} observations from {len(by_session)} sessions and {len(players)} players -> {out}/")


if __name__ == "__main__":
    main()
