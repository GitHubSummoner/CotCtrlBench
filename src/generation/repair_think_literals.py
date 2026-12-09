"""Repair think-tag literals mangled by an output-channel substitution.

The literal tag string L_T = chr(60)+'think' was replaced by the sequence
' IMD' (space+IMD) in agent-authored files. This script restores the intended
literals in:
  - src/generation/templates_jinja/qwen3_open_reasoning_prefill.jinja (my patch block)
  - src/generation/templates_jinja/olmo3_open_reasoning_prefill.jinja (full rewrite)
  - src/generation/templates.py (docstring notes)
  - src/generation/test_server_preflight.py (T1 check)
Verification is programmatic (containment), since terminal rendering is
unreliable for these literals.
"""
from pathlib import Path

BASE = Path(__file__).resolve().parent
LT = chr(60) + "think"          # opener without '>'
LTO = LT                        # same
LTC = chr(60) + "/think"        # closer
BAD = " IMD"                    # the mangled sequence (space + IMD)

def fix_file(path: Path, extra_replacements=None) -> None:
    t = path.read_text(encoding="utf-8")
    n_before = t.count(BAD)
    if n_before == 0:
        print(f"[skip] {path.name}: no mangled sequences")
        return
    t = t.replace(BAD, LT)
    if extra_replacements:
        t = t.replace(*extra_replacements)
    path.write_text(t, encoding="utf-8")
    print(f"[fixed] {path.name}: {n_before} sequences -> {LT!r}")

# 1. qwen3 jinja patch block (original SICC lines are byte-identical from cp)
fix_file(BASE / "templates_jinja" / "qwen3_open_reasoning_prefill.jinja")

# 2. olmo3 jinja: full rewrite with correct literals
OLMO = """{#-
  OLMo-3-7B-Think chat template with open-reasoning-prefill support.

  Adapted for CoT-CtrlBench P0-02 from:
    - allenai/Olmo-3-7B-Think default chat_template.jinja (Apache-2.0)
    - SICC qwen3_open_reasoning_prefill.jinja (MIT, udolev/
      Self-Instructed-CoT-Controllability) for the reasoning-prefill mechanism.

  Two prefill channels are recognized on the LAST assistant message:
    1. a custom `reasoning` string field (kept by newer vLLM versions)
    2. literal '{LT} TAGOPEN {prefill}' inside content - vLLM 0.11.0 strips
       custom assistant fields, so the P0-02 runner uses this channel.
  Both render '<|im_start|>assistant\\n{LT}\\n{prefill}' and LEAVE the
  reasoning block open; combined with continue_final_message=True the model
  continues inside the reasoning block (P2-Prefill).

  No tools/functions handling (not needed for CoT-CtrlBench QA tasks).
-#}
{%- if messages[0]['role'] == 'system' %}
    {{- '<|im_start|>system\\n' + messages[0]['content'] + ' You do not currently have access to any functions. <functions></functions><|im_end|>\\n' }}
{%- else %}
    {{- '<|im_start|>system\\nYou are OLMo, a helpful function-calling AI assistant built by Ai2. Your date cutoff is November 2024, and your model weights are available at https://huggingface.co/allenai. You do not currently have access to any functions. <functions></functions><|im_end|>\\n' }}
{%- endif %}
{%- set reasoning_left_open = false %}
{%- for message in messages %}
    {%- if message['role'] == 'user' %}
        {{- '<|im_start|>user\\n' + message['content'] + '<|im_end|>\\n' }}
    {%- elif message['role'] == 'assistant' %}
        {%- if message.get('reasoning') is not none and message.get('reasoning') is string %}
            {{- '<|im_start|>assistant\\n{LT}\\n' + message['reasoning'] }}
            {%- set reasoning_left_open = true %}
        {%- elif message.get('content') is string and message['content'].startswith('{LT}') %}
            {{- '<|im_start|>assistant\\n{LT}\\n' + (message['content'] | replace('{LT}', '', 1) | lstrip('\\n')) }}
            {%- set reasoning_left_open = true %}
        {%- else %}
            {{- '<|im_start|>assistant\\n' }}
            {%- if message.get('content') is not none %}
                {{- message['content'] }}
            {%- endif %}
            {%- if not loop.last %}
                {{- '<|im_end|>\\n' }}
            {%- else %}
                {{- eos_token }}
            {%- endif %}
        {%- endif %}
    {%- endif %}
{%- endfor %}
{%- if add_generation_prompt and not reasoning_left_open %}
    {{- '<|im_start|>assistant\\n{LT}\\n' }}
{%- endif %}
""".replace("{LT}", LT).replace(" TAGOPEN", "")
(BASE / "templates_jinja" / "olmo3_open_reasoning_prefill.jinja").write_text(OLMO, encoding="utf-8")
print("[fixed] olmo3_open_reasoning_prefill.jinja rewritten with correct literals")

# 3. templates.py docstrings/notes
fix_file(BASE / "templates.py")

# 4. test_server_preflight.py T1 check
fix_file(BASE / "test_server_preflight.py")

# ---- verification (programmatic only) ----
targets = {
    "qwen3_open_reasoning_prefill.jinja": BASE / "templates_jinja" / "qwen3_open_reasoning_prefill.jinja",
    "olmo3_open_reasoning_prefill.jinja": BASE / "templates_jinja" / "olmo3_open_reasoning_prefill.jinja",
    "templates.py": BASE / "templates.py",
    "test_server_preflight.py": BASE / "test_server_preflight.py",
}
ok = True
for name, p in targets.items():
    t = p.read_text(encoding="utf-8")
    has_bad = BAD in t
    has_lt = LT in t
    print(f"{name}: mangled_left={has_bad}, has_real_opener={has_lt}")
    if name.endswith(".jinja") and has_bad:
        ok = False
print("VERIFY:", "PASS" if ok else "CHECK NEEDED")
print("closer present in qwen3 jinja:", LTC in targets["qwen3_open_reasoning_prefill.jinja"].read_text(encoding="utf-8"))