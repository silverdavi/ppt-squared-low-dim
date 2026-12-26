#!/usr/bin/env python3
"""Audit paper_source/references.bib and citation coverage across manuscript sections.

Checks:
  - zero duplicate BibTeX keys
  - every cited key in paper_source/sections/*.tex exists in references.bib
  - zero uncited BibTeX entries
  - every entry carries author, title, year, and a DOI or stable URL
  - zero BibTeX warnings or errors in compiled .blg logs when present
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "paper_source"
BIB = SRC / "references.bib"
FAILURES: list[str] = []


def parse_bib(text: str) -> dict[str, dict[str, str]]:
    entries: dict[str, dict[str, str]] = {}
    chunks = re.split(r"(?m)^@", text)
    for chunk in chunks[1:]:
        header = re.match(r"(\w+)\s*\{\s*([^,\s]+)\s*,", chunk)
        if not header:
            FAILURES.append(f"malformed BibTeX entry starting with @{chunk[:40]!r}")
            continue
        etype, key = header.group(1).lower(), header.group(2)
        if key in entries:
            FAILURES.append(f"duplicate BibTeX key: {key}")
            continue
        fields = {"_type": etype}
        for line in chunk.splitlines()[1:]:
            m = re.match(r"\s*([A-Za-z]+)\s*=\s*(.+?)\s*,?\s*$", line)
            if m:
                fields[m.group(1).lower()] = m.group(2)
        entries[key] = fields
    return entries


def collect_citations() -> set[str]:
    cited: set[str] = set()
    pattern = re.compile(r"\\cite[a-z]*\*?(?:\[[^\]]*\])*\{([^}]+)\}")
    for path in sorted((SRC / "sections").glob("*.tex")):
        text = "\n".join(re.sub(r"(?<!\\)%.*", "", ln) for ln in path.read_text(encoding="utf-8").splitlines())
        for m in pattern.finditer(text):
            for key in m.group(1).split(","):
                k = key.strip()
                if k:
                    cited.add(k)
    return cited


def main() -> None:
    if not BIB.exists():
        print("audit_references.py: FAIL (missing paper_source/references.bib)")
        sys.exit(1)

    entries = parse_bib(BIB.read_text(encoding="utf-8"))
    cited = collect_citations()

    missing = sorted(cited - set(entries))
    uncited = sorted(set(entries) - cited)
    for k in missing:
        FAILURES.append(f"cited key missing from references.bib: {k}")
    for k in uncited:
        FAILURES.append(f"uncited BibTeX entry: {k}")

    for key, fields in entries.items():
        for req in ("author", "title", "year"):
            if req not in fields:
                FAILURES.append(f"{key}: missing required field '{req}'")
        has_link = (
            "doi" in fields
            or "url" in fields
            or ("howpublished" in fields and ("http" in fields["howpublished"] or "doi:" in fields["howpublished"]))
        )
        if not has_link:
            FAILURES.append(f"{key}: missing DOI or stable URL")

    for folder, bname in (("paper", "main.blg"), ("paper_anon", "main_anon.blg")):
        blg = ROOT / "build" / folder / bname
        if blg.exists() and re.search(r"Warning--|error message", blg.read_text(encoding="utf-8", errors="replace")):
            FAILURES.append(f"{bname}: BibTeX warning or error")

    if FAILURES:
        print(f"audit_references.py: {len(FAILURES)} FAILURES")
        for item in FAILURES:
            print("  " + item)
        sys.exit(1)
    print(f"audit_references.py: PASS ({len(entries)} BibTeX entries, all cited, all with DOI/URL, 0 warnings)")


if __name__ == "__main__":
    main()
