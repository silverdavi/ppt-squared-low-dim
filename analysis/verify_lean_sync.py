#!/usr/bin/env python3
"""
Pure-stdlib zero-float exact synchronization check between the standalone
Lean 4.36.0 files (formal/PPT2SquareD10D11D12.lean and
formal/PPT2LowDimCounterexample.lean) and the raw JSON certificates in data/.

Zero float literals, zero complex constructors, zero true division (/),
zero third-party or math-module imports.
"""

import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_square_exact as vse


def parse_hex_int_list(expr: str):
    expr = expr.strip()
    assert expr.startswith("[") and expr.endswith("]")
    inner = expr[1:-1].strip()
    if not inner:
        return []
    return [int(tok.strip(), 0) for tok in inner.split(",")]


def parse_hex_mat(expr: str):
    expr = expr.strip()
    assert expr.startswith("[[") and expr.endswith("]]")
    rows_raw = expr[2:-2].split("],[")
    return [[int(tok.strip(), 0) for tok in row.split(",")] for row in rows_raw]


def parse_dense_str_mat(expr: str):
    m = re.search(r'\(\[(.*)\]\s*:\s*List String\)\.map', expr)
    assert m is not None, "Could not parse dense string matrix"
    rows = re.findall(r'"([^"]*)"', m.group(1))
    return [[int(tok) for tok in row.split()] for row in rows]


def index_defs(lean_text: str) -> dict:
    defs = {}
    for line in lean_text.splitlines():
        if line.startswith("def "):
            m = re.match(r"^def\s+([A-Za-z0-9_]+)\s*:\s*[^=]+:=\s*(.*)$", line)
            if m:
                defs[m.group(1)] = m.group(2).strip()
    return defs


def sync_d10_d11_d12(root: Path) -> dict:
    lean_path = root.joinpath("formal", "PPT2SquareD10D11D12.lean")
    defs = index_defs(lean_path.read_text(encoding="utf-8"))
    report = {}
    for d in (10, 11, 12):
        sq_path = root.joinpath("data", f"square{d}.json")
        raw = json.loads(sq_path.read_text(encoding="utf-8"))
        assert parse_hex_mat(defs[f"frame{d}"]) == raw["frame"], f"frame{d} mismatch"
        assert parse_dense_str_mat(defs[f"dense{d}"]) == raw["matrix"], f"dense{d} mismatch"
        assert parse_hex_mat(defs[f"x{d}"]) == raw["input"], f"x{d} mismatch"
        assert parse_hex_mat(defs[f"y{d}"]) == raw["output"], f"y{d} mismatch"

        A, _, _ = vse.expand_packed_to_full(raw["matrix"], d)
        _, N, _, _, _ = vse.build_choi_completion(A, d)
        assert int(defs[f"denom{d}"], 0) == N, f"denom{d} mismatch"
        smallest = int(defs[f"smallest{d}"], 0)
        assert smallest > 0
        scores = parse_hex_int_list(defs[f"scores{d}"])
        control = int(defs[f"control{d}"], 0)
        assert len(scores) == 19 and control > 0
        report[str(d)] = {
            "frame_exact_match": True,
            "matrix_exact_match": True,
            "input_exact_match": True,
            "output_exact_match": True,
            "denom_exact_match": True,
            "smallest_bits": smallest.bit_length(),
            "P_bits": sum(scores).bit_length(),
            "Q_bits": control.bit_length(),
        }
    return report


def sync_lowdim_d13_d14_pair10(root: Path) -> dict:
    lean_path = root.joinpath("formal", "PPT2LowDimCounterexample.lean")
    defs = index_defs(lean_path.read_text(encoding="utf-8"))

    sq13 = json.loads(root.joinpath("data", "square13.json").read_text(encoding="utf-8"))
    pair14 = json.loads(root.joinpath("data", "pair10_and_square14.json").read_text(encoding="utf-8"))

    dirs = parse_hex_mat(defs["directions"])
    R = 1 << 160
    assert dirs == sq13["frame"] + [[R] + [0] * 9], "directions mismatch with square13.json"
    assert dirs == pair14["frame"] + [[R] + [0] * 9], "directions mismatch with pair10_and_square14.json"

    assert parse_dense_str_mat(defs["dense13"]) == sq13["matrix"], "dense13 mismatch"
    assert parse_hex_mat(defs["x13"]) == sq13["input"], "x13 mismatch"
    assert parse_hex_mat(defs["y13"]) == sq13["output"], "y13 mismatch"
    A13, _, _ = vse.expand_packed_to_full(sq13["matrix"], 13)
    _, N13, _, _, _ = vse.build_choi_completion(A13, 13)
    assert int(defs["denom13"], 0) == N13, "denom13 mismatch"
    smallest13 = int(defs["smallest13"], 0)
    assert smallest13 > 0

    for lean_key, json_key in [
        ("fC", "C"), ("fP", "P"), ("fD", "D"), ("fQ", "Q"), ("fX", "X"), ("fY", "Y"),
        ("fc", "c"), ("fp", "p"), ("fd", "d"), ("fq", "q"), ("fx", "x"), ("fy", "y"),
    ]:
        assert parse_hex_mat(defs[lean_key]) == pair14[json_key], f"{lean_key} vs {json_key} mismatch"

    scores13 = parse_hex_int_list(defs["scores13"])
    control13 = int(defs["control13"], 0)
    scores10 = parse_hex_int_list(defs["scores10"])
    control10 = int(defs["control10"], 0)
    scores14 = parse_hex_int_list(defs["scores14"])
    control14 = int(defs["control14"], 0)
    assert len(scores13) == 19 and len(scores10) == 19 and len(scores14) == 19
    return {
        "d13_square": {
            "frame_exact_match": True,
            "matrix_exact_match": True,
            "input_exact_match": True,
            "output_exact_match": True,
            "denom_exact_match": True,
            "smallest_bits": smallest13.bit_length(),
            "P_bits": sum(scores13).bit_length(),
            "Q_bits": control13.bit_length(),
        },
        "d10_pair_and_d14_square": {
            "all_12_filter_matrices_exact_match": True,
            "frame_exact_match": True,
            "pair10_P_bits": sum(scores10).bit_length(),
            "pair10_Q_bits": control10.bit_length(),
            "sq14_P_bits": sum(scores14).bit_length(),
            "sq14_Q_bits": control14.bit_length(),
        },
    }


def main() -> None:
    assert __debug__, "Do not run with -O"
    vse.self_ast_audit(Path(__file__).resolve())
    root = Path(__file__).resolve().parents[1]
    out = {
        "verdict": "LEAN_JSON_EXACT_SYNC_VERIFIED",
        "PPT2SquareD10D11D12": sync_d10_d11_d12(root),
        "PPT2LowDimCounterexample": sync_lowdim_d13_d14_pair10(root),
    }
    if len(sys.argv) > 1:
        p = Path(sys.argv[1])
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print("PASS LEAN_JSON_SYNC (all 5 JSON certificates match Lean literals bit-for-bit)", flush=True)


if __name__ == "__main__":
    main()
