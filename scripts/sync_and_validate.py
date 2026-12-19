#!/usr/bin/env python3
"""Sync and validate the U.S. municipal door-to-door soliciting rules dataset.

Usage:
  python3 scripts/sync_and_validate.py            # fetch live CSV; update repo files only if it changed
  python3 scripts/sync_and_validate.py --rebuild  # regenerate derived files from the committed CSV
  python3 scripts/sync_and_validate.py --check    # verify derived files match the committed CSV (no writes)
  options: --source PATH (use a local CSV instead of fetching), --date YYYY-MM-DD

Exit codes: 0 = ok (changed or unchanged), 1 = validation failure.
When run in GitHub Actions, writes changed=true|false to the GitHub Actions output file.
"""
import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIVE_URL = "https://www.knockfiber.com/research/data/door-to-door-soliciting-rules.csv"
CANONICAL = "https://www.knockfiber.com/research/door-to-door-soliciting-rules"
REPO_URL = "https://github.com/claytoncamera/us-d2d-soliciting-rules-data"
LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/"
TITLE = "U.S. Municipal Door-to-Door Soliciting Rules Dataset"

CSV_PATH = ROOT / "data" / "us-d2d-soliciting-rules.csv"
JSON_PATH = ROOT / "data" / "us-d2d-soliciting-rules.json"
STATES_DIR = ROOT / "data" / "states"
DATAPACKAGE_PATH = ROOT / "datapackage.json"
CHANGELOG_PATH = ROOT / "CHANGELOG.md"

HEADER = ["id", "state", "state_name", "town", "county", "class", "code_section", "instrument",
          "quote", "host", "url", "as_read", "hours_or_sign_rule", "permit_mechanics", "public_note"]
MIN_ROWS = 426
MIN_STATES = 40

FIELD_DESCRIPTIONS = {
    "id": "Stable record identifier, formatted <state>-<town> in lowercase.",
    "state": "Two-letter USPS state abbreviation.",
    "state_name": "Full state name.",
    "town": "Municipality name.",
    "county": "County in which the municipality is located.",
    "class": "Rule classification: permit_required, registration_required, barred, hours_or_sign_rules, unclear_ask_clerk, or not_online.",
    "code_section": "Municipal code chapter, article and section governing door-to-door soliciting.",
    "instrument": "Codification or supplement version of the code that was read.",
    "quote": "Quoted operative clause from the municipal code.",
    "host": "Host of the published municipal code (for example Municode or American Legal).",
    "url": "URL of the source code section.",
    "as_read": "Date (YYYY-MM-DD) on which the source was read.",
    "hours_or_sign_rule": "Hours-of-day limits and posted no-soliciting sign rules, if any.",
    "permit_mechanics": "Permit, registration or license mechanics described in the code, if any.",
    "public_note": "Plain-language summary of what the code provides.",
}


def fail(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def parse(raw):
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        fail("CSV is not valid UTF-8")
    rows = list(csv.reader(io.StringIO(text, newline="")))
    if not rows:
        fail("CSV is empty")
    if rows[0] != HEADER:
        fail(f"unexpected header: {rows[0]}")
    records = rows[1:]
    for i, r in enumerate(records, start=2):
        if len(r) != len(HEADER):
            fail(f"row {i} has {len(r)} columns, expected {len(HEADER)}")
    ids = [r[0] for r in records]
    if len(set(ids)) != len(ids):
        fail("duplicate id values")
    states = sorted({r[1] for r in records})
    if len(records) < MIN_ROWS:
        fail(f"only {len(records)} rows, expected at least {MIN_ROWS}")
    if len(states) < MIN_STATES:
        fail(f"only {len(states)} states, expected at least {MIN_STATES}")
    for r in records:
        if not re.fullmatch(r"[A-Z]{2}", r[1]):
            fail(f"bad state code {r[1]!r} in {r[0]}")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", r[11]):
            fail(f"bad as_read {r[11]!r} in {r[0]}")
    return records


def write_csv(path, rows):
    buf = io.StringIO()
    csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator="\n").writerows(rows)
    path.write_bytes(buf.getvalue().encode("utf-8"))


def dumps(obj):
    return (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def state_groups(records):
    groups = {}
    for r in records:
        groups.setdefault((r[1], r[2]), []).append(r)
    return dict(sorted(groups.items(), key=lambda kv: kv[0][1]))


def build_outputs(raw, records, retrieved):
    """Return {relative_path: bytes} for every derived file."""
    digest = sha256(raw)
    groups = state_groups(records)
    reads = sorted(r[11] for r in records)
    out = {}
    meta = {
        "title": TITLE,
        "publisher": "KnockFiber Research",
        "license": "CC-BY-4.0",
        "license_url": LICENSE_URL,
        "attribution": f"KnockFiber Research, {TITLE}, {CANONICAL} (CC BY 4.0)",
        "canonical_source": CANONICAL,
        "source_csv": LIVE_URL,
        "repository": REPO_URL,
        "retrieved": retrieved,
        "as_read_range": {"from": reads[0], "to": reads[-1]},
        "row_count": len(records),
        "state_count": len(groups),
        "sha256": digest,
        "columns": HEADER,
    }
    out["data/us-d2d-soliciting-rules.json"] = dumps({**meta, "records": [dict(zip(HEADER, r)) for r in records]})

    resources = [{
        "name": "us-d2d-soliciting-rules",
        "path": "data/us-d2d-soliciting-rules.csv",
        "title": TITLE,
        "format": "csv",
        "mediatype": "text/csv",
        "encoding": "utf-8",
        "bytes": len(raw),
        "hash": f"sha256:{digest}",
        "licenses": [{"name": "CC-BY-4.0", "path": LICENSE_URL}],
        "sources": [{"title": "KnockFiber Research: Door-to-Door Soliciting Rules by Town", "path": CANONICAL}],
        "schema": {
            "fields": [field_def(c, records) for c in HEADER],
            "primaryKey": "id",
        },
    }]
    jb = out["data/us-d2d-soliciting-rules.json"]
    resources.append({
        "name": "us-d2d-soliciting-rules-json",
        "path": "data/us-d2d-soliciting-rules.json",
        "title": f"{TITLE} (JSON)",
        "format": "json",
        "mediatype": "application/json",
        "encoding": "utf-8",
        "bytes": len(jb),
        "hash": f"sha256:{sha256(jb)}",
    })
    for (code, name), rows in groups.items():
        rel = f"data/states/{slug(name)}.csv"
        buf = io.StringIO()
        csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator="\n").writerows([HEADER] + rows)
        b = buf.getvalue().encode("utf-8")
        out[rel] = b
        resources.append({
            "name": f"state-{slug(name)}",
            "path": rel,
            "title": f"{name} ({code})",
            "format": "csv",
            "mediatype": "text/csv",
            "encoding": "utf-8",
            "bytes": len(b),
            "hash": f"sha256:{sha256(b)}",
        })
    pkg = {
        "profile": "data-package",
        "name": "us-d2d-soliciting-rules-data",
        "title": TITLE,
        "description": ("Door-to-door soliciting, peddling and solicitor-permit rules for U.S. municipalities, "
                        "compiled from published municipal codes with the quoted operative clause, code section, "
                        "source and read date for each town."),
        "homepage": CANONICAL,
        "version": retrieved[:7].replace("-", "."),
        "created": retrieved + "T00:00:00Z",
        "licenses": [{"name": "CC-BY-4.0", "path": LICENSE_URL, "title": "Creative Commons Attribution 4.0 International"}],
        "authors": [{"title": "KnockFiber Research", "path": CANONICAL}],
        "keywords": ["door-to-door", "soliciting", "solicitor permit", "peddler", "municipal code", "United States", "open data"],
        "sources": [{"title": "KnockFiber Research: Door-to-Door Soliciting Rules by Town", "path": CANONICAL}],
        "resources": resources,
    }
    out["datapackage.json"] = dumps(pkg)
    return out, meta


def field_def(col, records):
    f = {"name": col, "type": "string", "description": FIELD_DESCRIPTIONS[col]}
    if col == "as_read":
        f.update({"type": "date", "format": "%Y-%m-%d"})
    if col == "id":
        f["constraints"] = {"required": True, "unique": True}
    if col in ("state", "town", "class"):
        f.setdefault("constraints", {})["required"] = True
    if col == "class":
        f["constraints"]["enum"] = sorted({r[5] for r in records})
    if col == "url":
        f["format"] = "uri"
    return f


def committed_retrieved():
    if JSON_PATH.exists():
        try:
            return json.loads(JSON_PATH.read_text(encoding="utf-8")).get("retrieved")
        except Exception:
            return None
    return None


def diff_summary(old_records, new_records):
    old = {r[0]: r for r in old_records}
    new = {r[0]: r for r in new_records}
    added = sorted(set(new) - set(old))
    removed = sorted(set(old) - set(new))
    changed = sorted(i for i in set(old) & set(new) if old[i] != new[i])
    parts = []
    if added:
        parts.append(f"{len(added)} added ({', '.join(added)})")
    if removed:
        parts.append(f"{len(removed)} removed ({', '.join(removed)})")
    if changed:
        parts.append(f"{len(changed)} changed ({', '.join(changed)})")
    return "; ".join(parts) or "byte-level change only (no record differences)"


def append_changelog(date, meta, summary):
    entry = (f"## {date}\n\n"
             f"- Synced from {LIVE_URL}.\n"
             f"- {meta['row_count']} towns across {meta['state_count']} states.\n"
             f"- CSV SHA-256: {meta['sha256']}\n"
             f"- Changes: {summary}\n\n")
    text = CHANGELOG_PATH.read_text(encoding="utf-8") if CHANGELOG_PATH.exists() else "# Changelog\n\n"
    marker = "\n## "
    idx = text.find(marker)
    if idx == -1:
        text = text.rstrip("\n") + "\n\n" + entry
    else:
        text = text[:idx + 1] + entry + text[idx + 1:]
    CHANGELOG_PATH.write_text(text, encoding="utf-8")


def set_output(changed):
    p = os.environ.get("GITHUB_OUTPUT")
    if p:
        with open(p, "a", encoding="utf-8") as fh:
            fh.write(f"changed={'true' if changed else 'false'}\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--source")
    ap.add_argument("--date", default=dt.date.today().isoformat())
    a = ap.parse_args()

    current = CSV_PATH.read_bytes() if CSV_PATH.exists() else None
    current_records = parse(current) if current is not None else []

    if a.check or a.rebuild:
        if current is None:
            fail("committed CSV missing")
        retrieved = committed_retrieved() or a.date
        outputs, meta = build_outputs(current, current_records, retrieved)
        if a.rebuild:
            for rel, b in outputs.items():
                (ROOT / rel).parent.mkdir(parents=True, exist_ok=True)
                (ROOT / rel).write_bytes(b)
        stale_states = sorted(p.name for p in STATES_DIR.glob("*.csv")) if STATES_DIR.exists() else []
        expected_states = sorted(Path(r).name for r in outputs if r.startswith("data/states/"))
        problems = []
        if stale_states != expected_states and not a.rebuild:
            problems.append(f"state files differ: {stale_states} vs {expected_states}")
        if a.rebuild and stale_states != expected_states:
            for s in set(stale_states) - set(expected_states):
                (STATES_DIR / s).unlink()
        for rel, b in outputs.items():
            p = ROOT / rel
            if not p.exists() or p.read_bytes() != b:
                problems.append(f"{rel} does not match regenerated content")
        if problems and not a.rebuild:
            for p in problems:
                print("ERROR:", p, file=sys.stderr)
            sys.exit(1)
        print(f"OK: {meta['row_count']} towns, {meta['state_count']} states, sha256 {meta['sha256']}, "
              f"{len(expected_states)} state files, derived files {'rebuilt' if a.rebuild else 'consistent'}")
        set_output(False)
        return

    if a.source:
        raw = Path(a.source).read_bytes()
    else:
        req = urllib.request.Request(LIVE_URL, headers={"User-Agent": "us-d2d-soliciting-rules-data-sync"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            if resp.status != 200:
                fail(f"live CSV returned HTTP {resp.status}")
            raw = resp.read()
    records = parse(raw)
    new_sha = sha256(raw)
    if current is not None and sha256(current) == new_sha:
        print(f"UNCHANGED: live CSV sha256 {new_sha} matches committed copy ({len(records)} towns)")
        set_output(False)
        return

    outputs, meta = build_outputs(raw, records, a.date)
    CSV_PATH.write_bytes(raw)
    STATES_DIR.mkdir(parents=True, exist_ok=True)
    keep = {Path(r).name for r in outputs if r.startswith("data/states/")}
    for p in STATES_DIR.glob("*.csv"):
        if p.name not in keep:
            p.unlink()
    for rel, b in outputs.items():
        (ROOT / rel).write_bytes(b)
    summary = diff_summary(current_records, records) if current is not None else "initial import"
    append_changelog(a.date, meta, summary)
    print(f"CHANGED: {meta['row_count']} towns, {meta['state_count']} states, sha256 {new_sha}; {summary}")
    set_output(True)


if __name__ == "__main__":
    main()
