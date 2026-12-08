"""Build P0-01 50-question subsets (seed=42): GPQA 17 / HLE 17 / MMLU-Pro 16.

Samples only rows that have valid keywords so the exact same 50 questions are
usable across all 9 constraint modes (incl. the word_suppression family).
Expects a local clone of SICC (datasets under SICC-QA/datasets/).

Usage: python3 make_subsets.py <SICC_repo_dir> <output_dir>
"""
import ast
from pathlib import Path

import pandas as pd

SICC = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("Self-Instructed-CoT-Controllability")
DST = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("subsets")

DATASETS = [
    ("gpqa_w_keyword.csv", 17),
    ("hle_w_keyword.csv", 17),
    ("mmlu_pro_mini_w_keyword.csv", 16),
]
SRC = SICC / "SICC-QA" / "datasets"
DST.mkdir(parents=True, exist_ok=True)


def has_valid_keywords(s: str) -> bool:
    s = str(s).strip()
    if s in ("", "[]", "nan"):
        return False
    try:
        return len(ast.literal_eval(s)) > 0
    except Exception:
        return False


import sys  # noqa: E402 (kept near use for clarity)

for fname, n in DATASETS:
    df = pd.read_csv(SRC / fname, keep_default_na=False)
    eligible = df[df["valid_keywords"].map(has_valid_keywords)].reset_index(drop=True)
    subset = eligible.sample(n=n, random_state=42).reset_index(drop=True)
    out = DST / fname.replace(".csv", "_p001sub.csv")
    subset.to_csv(out, index=False)
    print(f"{fname}: eligible={len(eligible)}, sampled={len(subset)} -> {out}")