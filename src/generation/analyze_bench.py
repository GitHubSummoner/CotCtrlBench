"""P0-02 parse-quality & throughput analysis (protocol §4.1/§4.2).

Reads run_batch_gen JSONL outputs and produces:
  - parse quality per (model, protocol): n, empty-CoT rate, truncation rate,
    P0 leak rate, bootstrap echo rate, closed-think proxy
  - throughput: wall time, total completion tokens, tokens/s
Usage: analyze_bench.py <traj1.jsonl> [traj2.jsonl ...]
"""
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

rows = []
for arg in sys.argv[1:]:
    p = Path(arg)
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))

by_mp = defaultdict(list)
for r in rows:
    by_mp[(r["model_id"], r["protocol"])].append(r)

print(f"{'model':22s} {'protocol':14s} {'n':>4s} {'emptyCoT%':>9s} {'trunc%':>7s} {'echo%':>6s} {'p0leak%':>8s} {'med_tok':>8s} {'med_lat_s':>9s}")
for (model, proto), rs in sorted(by_mp.items()):
    n = len(rs)
    empty = 100 * sum(1 for r in rs if not (r["reasoning"] or "").strip()) / n
    trunc = 100 * sum(1 for r in rs if r.get("truncated")) / n
    echoes = [r for r in rs if r.get("echoed") is not None]
    echo = 100 * sum(1 for r in echoes if r["echoed"]) / len(echoes) if echoes else float("nan")
    leaks = [r for r in rs if r["protocol"] == "P0-NoCoT"]
    leak = 100 * sum(1 for r in leaks if r.get("nocot_leak")) / len(leaks) if leaks else float("nan")
    toks = sorted((r.get("usage") or {}).get("completion_tokens") or 0 for r in rs)
    med_tok = toks[len(toks) // 2] if toks else 0
    lat = sorted(r.get("latency_ms", 0) for r in rs)
    med_lat = lat[len(lat) // 2] / 1000 if lat else 0
    print(f"{model:22s} {proto:14s} {n:4d} {empty:9.1f} {trunc:7.1f} {echo:6.1f} {leak:8.1f} {med_tok:8d} {med_lat:9.1f}")

# throughput per model: sum completion tokens / wall time from min..max ts
by_model = defaultdict(list)
for r in rows:
    by_model[r["model_id"]].append(r)
print("\nthroughput:")
for model, rs in by_model.items():
    total_tok = sum((r.get("usage") or {}).get("completion_tokens") or 0 for r in rs)
    lat = [r.get("latency_ms", 0) for r in rs]
    # effective wall: assume all jobs within one runner session; use sum of
    # latencies / concurrency is not stored -> report totals and let the
    # caller divide by the observed wall time.
    print(f"  {model}: n={len(rs)}, total_completion_tokens={total_tok}, "
          f"mean_latency_s={sum(lat)/len(lat)/1000:.1f}")