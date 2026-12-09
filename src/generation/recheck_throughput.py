"""Recompute P0-02 card throughput from trajectory timestamps.

r1 stored latency_ms from before the concurrency semaphore, so that field
includes queue wait. This script uses completion timestamps instead.

Records are JSONL with ts (second resolution, +0800) and latency_ms.
Question text is not required and is not printed.
"""
from __future__ import annotations

import argparse
import datetime
import json
from collections import defaultdict
from pathlib import Path


def parse_ts(s: str) -> datetime.datetime:
    return datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%S%z")


def load(path: Path) -> list[dict]:
    recs = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            recs.append(json.loads(line))
    return recs


def summarize(name: str, recs: list[dict]) -> dict:
    ends = [parse_ts(r["ts"]) for r in recs]
    lats = [r["latency_ms"] / 1000.0 for r in recs]
    starts = [e - datetime.timedelta(seconds=lat) for e, lat in zip(ends, lats)]
    wall_comp = (max(ends) - min(ends)).total_seconds()
    wall_true = (max(ends) - min(starts)).total_seconds()
    toks = sum(int((r.get("usage") or {}).get("completion_tokens") or 0) for r in recs)
    by_proto = defaultdict(lambda: {"n": 0, "tokens": 0})
    for r in recs:
        slot = by_proto[r["protocol"]]
        slot["n"] += 1
        slot["tokens"] += int((r.get("usage") or {}).get("completion_tokens") or 0)
    return {
        "model": name,
        "n": len(recs),
        "unique_ok": len({(r["sample_id"], r["protocol"], r["mode"], r["repeat_idx"]) for r in recs if r.get("status") == "ok"}),
        "errors": sum(1 for r in recs if r.get("status") != "ok"),
        "enqueue_span_s": round((max(starts) - min(starts)).total_seconds(), 3),
        "first_completion": min(ends).isoformat(),
        "last_completion": max(ends).isoformat(),
        "wall_completion_s": round(wall_comp, 1),
        "wall_enqueue_to_last_s": round(wall_true, 1),
        "mean_queue_inclusive_latency_s": round(sum(lats) / len(lats), 1),
        "max_queue_inclusive_latency_s": round(max(lats), 1),
        "latency_over_1200s": sum(1 for x in lats if x > 1200),
        "overlap_if_latency_were_service": round(sum(lats) / wall_true, 1),
        "completion_tokens": toks,
        "tok_s": round(toks / wall_true, 1),
        "mean_service_if_32_busy_s": round(32 * wall_true / len(recs), 1),
        "by_protocol": dict(sorted(by_proto.items())),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--files", nargs="+", required=True, help="name=path pairs, e.g. Qwen3=/data/traj.jsonl")
    args = ap.parse_args()
    out = []
    for item in args.files:
        name, path = item.split("=", 1)
        out.append(summarize(name, load(Path(path))))
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
