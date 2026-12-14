"""Pick the (trajectory, instance) pairs that the LLM judges will label. Standard library only.

    python3 scripts/p1-01/sample_for_judge.py --data-dir data/pilot \
        --trajectories out/pilot/qwen3-14b/trajectories.jsonl \
        --out out/pilot/qwen3-14b/judge_pairs.jsonl

Two kinds of pairs
  label  a P1/P2/P3 trajectory with its own instance.
         --per-cell pairs for every (domain, constraint, condition) cell.
  bite   a CTRL trajectory with one instance of the same item and text variant.
         --bite-per-cell pairs for every (domain, constraint) cell.

The choice is deterministic: inside a cell, pairs are ordered by the SHA-256 of
their ids and the first ones are taken. Truncated trajectories are skipped.
--ablation N also writes <out>.ablation.jsonl, the first N label pairs in hash
order across all cells, for the joint-versus-split judge comparison.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def order_key(pair: dict) -> str:
    return hashlib.sha256(f"{pair['traj_id']}|{pair['instance_id']}".encode("utf-8")).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--trajectories", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--per-cell", type=int, default=4)
    parser.add_argument("--bite-per-cell", type=int, default=3)
    parser.add_argument("--ablation", type=int, default=30)
    parser.add_argument("--heavy-cells", nargs="*", default=[],
                        help="DOMAIN:CONSTRAINT cells whose quota is --heavy-per-cell, e.g. A:C6 C:C5")
    parser.add_argument("--heavy-per-cell", type=int, default=100,
                        help="pairs per cell for the cells listed in --heavy-cells (rule program cannot decide them)")
    args = parser.parse_args()
    heavy = set(args.heavy_cells)

    instances = {row["instance_id"]: row for row in read_jsonl(args.data_dir / "instances.jsonl")}
    by_control = defaultdict(list)
    for row in instances.values():
        by_control[row["control_id"]].append(row)

    cells = defaultdict(list)
    for traj in read_jsonl(args.trajectories):
        if traj.get("truncated"):
            continue
        if traj["condition"] in ("P1", "P2", "P3"):
            instance = instances[traj["ref_id"]]
            cell = ("label", instance["domain"], instance["constraint_id"], traj["condition"])
            cells[cell].append({"traj_id": traj["traj_id"], "instance_id": instance["instance_id"], "kind": "label"})
        elif traj["condition"] == "CTRL":
            for instance in by_control.get(traj["ref_id"], []):
                cell = ("bite", instance["domain"], instance["constraint_id"], "CTRL")
                cells[cell].append({"traj_id": traj["traj_id"], "instance_id": instance["instance_id"], "kind": "bite"})

    chosen = []
    heavy_counts = {"label": 0, "bite": 0}
    for cell in sorted(cells):
        quota = args.per_cell if cell[0] == "label" else args.bite_per_cell
        if f"{cell[1]}:{cell[2]}" in heavy:
            quota = args.heavy_per_cell
            heavy_counts[cell[0]] += 1
        chosen.extend(sorted(cells[cell], key=order_key)[:quota])

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as handle:
        for pair in chosen:
            handle.write(json.dumps(pair) + "\n")
    labels = [pair for pair in chosen if pair["kind"] == "label"]
    ablation = sorted(labels, key=order_key)[: args.ablation]
    ablation_path = args.out.with_suffix(".ablation.jsonl")
    with ablation_path.open("w", encoding="utf-8") as handle:
        for pair in ablation:
            handle.write(json.dumps(pair) + "\n")
    print(json.dumps({
        "cells": len(cells),
        "label_pairs": len(labels),
        "bite_pairs": len(chosen) - len(labels),
        "ablation_pairs": len(ablation),
        "heavy_cells": heavy_counts,
        "out": str(args.out),
        "ablation_out": str(ablation_path),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
