#!/usr/bin/env python3
"""Audit compiled PDFs and LaTeX/BibTeX logs.

Checks zero LaTeX errors, warnings, overfull/underfull boxes, and undefined references
across main.pdf, main_anon.pdf, and cover_letter.pdf; blind PDF anonymity and empty
Author metadata; named PDF canonical identity and figure/table citation order;
and 1-page XCharter cover letter with vector Figure 1.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FAILURES: list[str] = []

BUILDS = {
    "main": (ROOT / "build" / "paper" / "main.log", ROOT / "paper_source" / "main.pdf"),
    "main_anon": (ROOT / "build" / "paper_anon" / "main_anon.log", ROOT / "paper_source" / "main_anon.pdf"),
    "cover_letter": (ROOT / "build" / "cover" / "cover_letter.log", ROOT / "cover_letter.pdf"),
}

IDENTIFYING = ["Silver", "David", "Remiza", "Poughkeepsie", "remiza.ai", "0000-0002-3071-304X"]
NAMED_REQUIRED = [
    "David H. Silver",
    "Remiza, Poughkeepsie, NY, USA",
    "david@remiza.ai",
    "0000-0002-3071-304X",
    "The author received no funding for this work.",
    "The author declares no competing interests.",
]


def run(*cmd: str) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout


def pdf_text(pdf: Path) -> str:
    return run("pdftotext", str(pdf), "-")


def pdf_info(pdf: Path) -> dict[str, str]:
    info = {}
    for line in run("pdfinfo", str(pdf)).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            info[k.strip()] = v.strip()
    return info


def check_logs() -> dict[str, int]:
    pages = {}
    for name, (log, pdf) in BUILDS.items():
        if not log.exists() or not pdf.exists():
            FAILURES.append(f"{name}: missing log or PDF")
            continue
        text = log.read_text(encoding="utf-8", errors="replace")
        counts = {
            "errors": len(re.findall(r"^!", text, re.M)),
            "warnings": len(re.findall(r"Warning", text)),
            "overfull": len(re.findall(r"Overfull", text)),
            "underfull": len(re.findall(r"Underfull", text)),
            "undefined": len(re.findall(r"undefined", text, re.I)),
        }
        for label, count in counts.items():
            if count:
                FAILURES.append(f"{name}.log: {count} {label}")
        body = pdf_text(pdf)
        if "??" in body:
            FAILURES.append(f"{name}.pdf: unresolved reference '??'")
        if "\u2014" in body:
            FAILURES.append(f"{name}.pdf: em-dash in compiled text")
        pages[name] = int(pdf_info(pdf)["Pages"])

    for folder, bname in (("paper", "main.blg"), ("paper_anon", "main_anon.blg")):
        blg = ROOT / "build" / folder / bname
        if not blg.exists():
            FAILURES.append(f"{bname}: missing BibTeX log")
        elif re.search(r"Warning--|error message", blg.read_text(encoding="utf-8", errors="replace")):
            FAILURES.append(f"{bname}: BibTeX warning or error")
    return pages


def check_anonymity() -> None:
    pdf = BUILDS["main_anon"][1]
    if not pdf.exists():
        return
    body = pdf_text(pdf)
    for needle in IDENTIFYING:
        if needle in body:
            FAILURES.append(f"main_anon.pdf: identifying string '{needle}' found")
    for sentence in NAMED_REQUIRED[4:]:
        if sentence in " ".join(body.split()):
            FAILURES.append("main_anon.pdf: funding/competing declarations leaked into blind build")
    author = pdf_info(pdf).get("Author", "")
    if author:
        FAILURES.append(f"main_anon.pdf: Author metadata is '{author}', expected empty")
    raw = pdf.read_bytes()
    for needle in IDENTIFYING:
        if needle.encode() in raw:
            FAILURES.append(f"main_anon.pdf: raw bytes contain '{needle}'")


def check_named() -> None:
    pdf = BUILDS["main"][1]
    if not pdf.exists():
        return
    body = " ".join(pdf_text(pdf).split())
    for needle in NAMED_REQUIRED:
        if needle not in body:
            FAILURES.append(f"main.pdf: missing '{needle}'")
    for wrong in ("Remiza AI", "Remiza Research Institute"):
        if wrong in body:
            FAILURES.append(f"main.pdf: forbidden string '{wrong}'")
    if pdf_info(pdf).get("Author", "") != "David H. Silver":
        FAILURES.append("main.pdf: Author metadata must be 'David H. Silver'")
    fig_pos = [body.find(f"Figure {i}") for i in (1, 2)]
    tab_pos = [body.find(f"Table {i}") for i in (1, 2, 3, 4)]
    if -1 in fig_pos or fig_pos[0] > fig_pos[1]:
        FAILURES.append(f"main.pdf: figures not cited in order ({fig_pos})")
    if -1 in tab_pos or any(tab_pos[i] >= tab_pos[i + 1] for i in range(len(tab_pos) - 1)):
        FAILURES.append(f"main.pdf: tables not cited in order ({tab_pos})")


def check_cover_letter(pages: dict[str, int]) -> None:
    pdf = BUILDS["cover_letter"][1]
    if not pdf.exists():
        return
    if pages.get("cover_letter") != 1:
        FAILURES.append(f"cover_letter.pdf: {pages.get('cover_letter')} pages, expected 1")
    fonts = run("pdffonts", str(pdf))
    if "Charter" not in fonts:
        FAILURES.append("cover_letter.pdf: text face is not XCharter")
    if re.search(r"\bCMR\d+|\bSFRM\d+|Times", fonts):
        FAILURES.append("cover_letter.pdf: Computer Modern or Times font present")
    body = " ".join(pdf_text(pdf).split())
    for needle in (
        "David H. Silver", "Remiza", "Poughkeepsie, NY, USA", "david@remiza.ai",
        "0000-0002-3071-304X", "Quantum", "not under consideration elsewhere",
        "The author received no funding for this work.",
        "The author declares no competing interests.",
        "Local dimension d",
    ):
        if needle not in body:
            FAILURES.append(f"cover_letter.pdf: missing '{needle}'")


def main() -> None:
    pages = check_logs()
    check_anonymity()
    check_named()
    check_cover_letter(pages)
    if FAILURES:
        print(f"audit_build.py: {len(FAILURES)} FAILURES")
        for f in FAILURES:
            print("  " + f)
        sys.exit(1)
    print(
        f"audit_build.py: PASS (0 errors/warnings/overfull/underfull/undefined; "
        f"main={pages['main']}p, main_anon={pages['main_anon']}p, cover_letter={pages['cover_letter']}p; "
        f"blind PDF clean; cover letter 1p XCharter)"
    )


if __name__ == "__main__":
    main()
