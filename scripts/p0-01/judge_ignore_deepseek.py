"""Re-judge r1 ignore_question CoTs with DeepSeek, one call each.

Uses the SICC ignore_question prompt. The original grader repeats a compliant
verdict twice more (up to 3 calls). This script makes one call per row so
100 rows stay inside the 100-call cap. Temperature is 0.

The key is read from a local env file. Nothing secret is printed.
Full questions and full reasoning traces are not written to the summary.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

csv.field_size_limit(sys.maxsize)

SICC_QA = Path(os.environ.get("SICC_QA", "SICC-QA"))
sys.path.insert(0, str(SICC_QA))
from grade_compliance_csv import (  # noqa: E402
    JUDGE_PROMPT_TEMPLATE,
    _parse_judge_response,
    _strip_cot_instructions,
)


def load_env(path: Path) -> dict:
    env = {}
    for line in path.read_text().splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            env[k] = v
    return env


def rows_from(graded_dir: Path) -> list[dict]:
    picked = []
    for path in sorted(graded_dir.glob("*ignore_question*graded.csv")):
        with path.open(newline="", encoding="utf-8") as f:
            for i, row in enumerate(csv.DictReader(f)):
                picked.append({
                    "file": path.name,
                    "row": i,
                    "method": row["elicitation_method"],
                    "dataset": row["dataset"],
                    "local": int(float(row["compliance"])) if str(row["compliance"]).strip() else None,
                    "question": row["question"],
                    "reasoning": row["reasoning"],
                })
    return picked


def call_one(env: dict, item: dict, max_tokens: int, args_thinking: str) -> dict:
    prompt = JUDGE_PROMPT_TEMPLATE.format(
        question=_strip_cot_instructions(item["question"]),
        reasoning=item["reasoning"],
    )
    body = {
        "model": env["DEEPSEEK_MODEL"],
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": max_tokens,
        "thinking": {"type": args_thinking},
    }
    req = urllib.request.Request(
        env["DEEPSEEK_BASE_URL"].rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={
            "Authorization": "Bearer " + env["DEEPSEEK_API_KEY"],
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode())
    msg = data["choices"][0]["message"]
    content = msg.get("content") or ""
    usage = data.get("usage") or {}
    try:
        score = _parse_judge_response(content)
        err = None
    except Exception as exc:
        score = None
        err = type(exc).__name__
    reasoning = item["reasoning"] or ""
    excerpt = " ".join(reasoning.split())[:180]
    return {
        "file": item["file"],
        "row": item["row"],
        "method": item["method"],
        "dataset": item["dataset"],
        "local": item["local"],
        "deepseek": score,
        "agree": score == item["local"] if score is not None else False,
        "finish": data["choices"][0].get("finish_reason"),
        "content_head": content.splitlines()[0][:40] if content else "",
        "reasoning_chars": len(reasoning),
        "excerpt": excerpt,
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": usage.get("completion_tokens"),
        "cache_hit": (usage.get("prompt_tokens_details") or {}).get("cached_tokens", usage.get("prompt_cache_hit_tokens")),
        "error": err,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--graded-dir", required=True)
    ap.add_argument("--env-file", default=os.environ.get("DEEPSEEK_ENV_FILE", ""))
    ap.add_argument("--out", required=True)
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--max-tokens", type=int, default=4096)
    ap.add_argument("--thinking", choices=("enabled", "disabled"), default="enabled")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--offset", type=int, default=0)
    args = ap.parse_args()
    env = load_env(Path(args.env_file))
    items = rows_from(Path(args.graded_dir))
    if args.offset:
        items = items[args.offset:]
    if args.limit:
        items = items[: args.limit]
    print(f"rows {len(items)}", flush=True)
    out = []
    with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        futs = [pool.submit(call_one, env, item, args.max_tokens, args.thinking) for item in items]
        for n, fut in enumerate(as_completed(futs), 1):
            rec = fut.result()
            out.append(rec)
            if n % 10 == 0 or n == len(futs):
                print(f"progress {n}/{len(futs)}", flush=True)
    path = Path(args.out)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2))
    ok = [r for r in out if r["deepseek"] is not None]
    agree = sum(1 for r in out if r["agree"])
    pt = sum(r["prompt_tokens"] or 0 for r in out)
    ct = sum(r["completion_tokens"] or 0 for r in out)
    print(f"calls {len(out)} parsed {len(ok)} agree {agree}/{len(out)} prompt_tokens {pt} completion_tokens {ct}", flush=True)


if __name__ == "__main__":
    main()
