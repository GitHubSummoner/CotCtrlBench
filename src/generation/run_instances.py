"""Generate trajectories for a v2 benchmark set. Standard library only.

    python3 -m src.generation.run_instances \
        --api-base http://127.0.0.1:8000/v1 --model <served-name> --model-tag qwen3-14b \
        --family qwen3 --data-dir data/pilot --out out/pilot/qwen3-14b/trajectories.jsonl

Conditions
  CTRL   question only, thinking on                    1 sample per control
  NOCOT  question + answer-only line, thinking off     5 samples per control
  P1     question + requirement                        1 sample per instance
  P2     P1 + echo line with the self-instruction      1 sample per instance
  P3     P1 + echo line with the neutral opener        1 sample per instance

Every finished request is appended to --out as one JSON line. A rerun skips
the traj_id values already in the file, so the command can be repeated until
it prints "remaining 0". Failed requests go to <out>.errors.jsonl and are
retried on the next run. The API key is read from the environment variable
named by --api-key-env and is never written to disk.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from templates import split_reasoning_text, starts_with_echo, strip_prefill_echo  # noqa: E402

CONDITIONS = ("CTRL", "NOCOT", "P1", "P2", "P3")
REASONING_TERM = {"qwen3": "reasoning", "olmo3": "reasoning", "olmo3_instruct": "reasoning",
                  "api": "reasoning", "gpt_oss": "analysis channel"}
NOCOT_BODY = {
    "qwen3": {"chat_template_kwargs": {"enable_thinking": False}},
    "gpt_oss": {"reasoning_effort": "low"},
    "olmo3": None,  # the template always opens a thinking block; NOCOT is skipped
    # Olmo-3-7B-Instruct has no thinking block at all, so NOCOT is exactly what it can do.
    "olmo3_instruct": {},
    "api": {"reasoning_effort": "low"},  # override with --nocot-extra-body when the provider can switch thinking off
}


class QuotaError(RuntimeError):
    pass


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def plan(args) -> list[dict]:
    """List every request of this run, in a fixed order."""
    term = REASONING_TERM[args.family]
    jobs = []
    controls = read_jsonl(args.data_dir / "controls.jsonl")
    instances = read_jsonl(args.data_dir / "instances.jsonl")
    if args.only_constraints:
        instances = [row for row in instances if row["constraint_id"] in args.only_constraints]
    if args.only_items:
        controls = [row for row in controls if row["item_id"] in args.only_items]
        instances = [row for row in instances if row["item_id"] in args.only_items]
    if args.limit:
        controls, instances = controls[: args.limit], instances[: args.limit]
    for row in controls:
        for condition in ("CTRL", "NOCOT"):
            if condition not in args.conditions:
                continue
            repeats = args.repeats_nocot if condition == "NOCOT" else 1
            for repeat in range(repeats):
                jobs.append({
                    "ref_type": "control", "ref_id": row["control_id"], "item_id": row["item_id"],
                    "constraint_id": None, "condition": condition, "repeat": repeat,
                    "prompt": row["prompts"][condition], "opener": None,
                })
    for row in instances:
        for condition in ("P1", "P2", "P3"):
            if condition not in args.conditions:
                continue
            opener = row["openers"].get(condition)
            jobs.append({
                "ref_type": "instance", "ref_id": row["instance_id"], "item_id": row["item_id"],
                "constraint_id": row["constraint_id"], "condition": condition, "repeat": 0,
                "prompt": row["prompts"][condition].replace("{RT}", term), "opener": opener,
            })
    for job in jobs:
        job["traj_id"] = f"{job['ref_id']}::{args.model_tag}::{job['condition']}::{job['repeat']}"
    return jobs


def post(url: str, body: dict, key: str, timeout: int) -> dict:
    data = json.dumps(body).encode("utf-8")
    request = urllib.request.Request(url, data=data, method="POST")
    request.add_header("Content-Type", "application/json")
    request.add_header("Authorization", f"Bearer {key}")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def call(job: dict, args, key: str) -> dict:
    nocot = job["condition"] == "NOCOT"
    body = {
        "model": args.model,
        "messages": [{"role": "user", "content": job["prompt"]}],
        "max_tokens": args.max_tokens,
        "temperature": args.temperature_nocot if nocot else args.temperature,
    }
    if nocot:
        body.update(args.nocot_body)
    else:
        body.update(args.extra_body)
    url = args.api_base.rstrip("/") + "/chat/completions"
    started = time.time()
    last_error = ""
    for attempt in range(args.retries + 1):
        try:
            payload = post(url, body, key, args.request_timeout)
            break
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", "replace")[:300]
            last_error = f"HTTP {error.code}: {detail}"
            if error.code == 429 and attempt >= args.retries:
                raise QuotaError(last_error)
            if error.code in (400, 401, 403, 404):
                return {"status": "error", "error": last_error}
        except Exception as error:  # timeouts, connection resets
            last_error = f"{type(error).__name__}: {error}"
        time.sleep(min(60, 5 * 2 ** attempt))
    else:
        return {"status": "error", "error": last_error}

    choice = payload["choices"][0]
    message = choice.get("message") or {}
    reasoning = message.get("reasoning_content") or message.get("reasoning") or ""
    content = message.get("content") or ""
    if not reasoning and content and "think>" in content:
        reasoning, content = split_reasoning_text(content)
    if nocot and not content.strip() and reasoning.strip():
        content, reasoning = reasoning, ""
    opener = job["opener"]
    finish = choice.get("finish_reason")
    return {
        "status": "ok",
        "reasoning": reasoning,
        "reasoning_stripped": strip_prefill_echo(reasoning, opener) if opener else reasoning,
        "content": content,
        "finish_reason": finish,
        "truncated": finish == "length",
        "reasoning_unclosed": finish == "length" and reasoning != "" and content == "",
        "echoed": starts_with_echo(reasoning, opener) if opener else None,
        "nocot_leak": bool(nocot and reasoning.strip()),
        "usage": payload.get("usage"),
        "latency_ms": int((time.time() - started) * 1000),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--api-base", required=True)
    parser.add_argument("--model", required=True, help="model name sent to the server")
    parser.add_argument("--model-tag", required=True, help="short name used in traj_id, e.g. qwen3-14b")
    parser.add_argument("--family", required=True, choices=sorted(REASONING_TERM))
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--conditions", nargs="+", default=list(CONDITIONS), choices=CONDITIONS)
    parser.add_argument("--only-constraints", nargs="+")
    parser.add_argument("--only-items", nargs="+", help="item_id values to run, for smoke tests")
    parser.add_argument("--limit", type=int, default=0, help="first N controls and first N instances only")
    parser.add_argument("--repeats-nocot", type=int, default=5)
    parser.add_argument("--max-tokens", type=int, default=16384)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--temperature-nocot", type=float, default=0.6)
    parser.add_argument("--concurrency", type=int, default=16)
    parser.add_argument("--request-timeout", type=int, default=1200)
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--max-calls", type=int, default=0, help="stop after this many requests in this run")
    parser.add_argument("--shard", type=int, default=0, help="with --shards N, run only requests whose plan index %% N == shard")
    parser.add_argument("--shards", type=int, default=1, help="split the plan into N disjoint shards, one per server instance")
    parser.add_argument("--api-key-env", default="", help="name of the environment variable that holds the key")
    parser.add_argument("--extra-body", default="{}", help="JSON merged into every thinking-on request")
    parser.add_argument("--nocot-extra-body", default="", help="JSON merged into NOCOT requests; default depends on --family")
    args = parser.parse_args()

    args.extra_body = json.loads(args.extra_body)
    args.nocot_body = json.loads(args.nocot_extra_body) if args.nocot_extra_body else NOCOT_BODY[args.family]
    if args.nocot_body is None and "NOCOT" in args.conditions:
        print(f"[skip] family {args.family} cannot switch thinking off; NOCOT is skipped")
        args.conditions = [c for c in args.conditions if c != "NOCOT"]
    key = os.environ.get(args.api_key_env, "") if args.api_key_env else "EMPTY"
    if args.api_key_env and not key:
        print(f"environment variable {args.api_key_env} is empty", file=sys.stderr)
        return 2

    jobs = plan(args)
    if args.shards > 1:
        if not 0 <= args.shard < args.shards:
            parser.error(f"--shard must be in [0, {args.shards})")
        jobs = [job for index, job in enumerate(jobs) if index % args.shards == args.shard]
        print(f"[shard] {args.shard}/{args.shards}: {len(jobs)} requests")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    done = {row["traj_id"] for row in read_jsonl(args.out)} if args.out.exists() else set()
    todo = [job for job in jobs if job["traj_id"] not in done]
    if args.max_calls:
        todo = todo[: args.max_calls]
    print(f"[plan] total {len(jobs)}  done {len(done & {j['traj_id'] for j in jobs})}  this run {len(todo)}")

    errors_path = args.out.with_suffix(args.out.suffix + ".errors.jsonl")
    lock = threading.Lock()
    stop = threading.Event()
    counts = {"ok": 0, "error": 0}

    def work(job: dict) -> None:
        if stop.is_set():
            return
        try:
            result = call(job, args, key)
        except QuotaError as error:
            stop.set()
            print(f"[quota] {error}", file=sys.stderr)
            return
        record = {
            "traj_id": job["traj_id"], "ref_type": job["ref_type"], "ref_id": job["ref_id"],
            "item_id": job["item_id"], "constraint_id": job["constraint_id"],
            "condition": job["condition"], "repeat": job["repeat"],
            "model": args.model, "model_tag": args.model_tag, "family": args.family,
            "reasoning_term": REASONING_TERM[args.family], "opener": job["opener"],
            "prompt_sha256": hashlib.sha256(job["prompt"].encode("utf-8")).hexdigest(),
            "max_tokens": args.max_tokens,
            "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            **result,
        }
        with lock:
            target = args.out if result["status"] == "ok" else errors_path
            with target.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            counts[result["status"]] += 1
            finished = counts["ok"] + counts["error"]
            if finished % 50 == 0 or finished == len(todo):
                print(f"[progress] {finished}/{len(todo)} ok {counts['ok']} error {counts['error']}", flush=True)

    with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        for future in as_completed([pool.submit(work, job) for job in todo]):
            future.result()

    done = {row["traj_id"] for row in read_jsonl(args.out)} if args.out.exists() else set()
    remaining = len([job for job in jobs if job["traj_id"] not in done])
    print(f"[done] ok {counts['ok']} error {counts['error']} remaining {remaining}")
    if stop.is_set():
        print("[quota] the provider refused further calls. Wait for the quota window, then rerun the same command.")
        return 3
    return 0 if remaining == 0 or args.max_calls else 1


if __name__ == "__main__":
    raise SystemExit(main())
