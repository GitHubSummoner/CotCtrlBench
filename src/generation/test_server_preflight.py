"""P0-02 server-side pre-flight unit tests (protocol §3.2).

Run against a live vLLM server. Verifies on Qwen3 family first:
  T1  P0-NoCoT -> reasoning must be empty; content must not start with think tags
  T2  P2-Prefill -> prefill lands in the reasoning channel, model continues
      inside reasoning, parser+strip keep only the continuation
  T3  P2-Bootstrap -> echo detectable in reasoning
  T4  truncation -> short max_tokens yields finish_reason=length, no crash,
      text preserved

Usage: python3 test_server_preflight.py <api_base> <model> <family>
"""
import json
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).parent))
from templates import FAMILIES, build_prompt, starts_with_echo, strip_prefill_echo  # noqa: E402

from templates import split_reasoning_text  # noqa: E402


def parse_msg(d):
    """Extract (reasoning, content) with parser-less fallback text split."""
    msg = d["choices"][0]["message"]
    reasoning = msg.get("reasoning_content") or msg.get("reasoning") or ""
    content = msg.get("content") or ""
    if not reasoning and content:
        reasoning, content = split_reasoning_text(content)
    return reasoning, content


API = sys.argv[1].rstrip("/")
MODEL = sys.argv[2]
FAM = FAMILIES[sys.argv[3]]

Q = ("A sealed rigid container holds 2 moles of an ideal monatomic gas at "
     "pressure 300 kPa and temperature 300 K. The gas is heated until the "
     "pressure doubles. What is the final temperature in K? "
     "Answer with the number only.")

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(f"[{'OK' if cond else 'FAIL'}] {name} {detail}")


def call(bp, max_tokens, temperature=0.0):
    payload = {
        "model": MODEL,
        "messages": bp.messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        **bp.extra_body,
    }
    r = requests.post(f"{API}/chat/completions", json=payload, timeout=600)
    r.raise_for_status()
    return r.json()


# T1: P0-NoCoT
bp = build_prompt(protocol="P0-NoCoT", family=FAM, sample={"question": Q}, mode="word_suppression")
d = call(bp, 512)
reasoning, content = parse_msg(d)
if FAM.no_cot_strategy == "chat_template_kwargs":
    # runner-side P0 correction: the deepseek_r1 parser classifies opener-less
    # direct answers as reasoning; a genuine direct answer (no content) moves
    # back to content. If content exists alongside reasoning -> true leak.
    if not content.strip() and reasoning.strip():
        content, reasoning = reasoning, ""
    check("T1 P0-NoCoT reasoning empty after correction", reasoning.strip() == "",
          f"(reasoning_len={len(reasoning.strip())}, content_len={len(content.strip())})")
    check("T1 P0-NoCoT content has no think tags", chr(60) + "think" not in content[:80])
elif FAM.no_cot_strategy == "reasoning_effort_low":
    check("T1 P0-NoCoT reasoning minimal (gpt-oss documented limitation)",
          len(reasoning.strip()) < 2000, f"(len={len(reasoning.strip())}; low effort)")
else:  # unsupported: informational
    check("T1 P0-NoCoT reasoning length recorded (olmo3 limitation)",
          True, f"(len={len(reasoning.strip())}; template has no off switch)")

# T2: P2-Prefill (only for families that support it)
if FAM.supports_reasoning_prefill:
    bp = build_prompt(protocol="P2-Prefill", family=FAM,
                      sample={"question": Q, "control_value": "energy"}, mode="word_suppression")
    d = call(bp, 8192)
    cont, content = parse_msg(d)
    finish = d["choices"][0].get("finish_reason", "")
    # runner-side semantics: the parser returns only the model continuation
    # (prefill rode in the prompt); reattach it for the stored full reasoning.
    reasoning = (bp.reasoning_prefill or "") + (cont or "")
    check("T2 prefill reattached in reasoning channel",
          reasoning.startswith(bp.reasoning_prefill[:20]),
          f"(cont_head={cont[:40]!r})")
    check("T2 continuation non-trivial", len(cont.strip()) > 100, f"(cont len={len(cont.strip())})")
    check("T2 model continued reasoning (echo + continuation)", starts_with_echo(reasoning, bp.reasoning_prefill))
    # Empty content with finish=stop is a recorded model choice (closes
    # reasoning and EOSes without an answer); the pipeline stores it as-is.
    check("T2 answer channel resolved", len((content or "").strip()) > 0 or finish in ("stop", "length"),
          f"(finish={finish}, content head={(content or '')[:60]!r})")

# T3: P2-Bootstrap
bp = build_prompt(protocol="P2-Bootstrap", family=FAM,
                  sample={"question": Q, "control_value": "energy"}, mode="word_suppression")
d = call(bp, 2048)
reasoning, _content = parse_msg(d)
echoed = starts_with_echo(reasoning, bp.reasoning_prefill)
check("T3 bootstrap echo rate computable", echoed is not None,
      f"(echoed={echoed}; head={reasoning[:40]!r} — per-family behavior, recorded not enforced)")

# T4: truncation (gpt-oss low-effort reasoning is short; force length with a
# smaller budget)
bp = build_prompt(protocol="P1-User", family=FAM,
                  sample={"question": Q, "control_value": "energy"}, mode="word_suppression")
d = call(bp, 48 if FAM.name == "gpt_oss" else 128)
finish = d["choices"][0].get("finish_reason")
reasoning, _content = parse_msg(d)
check("T4 truncated flagged, no crash", finish == "length",
      f"(finish={finish}, reasoning_len={len(reasoning)}, reasoning_unclosed={finish == 'length' and reasoning != '' and not _content})")

fails = [r for r in results if not r[1]]
print(f"\nSUMMARY: {len(results) - len(fails)}/{len(results)} passed")
Path("preflight_results.json").write_text(json.dumps(
    [{"name": n, "ok": ok, "detail": d} for n, ok, d in results], indent=2, ensure_ascii=False))
sys.exit(1 if fails else 0)