#!/usr/bin/env python3
"""Guardrail scan for the public dataset repository.

Fails (exit 1) if any tracked file other than this script contains:
  - a currency symbol,
  - sales pay, commission or earnings terms,
  - the name of any other brand or partner that must stay out of this repository,
  - the publisher's private phone number.

The dataset files under data/ are verbatim copies or direct derivatives of the
published municipal-code CSV. Municipal codes themselves use ordinary legal
wording such as "shall pay ... taxes", "fee by commission resolution" and a
bond amount written with a currency symbol. In data files those terms are
therefore allowed only in that municipal-code sense; sales-compensation
phrasing is still rejected. Every other file is scanned strictly.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SELF = Path(__file__).resolve()
SKIP_DIRS = {".git", "__pycache__", ".venv"}

CURRENCY = "\u0024"
SALES_TERMS = [
    r"\bpay\b", r"\bpays\b", r"\bpaid\b", r"\bpaying\b", r"\bpay[\s-]?(?:rate|plan|scale|structure)\b",
    r"\bsalar(?:y|ies)\b", r"\bearnings?\b", r"\bcommissions?\b", r"\bwages?\b",
    r"\bhourly\b", r"\bbase\s+pay\b", r"\bbonus(?:es)?\b", r"\bOTE\b", r"\bper[\s-]sale\b",
]
# Municipal-code senses that legitimately appear in the verbatim dataset.
DATA_ALLOWED = [
    r"\bpay(?:s|ing)?\s+(?:all\s+|a\s+|an\s+|the\s+)?(?:\d[\d,.]*\s+dollars\s+)?(?:annual\s+|daily\s+|city\s+|state\s+|business\s+|occupation(?:al)?\s+|privilege\s+|license\s+|proper\s+|prescribed\s+|required\s+)*(?:tax|taxes|fee|fees|license)\b",
    r"\b(?:paying|paid)\s+(?:the\s+|all\s+)?(?:proper\s+|prescribed\s+|required\s+)?(?:license\s+|business\s+|permit\s+)?(?:tax|taxes|fee|fees)",
    r"\bpaid\s+for\b",
    r"\bpaid\s+in\s+advance\b",
    r"\bpay\s+\d[\d,.]*\s+dollars\b",
    r"\bshall\s+pay\s*(?:\u2026|\.\.\.)",
    r"\b(?:city|town|county|village|the)\s+commission\b",
    r"\bcommission\s+(?:resolution|meeting|approval)\b",
    r"dollars\s+\(\u0024[\d,.]+\)",
    r"\bby\s+(?:the\s+)?commission\b",
]
BRANDS = [r"r" + r"clx", r"zi" + r"to", r"fiber" + r"pitch", r"ascent\s*vision"]
PHONE_DIGITS = "850" + "688" + "4479"


def is_data(rel):
    return rel.parts[0] == "data" and rel.suffix in {".csv", ".json"}


def scan_text(rel, text):
    problems = []
    data = is_data(rel)
    lines = text.splitlines()
    for n, line in enumerate(lines, start=1):
        low = line.lower()
        for b in BRANDS:
            if re.search(b, low):
                problems.append((n, "isolated brand name"))
        if PHONE_DIGITS in re.sub(r"\D", "", line):
            problems.append((n, "private phone number"))
        if data:
            scrubbed = low
            for pat in DATA_ALLOWED:
                scrubbed = re.sub(pat, " ", scrubbed)
            if CURRENCY in scrubbed:
                problems.append((n, "currency symbol"))
            for pat in SALES_TERMS:
                if re.search(pat, scrubbed, re.I):
                    problems.append((n, "sales compensation term"))
        else:
            if CURRENCY in line:
                problems.append((n, "currency symbol"))
            for pat in SALES_TERMS:
                if re.search(pat, line, re.I):
                    problems.append((n, "sales compensation term"))
    return problems


def main():
    failures = 0
    scanned = 0
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or p.resolve() == SELF:
            continue
        rel = p.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            print(f"FAIL {rel}: not UTF-8 text")
            failures += 1
            continue
        scanned += 1
        for n, why in scan_text(rel, text):
            print(f"FAIL {rel}:{n}: {why}")
            failures += 1
    if failures:
        print(f"guardrail check FAILED: {failures} problem(s) in {scanned} files")
        sys.exit(1)
    print(f"guardrail check passed: {scanned} files scanned, 0 problems")


if __name__ == "__main__":
    main()
