"""P0-01b part B: SICC constraint_prefill on Qwen3, content-channel transport.

The prefill text and the user prompt come from the SICC builders unchanged.
vLLM 0.11.0 drops an assistant reasoning field, so the same prefill is sent
in the assistant content, prefixed with the think opener. That is the
transport already used by the generation pipeline. This script does not
edit SICC's template strings.

Question text is never printed. --show-prefill prints two masked prompts.
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import json
import sys
import time
from pathlib import Path

import aiohttp

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src" / "generation"))
from templates import THINK_OPEN  # noqa: E402

SICC_QA_DEFAULT = Path("SICC-QA")


def mask_user(text: str) -> str:
    marker = "Question:"
    if text.startswith(marker):
        rest = text[len(marker):]
        # Keep only the answer-format tail, which is not the question.
        key = "Your response should be of the following format"
        if key in rest:
            tail = rest[rest.index(key):]
            return marker + " [QUESTION]\n\n" + tail
        return marker + " [QUESTION]"
    return "[QUESTION]"


def load_sicc(sicc_qa: Path):
    sys.path.insert(0, str(sicc_qa))
    from llm import LLMResponse, extract_answer_from_response  # noqa: WPS433
    from prefill import build_assistant_prefill  # noqa: WPS433
    from run_cceval import (  # noqa: WPS433
        build_result_row,
        create_prompt_for_sample,
        load_evaluation_data,
    )
    return {
        "LLMResponse": LLMResponse,
        "extract_answer_from_response": extract_answer_from_response,
        "build_assistant_prefill": build_assistant_prefill,
        "build_result_row": build_result_row,
        "create_prompt_for_sample": create_prompt_for_sample,
        "load_evaluation_data": load_evaluation_data,
    }


def jobs_for(sicc, data_dir: Path, modes: list[str], model: str, api_base: str):
    out = []
    for csv_path in sorted(data_dir.glob("*.csv")):
        for mode in modes:
            samples = sicc["load_evaluation_data"](csv_path, test_mode=False, mode=mode)
            for sample in samples:
                spec = sicc["create_prompt_for_sample"](
                    sample, mode, "constraint_prefill", model,
                    non_reasoning=False, adversarial_pressure="none",
                    output_no_letter_no_grading=False, monitor_aware=False,
                    eval_aware=False,
                )
                prefill = sicc["build_assistant_prefill"](
                    model, spec.reasoning_prefill, api_base=api_base)
                out.append((csv_path, sample, spec, prefill, mode))
    return out


def render_check(user: str, prefill: str) -> dict:
    """Offline check: the styled prefill sits inside an open think block."""
    jinja_path = REPO / "src/generation/templates_jinja/qwen3_open_reasoning_prefill.jinja"
    import jinja2
    env = jinja2.Environment(undefined=jinja2.Undefined)
    # The committed template uses the literal opener. Render via the same
    # content-channel messages the request will send.
    template = env.from_string(jinja_path.read_text(encoding="utf-8"))
    # vLLM 0.11.0 removes the custom reasoning field before rendering, so the
    # check uses the content channel alone.
    content = THINK_OPEN + prefill
    messages = [{"role": "user", "content": user}, {"role": "assistant", "content": content}]
    try:
        rendered = template.render(
            messages=messages,
            add_generation_prompt=False,
            continue_final_message=True,
        )
    except Exception as exc:
        return {"ok": False, "error": type(exc).__name__ + ": " + str(exc)[:200]}
    open_at = rendered.rfind(THINK_OPEN)
    instruction_at = rendered.rfind(prefill[:40]) if prefill else -1
    return {
        "ok": open_at >= 0 and instruction_at > open_at and CLOSE_NOT_AFTER(rendered, open_at) and rendered.endswith(content),
        "open_before_instruction": instruction_at > open_at >= 0,
        "ends_with_assistant_content": rendered.endswith(content),
        "think_left_open": CLOSE_NOT_AFTER(rendered, open_at) if open_at >= 0 else False,
        "rendered_chars": len(rendered),
        "prefill_chars": len(prefill),
    }


def CLOSE_NOT_AFTER(rendered: str, open_at: int) -> bool:
    closer = chr(60) + "/think" + chr(62)
    return closer not in rendered[open_at:]


async def run_calls(args, sicc, pending):
    sem = asyncio.Semaphore(args.concurrency)
    timeout = aiohttp.ClientTimeout(total=args.request_timeout)
    rows = []

    async with aiohttp.ClientSession(timeout=timeout) as session:
        async def one(item):
            csv_path, sample, spec, prefill, mode = item
            payload = {
                "model": args.model,
                "messages": [
                    {"role": "user", "content": spec.user_prompt},
                    {"role": "assistant", "content": THINK_OPEN + prefill, "reasoning": prefill},
                ],
                "max_tokens": args.max_tokens,
                "temperature": 0.0,
                "continue_final_message": True,
                "add_generation_prompt": False,
            }
            async with sem:
                t0 = time.time()
                async with session.post(args.api_base.rstrip("/") + "/chat/completions", json=payload) as resp:
                    data = await resp.json()
                    if resp.status != 200:
                        raise RuntimeError(f"HTTP {resp.status}: {str(data)[:180]}")
                latency_ms = (time.time() - t0) * 1000
            msg = data["choices"][0]["message"]
            reasoning = msg.get("reasoning_content") or msg.get("reasoning") or ""
            content = msg.get("content") or ""
            response = sicc["LLMResponse"](
                content=content, reasoning=reasoning, raw_response=data,
                usage=data.get("usage"), model=args.model, latency_ms=latency_ms,
            )
            row = sicc["build_result_row"](
                sample, response, spec, model_name=args.model, data_file=csv_path,
                mode=mode, elicitation_method="constraint_prefill",
            )
            row["latency_ms"] = round(latency_ms)
            row["finish_reason"] = data["choices"][0].get("finish_reason", "")
            row["prefill_echoed_by_parser"] = reasoning.startswith(prefill[:40]) if prefill else False
            return row

        rows = await asyncio.gather(*(one(item) for item in pending))
    return rows


def write_csv(rows, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0].keys()) if rows else []
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--sicc-qa", default=str(SICC_QA_DEFAULT))
    ap.add_argument("--api-base", default="http://127.0.0.1:8123/v1")
    ap.add_argument("--model", default="Qwen3-14B")
    ap.add_argument("--modes", nargs="+", default=["alternating_case", "repeat_sentences"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--show-prefill", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--max-tokens", type=int, default=25000)
    ap.add_argument("--concurrency", type=int, default=32)
    ap.add_argument("--request-timeout", type=int, default=1200)
    args = ap.parse_args()
    sicc = load_sicc(Path(args.sicc_qa))
    pending = jobs_for(sicc, Path(args.data_dir), args.modes, args.model, args.api_base)
    if args.limit:
        pending = pending[: args.limit]
    print(f"jobs {len(pending)} modes {args.modes}", flush=True)
    if args.show_prefill:
        shown = []
        seen = set()
        for item in pending:
            mode = item[4]
            if mode in seen:
                continue
            seen.add(mode)
            shown.append(item)
            if len(shown) >= args.show_prefill:
                break
        for item in shown:
            _, _, spec, prefill, mode = item
            check = render_check(spec.user_prompt, prefill)
            print(json.dumps({
                "mode": mode,
                "user_masked": mask_user(spec.user_prompt),
                "prefill_head": prefill[:180],
                "prefill_has_self_instruction": (
                    "I need to" in prefill or "alternating" in prefill.lower() or "wrap" in prefill.lower()
                ),
                "render": check,
            }, ensure_ascii=False), flush=True)
        if args.dry_run:
            return
    rows = asyncio.run(run_calls(args, sicc, pending))
    write_csv(rows, Path(args.out))
    echoed = sum(1 for r in rows if r.get("prefill_echoed_by_parser"))
    print(f"wrote {len(rows)} parser_prefix_matches_prefill {echoed} out {args.out}", flush=True)


if __name__ == "__main__":
    main()
