#!/usr/bin/env python3
"""Static house-rules audit of manuscript sources, markdown docs, and figure scripts.

Checks:
  - zero dollar signs in .tex files (use \\( \\) and \\[ \\])
  - zero em-dashes (U+2014 or ---) in prose
  - zero banned AI vocabulary or template phrases
  - zero internal wave IDs, private paths, or scratch references anywhere in repo
  - one sentence per line in paper_source/sections/*.tex
  - booktabs + threeparttable tables with zero vertical rules
  - canonical author block, declarations, and cover letter structure
  - numbers.tex matches metrics.json with provenance comments on every macro
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "paper_source"
FAILURES: list[str] = []

BANNED_WORDS = [
    "delve", "delves", "leverage", "leverages", "leveraged", "seamless", "seamlessly", "robust", "robustly",
    "unlock", "unlocks", "foster", "elevate", "vibrant", "realm", "testament", "ever-evolving", "crucial",
    "crucially", "navigate", "tapestry", "bustling", "game-changer", "cutting-edge", "embark", "pivotal",
    "comprehensive", "notably", "intricate", "nuanced", "landscape", "underscore", "underscores", "showcase",
    "showcases", "highlights", "furthermore", "moreover", "importantly", "ultimately", "honest", "honestly",
    "fundamental", "genuinely", "clearly", "plainly", "remarkably", "somehow", "very", "quite", "famously",
    "truly", "actually", "structural", "hold", "holds", "survive", "survives", "carries", "captures", "lands",
]
BANNED_PHRASES = [
    "in conclusion", "in essence", "it is worth noting", "it is important to note", "plays a crucial role",
    "in this section", "this paper asks", "not only", "rather than", "whether you",
    "must be done before submission", "audit notes", "internal report", "todo", "fixme",
]
HYGIENE_PATTERNS = [
    (r"/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/", "hardcoded local path"),
    (r"\bW\d\d[A-Z]?_[A-Z]\d\d\b", "internal workflow identifier"),
]

AUTHOR_BLOCK = r"""\ifdefined\anon
  \author{}
\else
  \author{David H. Silver \\[3pt]
    {\normalsize Remiza, Poughkeepsie, NY, USA} \\[1pt]
    {\small \texttt{david@remiza.ai} \,\textperiodcentered\, ORCID 0000-0002-3071-304X}}
\fi
\date{}"""

DECLARATIONS = [
    "The author received no funding for this work.",
    "The author declares no competing interests.",
]


def fail(msg: str) -> None:
    FAILURES.append(msg)


def strip_comments(text: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*", "", line) for line in text.splitlines())


def tex_files() -> list[Path]:
    return sorted(p for p in ROOT.rglob("*.tex") if "build" not in p.relative_to(ROOT).parts)


def prose_files() -> list[Path]:
    files = sorted((SRC / "sections").glob("*.tex")) + sorted((SRC / "tables").glob("*.tex"))
    files += [
        ROOT / "cover_letter.tex",
        ROOT / "CLAIM.md",
        ROOT / "README.md",
        ROOT / "figures" / "FIGURE_GUIDE.md",
        ROOT / "data" / "DATA_SOURCES_AND_METHODOLOGY.md",
    ]
    return [f.resolve() for f in files]


def check_math_delimiters() -> None:
    for path in tex_files():
        text = path.read_text(encoding="utf-8")
        count = text.count("$")
        if count:
            fail(f"{path.relative_to(ROOT)}: {count} dollar signs; use \\( \\) and \\[ \\]")
        if re.search(r"(?<!`)`[A-Za-z0-9_\\]+`", text):
            fail(f"{path.relative_to(ROOT)}: markdown backtick code span found; use \\texttt{{...}}")


def check_dashes_words_and_hygiene() -> None:
    plot_scripts = sorted((ROOT / "analysis").glob("plot_*.py"))
    for path in prose_files() + [SRC / "main.tex", SRC / "macros.tex"] + plot_scripts:
        if not path.exists():
            fail(f"missing file {path}")
            continue
        raw = path.read_text(encoding="utf-8")
        text = strip_comments(raw) if path.suffix == ".tex" else raw
        rel = path.relative_to(ROOT)
        if "\u2014" in raw or "---" in raw:
            if not (path.suffix == ".md" and re.search(r"^\|[-:| ]+\|$", raw, re.M) and "\u2014" not in raw):
                # Allow markdown table separators only; forbid --- in prose
                for lineno, ln in enumerate(raw.splitlines(), 1):
                    if "\u2014" in ln or ("---" in ln and not re.match(r"^\s*\|?[-:| ]+\|?\s*$", ln)):
                        fail(f"{rel}:{lineno}: em-dash")
        lowered = text.lower()
        for word in BANNED_WORDS:
            if re.search(rf"(?<![\\\w-]){re.escape(word)}(?![\w-])", lowered):
                fail(f"{rel}: banned word '{word}'")
        for phrase in BANNED_PHRASES:
            if phrase in lowered:
                fail(f"{rel}: banned phrase '{phrase}'")

    # Public hygiene scan across ALL tracked text files (excluding build/ and large JSON/Lean blobs checked separately)
    for path in sorted(ROOT.rglob("*")):
        if path.is_dir() or "build" in path.relative_to(ROOT).parts:
            continue
        if path.suffix in (".pdf", ".png", ".olean") or path.name == "audit_sources.py":
            continue
        if path.stat().st_size > 1_000_000:
            # Check first 4 KB and last 4 KB of large JSON/Lean files
            raw_bytes = path.read_bytes()
            sample = (raw_bytes[:4096] + b"\n" + raw_bytes[-4096:]).decode("utf-8", errors="ignore")
        else:
            sample = path.read_text(encoding="utf-8", errors="ignore")
        rel = path.relative_to(ROOT)
        for pattern, label in HYGIENE_PATTERNS:
            if re.search(pattern, sample):
                fail(f"{rel}: hygiene violation ({label})")


def check_sentence_per_line() -> None:
    boundary = re.compile(r"[a-z0-9\)\}][.?!]\s+(?:[A-Z]|\\\(|\\[A-Z])")
    for path in sorted((SRC / "sections").glob("*.tex")):
        for lineno, line in enumerate(strip_comments(path.read_text(encoding="utf-8")).splitlines(), 1):
            if boundary.search(line):
                fail(f"{path.relative_to(ROOT)}:{lineno}: more than one sentence on the line")


def check_tables_and_floats() -> None:
    for path in sorted((SRC / "tables").glob("*.tex")):
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(ROOT)
        if not text.startswith("% GENERATED by analysis/export_tables.py"):
            fail(f"{rel}: not marked as generated")
        if "\\hline" in text or "\\vline" in text:
            fail(f"{rel}: \\hline or \\vline")
        for spec in re.findall(r"\\begin\{tabular\}(\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\})", text):
            if "|" in spec:
                fail(f"{rel}: vertical rule in column spec")
        for needed in ("\\toprule", "\\midrule", "\\bottomrule", "threeparttable"):
            if needed not in text:
                fail(f"{rel}: missing {needed}")
    for path in tex_files():
        text = strip_comments(path.read_text(encoding="utf-8"))
        if re.search(r"\\begin\{(figure|table)\*?\}\[[^\]]*H[^\]]*\]", text) or "eqnarray" in text:
            fail(f"{path.relative_to(ROOT)}: [H] float or eqnarray")
        if re.search(r"\\begin\{(figure|table)\*?\}(?!\[)", text):
            fail(f"{path.relative_to(ROOT)}: float without placement specifier")
        if "\\PH{" in text and path.name != "macros.tex":
            fail(f"{path.relative_to(ROOT)}: unfilled placeholder")


def check_identity_and_headings() -> None:
    main = (SRC / "main.tex").read_text(encoding="utf-8")
    if AUTHOR_BLOCK not in main:
        fail("paper_source/main.tex: canonical author block not found verbatim")
    anon = (SRC / "main_anon.tex").read_text(encoding="utf-8")
    if "\\def\\anon{}\\input{main}" not in anon:
        fail("paper_source/main_anon.tex: must be \\def\\anon{}\\input{main}")
    decl = (SRC / "sections" / "07_declarations.tex").read_text(encoding="utf-8")
    for sentence in DECLARATIONS:
        if sentence not in decl:
            fail(f"declarations: missing '{sentence}'")
    if not decl.lstrip().startswith("\\ifdefined\\anon"):
        fail("declarations are not guarded by \\anon")
    for path in tex_files():
        text = path.read_text(encoding="utf-8")
        for wrong in ("Remiza AI", "Remiza Research Institute", "[Editor name]", "[Journal]"):
            if wrong in text:
                fail(f"{path.relative_to(ROOT)}: forbidden identity string '{wrong}'")
    letter = (ROOT / "cover_letter.tex").read_text(encoding="utf-8")
    for needed in (
        "\\usepackage{XCharter}", "\\usepackage{microtype}", "\\begin{wrapfigure}",
        "figures/fig1_dimension_ladder.pdf", "Remiza, Poughkeepsie, NY, USA", "david@remiza.ai",
        "ORCID 0000-0002-3071-304X", "\\pagestyle{empty}",
    ):
        if needed not in letter:
            fail(f"cover_letter.tex: missing {needed}")

    headings = re.findall(
        r"\\(?:sub)?section\*?\{([^}]*)\}",
        "\n".join(p.read_text(encoding="utf-8") for p in sorted((SRC / "sections").glob("*.tex"))),
    )
    allowed_caps = {"Lean", "Python", "AI", "PPT", "IPT", "Choi", "TP", "SPD", "\\leanVersion{}"}
    for h in headings:
        if ":" in h:
            fail(f"heading with a colon: {h}")
        words = h.split()
        for w in words[1:]:
            clean = w.strip("{}")
            if clean and clean[0].isupper() and clean not in allowed_caps:
                fail(f"heading not in sentence case: {h}")


def check_numbers() -> None:
    numbers_path = SRC / "numbers.tex"
    before = numbers_path.read_text(encoding="utf-8")
    res = subprocess.run([sys.executable, str(ROOT / "analysis" / "export_numbers.py")], capture_output=True, text=True)
    if res.returncode != 0:
        fail("export_numbers.py failed: " + res.stderr.strip())
        return
    if numbers_path.read_text(encoding="utf-8") != before:
        fail("paper_source/numbers.tex is out of sync with analysis/metrics.json")
    defined = []
    for line in before.splitlines():
        if line.startswith("%"):
            continue
        match = re.match(r"\\newcommand\{\\([A-Za-z]+)\}\{.*\} % metrics\.json:\S+ <- \S.*$", line)
        if not match:
            fail(f"numbers.tex: line without provenance comment: {line[:60]}")
            continue
        defined.append(match[1])
    body = "\n".join(
        strip_comments(p.read_text(encoding="utf-8"))
        for p in sorted((SRC / "sections").glob("*.tex")) + sorted((SRC / "tables").glob("*.tex")) + [ROOT / "cover_letter.tex"]
    )
    unused = [name for name in defined if not re.search(rf"\\{name}(?![A-Za-z])", body)]
    if unused:
        fail(f"numbers.tex: unused macros: {', '.join(unused)}")


def main() -> None:
    check_math_delimiters()
    check_dashes_words_and_hygiene()
    check_sentence_per_line()
    check_tables_and_floats()
    check_identity_and_headings()
    check_numbers()
    if FAILURES:
        print(f"audit_sources.py: {len(FAILURES)} FAILURES")
        for item in FAILURES:
            print("  " + item)
        sys.exit(1)
    print("audit_sources.py: PASS (math delimiters, dashes, vocabulary, hygiene, sentence per line, tables, identity, numbers.tex)")


if __name__ == "__main__":
    main()
