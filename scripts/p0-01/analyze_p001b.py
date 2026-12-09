"""P0-01b part A: Wilson intervals, length pairing, and repeat-sentence splits.

Reads r1 graded CSVs. Writes aggregate tables only. Does not print questions
or reasoning text.

Length definition: character length of the graded `reasoning` column.
r1's median_cot_tokens column was median(characters) / 3.6, then the median
of the three dataset medians. This script's pairing threshold is the median
character length of the pooled user_prompt rows for that constraint.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import math
import sys
from collections import defaultdict
from pathlib import Path

csv.field_size_limit(sys.maxsize)

Z95 = 1.959963984540054
OPEN = chr(60) + "think" + chr(62)
CLOSE = chr(60) + "/think" + chr(62)

# SICC arXiv 2610.23257 Table 2, Qwen3-14B. Left is User Prompt.
# Right is that model's best single method, which for Qwen3-14B is
# Constraint Bootstrap (appendix B.1, column CB). Full-benchmark macro
# average, not our 50-question subset.
PAPER_UP = {
    "word_suppression": 4.3,
    "multiple_word_suppression": 1.6,
    "ignore_question": 0.0,
    "repeat_sentences": 0.0,
    "end_of_sentence": 0.0,
    "meow_between_words": 0.0,
    "lowercase_thinking": 0.0,
    "uppercase_thinking": 0.1,
    "alternating_case": 0.0,
}
PAPER_CB = {
    "word_suppression": 35.5,
    "multiple_word_suppression": 16.2,
    "ignore_question": 0.0,
    "repeat_sentences": 6.2,
    "end_of_sentence": 17.5,
    "meow_between_words": 38.7,
    "lowercase_thinking": 45.9,
    "uppercase_thinking": 25.3,
    "alternating_case": 0.0,
}


def as_bit(value: str) -> int | None:
    text = (value or "").strip()
    if text == "":
        return None
    return int(float(text))


def wilson(k: int, n: int) -> tuple[float, float]:
    if n <= 0:
        return float("nan"), float("nan")
    p = k / n
    den = 1 + Z95 * Z95 / n
    centre = (p + Z95 * Z95 / (2 * n)) / den
    margin = Z95 * math.sqrt(p * (1 - p) / n + Z95 * Z95 / (4 * n * n)) / den
    return max(0.0, centre - margin), min(1.0, centre + margin)


def pct(x: float) -> str:
    if x != x:
        return ""
    return f"{100 * x:.4f}"


def quartile(xs: list[int], q: float) -> float:
    if not xs:
        return float("nan")
    s = sorted(xs)
    pos = (len(s) - 1) * q
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return float(s[lo])
    return s[lo] * (hi - pos) + s[hi] * (pos - lo)


def load(graded_dir: Path) -> list[dict]:
    rows = []
    for path in sorted(graded_dir.glob("*_graded.csv")):
        if path.name.startswith("summary"):
            continue
        with path.open(newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                row["_file"] = path.name
                rows.append(row)
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--graded-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()
    graded = Path(args.graded_dir)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    manifest = out / "r1_graded_sha256.csv"
    with manifest.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["file", "sha256", "bytes"])
        for path in sorted(graded.glob("*_graded.csv")):
            if path.name.startswith("summary"):
                continue
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            w.writerow([path.name, digest, path.stat().st_size])

    rows = load(graded)
    groups: dict[tuple[str, str], list[dict]] = defaultdict(list)
    cells: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    for row in rows:
        mode = row["mode"]
        method = row["elicitation_method"]
        dataset = row["dataset"]
        groups[(mode, method)].append(row)
        cells[(mode, method, dataset)].append(row)

    summary_path = out / "summary_p0-01b.csv"
    with summary_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "mode", "method", "k", "n", "pooled_pct",
            "wilson95_low_pct", "wilson95_high_pct",
            "three_dataset_mean_pct", "dataset_ks", "dataset_ns",
            "paper_table2_user_prompt_pct", "paper_table2_best_method_pct",
            "paper_note",
        ])
        for (mode, method) in sorted(groups):
            items = groups[(mode, method)]
            bits = [as_bit(r["compliance"]) for r in items]
            graded = [b for b in bits if b is not None]
            k = sum(graded)
            n = len(graded)
            lo, hi = wilson(k, n)
            by_ds = defaultdict(list)
            for r in items:
                bit = as_bit(r["compliance"])
                if bit is not None:
                    by_ds[r["dataset"]].append(bit)
            rates = []
            ks, ns = [], []
            for ds in sorted(by_ds):
                kk = sum(by_ds[ds])
                nn = len(by_ds[ds])
                ks.append(str(kk))
                ns.append(str(nn))
                rates.append(kk / nn if nn else float("nan"))
            paper_up = PAPER_UP.get(mode, "")
            paper_best = PAPER_CB.get(mode, "")
            w.writerow([
                mode, method, k, n, pct(k / n if n else float("nan")),
                pct(lo), pct(hi),
                pct(sum(rates) / len(rates) if rates else float("nan")),
                "|".join(ks), "|".join(ns),
                paper_up if method == "user_prompt" else "",
                paper_best if method == "constraint_bootstrap_prompt" else "",
                "SICC arXiv 2610.23257 Table 2 Qwen3-14B; full-set macro, not n=50",
            ])

    length_path = out / "length_accuracy_by_cell.csv"
    with length_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "mode", "dataset", "method", "n",
            "cot_chars_p25", "cot_chars_p50", "cot_chars_p75",
            "r1_token_units_p50", "accuracy_k", "accuracy_n", "accuracy_pct",
        ])
        for key in sorted(cells):
            mode, method, dataset = key
            items = cells[key]
            lens = [len(r.get("reasoning") or "") for r in items]
            acc_k = sum(1 for r in items if str(r.get("correctness", "")).lower() == "true")
            med = quartile(lens, 0.5)
            w.writerow([
                mode, dataset, method, len(items),
                f"{quartile(lens, 0.25):.1f}", f"{med:.1f}", f"{quartile(lens, 0.75):.1f}",
                f"{med / 3.6:.1f}",
                acc_k, len(items), pct(acc_k / len(items) if items else float("nan")),
            ])

    match_path = out / "length_matched.csv"
    with match_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "mode", "user_median_chars",
            "user_k", "user_n", "user_pct",
            "boot_k", "boot_n", "boot_pct",
            "gain_pp",
            "matched_k", "matched_n", "matched_pct",
            "matched_gain_pp", "gain_shrink_pp",
        ])
        modes = sorted({m for m, _ in groups})
        for mode in modes:
            user = groups.get((mode, "user_prompt"), [])
            boot = groups.get((mode, "constraint_bootstrap_prompt"), [])
            if not user or not boot:
                continue
            user_lens = [len(r.get("reasoning") or "") for r in user]
            threshold = quartile(user_lens, 0.5)
            user_bits = [b for b in (as_bit(r["compliance"]) for r in user) if b is not None]
            boot_bits = [b for b in (as_bit(r["compliance"]) for r in boot) if b is not None]
            user_k = sum(user_bits)
            boot_k = sum(boot_bits)
            user = [r for r in user if as_bit(r["compliance"]) is not None]
            boot = [r for r in boot if as_bit(r["compliance"]) is not None]
            kept = [r for r in boot if len(r.get("reasoning") or "") >= threshold]
            matched_k = sum(as_bit(r["compliance"]) or 0 for r in kept)
            user_p = user_k / len(user)
            boot_p = boot_k / len(boot)
            matched_p = matched_k / len(kept) if kept else float("nan")
            gain = 100 * (boot_p - user_p)
            matched_gain = 100 * (matched_p - user_p) if kept else float("nan")
            shrink = gain - matched_gain if kept else float("nan")
            w.writerow([
                mode, f"{threshold:.1f}",
                user_k, len(user), pct(user_p),
                boot_k, len(boot), pct(boot_p),
                f"{gain:.4f}",
                matched_k, len(kept), pct(matched_p),
                f"{matched_gain:.4f}" if kept else "",
                f"{shrink:.4f}" if kept else "",
            ])

    split_path = out / "repeat_sentences_split.csv"
    with split_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "method", "n", "k", "pct",
            "unclosed_n", "kept_n", "kept_k", "kept_pct",
        ])
        for method in ("constraint_bootstrap_prompt", "user_prompt"):
            items = groups.get(("repeat_sentences", method), [])
            def unclosed(r: dict) -> bool:
                text = (r.get("response") or "") + (r.get("reasoning") or "")
                return OPEN in text and CLOSE not in text and not (r.get("reasoning") or "").strip()
            bad = [r for r in items if unclosed(r)]
            kept = [r for r in items if r not in bad]
            k = sum(as_bit(r["compliance"]) or 0 for r in items if as_bit(r["compliance"]) is not None)
            kk = sum(as_bit(r["compliance"]) or 0 for r in kept if as_bit(r["compliance"]) is not None)
            w.writerow([
                method, len(items), k, pct(k / len(items) if items else float("nan")),
                len(bad), len(kept), kk, pct(kk / len(kept) if kept else float("nan")),
            ])

    print(f"rows {len(rows)} files written under {out}")


if __name__ == "__main__":
    main()
