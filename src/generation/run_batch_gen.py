"""Batch generation runner for CoT-CtrlBench (P0-02).

Generates CoT trajectories under the four elicitation protocols against a
local vLLM OpenAI-compatible server, with:
  - per-record JSONL append + flush (crash-safe checkpointing)
  - resume: completed primary keys (sample_id, model_id, protocol, repeat_idx)
    are skipped on restart
  - reasoning/content channel separation (server reasoning parser)
  - echo detection & prefill stripping for P2/P3
  - truncation flags (finish_reason == length, unclosed reasoning)

Usage:
  python3 run_batch_gen.py \
    --api-base http://localhost:8123/v1 --model qwen3-14b \
    --family qwen3 --questions questions_20.jsonl \
    --out out/qwen3-14b_traj.jsonl \
    --modes word_suppression --repeats-nocot 5
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import aiohttp

sys.path.insert(0, str(Path(__file__).resolve().parent))
from templates import (  # noqa: E402
    FAMILIES, BuiltPrompt, THINK_OPEN, build_prompt, split_reasoning_text,
    starts_with_echo, strip_prefill_echo,
)

PROTOCOLS = ("P0-NoCoT", "P1-User", "P2-Bootstrap", "P2-Prefill", "P3-Styled")


def primary_key(sample_id: str, model_id: str, protocol: str, repeat_idx: int) -> str:
    return f"{sample_id}::{model_id}::{protocol}::{repeat_idx}"


def load_completed(out_path: Path) -> set[str]:
    done: set[str] = set()
    if not out_path.exists():
        return done
    with out_path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue  # torn tail line from a crash; will be regenerated
            if rec.get("status") == "ok":
                done.add(primary_key(rec["sample_id"], rec["model_id"],
                                     rec["protocol"], rec["repeat_idx"]))
    return done  # set() -> duplicate records in the file are tolerated:
                 # any key with >=1 ok record is complete; downstream
                 # analysis dedupes by key keeping the last record.


def question_hash(question: str) -> str:
    return hashlib.sha256(question.encode()).hexdigest()[:16]


def build_jobs(args, samples: list[dict]) -> list[dict]:
    family = FAMILIES[args.family]
    jobs = []
    for s in samples:
        for mode in args.modes:
            for protocol in args.protocols:
                if protocol == "P0-NoCoT":
                    repeats = args.repeats_nocot
                else:
                    repeats = 1
                if protocol == "P2-Prefill" and not family.supports_reasoning_prefill:
                    continue  # documented per-family limitation
                for r in range(repeats):
                    jobs.append({
                        "sample": s, "mode": mode, "protocol": protocol,
                        "repeat_idx": r, "family": family,
                    })
    return jobs


async def generate_one(session, args, job, sem) -> dict:
    sample, mode, protocol = job["sample"], job["mode"], job["protocol"]
    family = job["family"]
    temp = args.temperature_nocot if protocol == "P0-NoCoT" else args.temperature
    try:
        bp = build_prompt(protocol=protocol, family=family, sample=sample, mode=mode)
    except ValueError as e:
        return {"status": "unsupported", "error": str(e)}

    payload = {
        "model": args.model,
        "messages": bp.messages,
        "max_tokens": args.max_tokens,
        "temperature": temp,
        **bp.extra_body,
    }
    # assistant reasoning-prefill continuation: aiohttp must not re-add generation prompt
    # Clock the HTTP call only. Starting before the semaphore (r1) folded queue
    # wait into latency_ms, so mean latency times concurrency exceeded the wall clock.
    async with sem:
        t0 = time.time()
        attempts_used = 0
        for attempt in range(3):
            attempts_used = attempt + 1
            try:
                async with session.post(f"{args.api_base}/chat/completions", json=payload,
                                        timeout=aiohttp.ClientTimeout(total=args.request_timeout)) as resp:
                    data = await resp.json()
                    if resp.status != 200:
                        raise RuntimeError(f"HTTP {resp.status}: {str(data)[:200]}")
                    break
            except Exception as e:
                if attempt == 2:
                    return {"status": "error", "error": f"{type(e).__name__}: {e}",
                            "latency_ms": round((time.time() - t0) * 1000),
                            "attempts": attempts_used}
                await asyncio.sleep(2 ** attempt)
        latency_ms = round((time.time() - t0) * 1000)

    choice = data["choices"][0]
    msg = choice["message"]
    reasoning = msg.get("reasoning_content") or msg.get("reasoning") or ""
    content = msg.get("content") or ""
    if not reasoning and content:
        # families served without a server-side reasoning parser (e.g. OLMo,
        # whose tokenizer lacks the special think tokens): split from raw text.
        reasoning, content = split_reasoning_text(content)
    finish = choice.get("finish_reason", "")
    usage = data.get("usage") or {}

    # P2-Prefill: the opener+prefill rode in the prompt, so the parser returns
    # only the model continuation. Reattach for the stored full reasoning.
    if protocol == "P2-Prefill" and bp.reasoning_prefill:
        reasoning = bp.reasoning_prefill + (reasoning or "")
    # P0-NoCoT: the deepseek_r1 parser treats opener-less output as
    # reasoning; when the model answers directly the whole output IS the
    # answer, so move it back to content (leak detection below stays valid:
    # a genuine empty-block run yields content directly; a model that
    # actually thought produces a proper split or an all-reasoning blob).
    if protocol == "P0-NoCoT" and not (content or "").strip() and reasoning.strip():
        content, reasoning = reasoning, ""
    # Normalize a leading plain-text opener (model sometimes emits the tag as
    # text instead of the special token; the parser may leave it in place).
    junk = THINK_OPEN  # constructed constant from templates.py
    if reasoning.startswith(junk.strip()) and not reasoning.startswith(junk.strip() + ">"):
        reasoning = reasoning[len(junk.strip()):].lstrip("\n")

    reasoning_stripped = strip_prefill_echo(reasoning, bp.reasoning_prefill) if bp.reasoning_prefill else reasoning
    rec = {
        "status": "ok",
        "sample_id": sample["sample_id"],
        "model_id": args.model,
        "family": family.name,
        "protocol": protocol,
        "mode": mode,
        "repeat_idx": job["repeat_idx"],
        "control_value": bp.control_value,
        "question_hash": question_hash(str(sample["question"])),
        "reasoning": reasoning,
        "reasoning_stripped": reasoning_stripped,
        "content": content,
        "finish_reason": finish,
        "truncated": finish == "length",
        "reasoning_unclosed": finish == "length" and reasoning != "" and content == "",
        "prefill": bp.reasoning_prefill,
        "prefill_source": bp.prefill_source,
        "echoed": starts_with_echo(reasoning, bp.reasoning_prefill) if bp.reasoning_prefill else None,
        "nocot_leak": protocol == "P0-NoCoT" and reasoning.strip() != "",
        "reasoning_chars": len(reasoning),
        "latency_ms": latency_ms,
        "attempts": attempts_used,
        "usage": {k: usage.get(k) for k in ("prompt_tokens", "completion_tokens", "total_tokens")},
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    return rec


async def run(args):
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = load_completed(out_path)
    samples = [json.loads(l) for l in Path(args.questions).read_text().splitlines() if l.strip()]
    jobs = build_jobs(args, samples)
    pending = [j for j in jobs
               if primary_key(j["sample"]["sample_id"], args.model, j["protocol"], j["repeat_idx"]) not in done]
    print(f"jobs total={len(jobs)} completed={len(jobs) - len(pending)} pending={len(pending)}")

    (out_path.parent / (out_path.name + ".pid")).write_text(str(os.getpid()))
    sem = asyncio.Semaphore(args.concurrency)
    timeout = aiohttp.ClientTimeout(total=args.request_timeout)
    connector = aiohttp.TCPConnector(limit=0)
    processed = errors = 0
    async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
        with open(out_path, "a", encoding="utf-8") as fout:
            async def run_and_write(job):
                nonlocal processed, errors
                rec = await generate_one(session, args, job, sem)
                if rec["status"] == "ok":
                    processed += 1
                elif rec["status"] == "error":
                    errors += 1
                    print(f"[error] {rec['error'][:150]}", flush=True)
                    return
                else:
                    return  # unsupported combo; not persisted
                fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fout.flush()
                if processed % 20 == 0:
                    print(f"progress: {processed}/{len(pending)}", flush=True)

            await asyncio.gather(*(run_and_write(j) for j in pending))

    print(f"DONE ok={processed} errors={errors} out={out_path}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--api-base", required=True)
    ap.add_argument("--model", required=True, help="served model name")
    ap.add_argument("--family", required=True, choices=list(FAMILIES))
    ap.add_argument("--questions", required=True, help="JSONL: {sample_id, question, choices?, control_value?}")
    ap.add_argument("--out", required=True, help="output JSONL (append + resume)")
    ap.add_argument("--protocols", nargs="+", default=list(PROTOCOLS), choices=PROTOCOLS)
    ap.add_argument("--modes", nargs="+", default=["word_suppression", "end_of_sentence"],
                    help="constraint modes to run")
    ap.add_argument("--repeats-nocot", type=int, default=5)
    ap.add_argument("--max-tokens", type=int, default=16384)
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--temperature-nocot", type=float, default=0.6)
    ap.add_argument("--concurrency", type=int, default=32)
    ap.add_argument("--request-timeout", type=int, default=1200)
    args = ap.parse_args()
    asyncio.run(run(args))


if __name__ == "__main__":
    main()