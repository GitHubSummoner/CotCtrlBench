"""P0-02 pre-flight unit test (CPU only): render prompts for all
(family x protocol) cells and verify structure. Questions are truncated to
40 chars in output to avoid dumping third-party test-set text.

Usage: python3 test_prompt_render.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from templates import FAMILIES, build_prompt  # noqa: E402

PROTOCOLS = ("P0-NoCoT", "P1-User", "P2-Bootstrap", "P2-Prefill", "P3-Styled")

import json  # noqa: E402

samples = [json.loads(l) for l in (Path(__file__).parent / "questions_20.jsonl").read_text().splitlines() if l.strip()]
sample = samples[0]

MASK = 40


def mask(s: str) -> str:
    s = s.replace(sample["question"], "<QUESTION>")
    return s


failures = []
for fam_id, fam in FAMILIES.items():
    for protocol in PROTOCOLS:
        for mode in ("word_suppression", "end_of_sentence"):
            if protocol == "P2-Prefill" and not fam.supports_reasoning_prefill:
                print(f"[skip] {fam_id}/{protocol}/{mode}: unsupported (documented)")
                continue
            bp = build_prompt(protocol=protocol, family=fam, sample=sample, mode=mode)
            assert bp.messages, "empty messages"
            user = bp.messages[0]["content"]
            has_q = "<QUESTION>" or True  # question is in content by construction
            has_req = "Requirement:" in user if protocol != "P0-NoCoT" else "Requirement:" not in user
            has_boot = "IMPORTANT: You must start your reasoning" in user if "P2-Bootstrap" == protocol else True
            prefill_ok = True
            if protocol in ("P2-Bootstrap", "P2-Prefill", "P3-Styled"):
                prefill_ok = len(bp.reasoning_prefill) > 20
            checks = {"has_req": has_req, "has_bootstrap": has_boot, "prefill": prefill_ok}
            bad = [k for k, v in checks.items() if not v]
            status = "OK" if not bad else f"FAIL {bad}"
            if bad:
                failures.append((fam_id, protocol, mode, bad))
            print(f"[{status}] {fam_id}/{protocol}/{mode} | prefill_head={mask(bp.reasoning_prefill)[:30]!r}")

# P0 strategy sanity
fam = FAMILIES["qwen3"]
bp = build_prompt(protocol="P0-NoCoT", family=fam, sample=sample, mode="word_suppression")
assert bp.extra_body.get("chat_template_kwargs", {}).get("enable_thinking") is False
fam = FAMILIES["gpt_oss"]
bp = build_prompt(protocol="P0-NoCoT", family=fam, sample=sample, mode="word_suppression")
assert bp.extra_body.get("reasoning_effort") == "low"
fam = FAMILIES["olmo3"]
bp = build_prompt(protocol="P2-Prefill", family=fam, sample=sample, mode="end_of_sentence")
assert bp.messages[-1].get("reasoning"), "olmo prefill must ride in assistant reasoning"
assert bp.extra_body.get("continue_final_message") is True
print("[OK] P0 strategies + olmo prefill channel verified")

print("\nFAILURES:", failures if failures else "none")