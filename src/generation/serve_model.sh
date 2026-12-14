#!/bin/bash
# Serve a model with family-correct reasoning parsing for CoT-CtrlBench.
#
# Usage: serve_model.sh <gpu_id> <port> <family> <weights_path>
#   family: qwen3 | gpt_oss | olmo3
set -euo pipefail

GPU_ID="${1:?gpu id}"
PORT="${2:?port}"
FAMILY="${3:?family: qwen3|gpt_oss|olmo3}"
WEIGHTS="${4:?weights path}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VLLM_BIN="${VLLM_BIN:-vllm}"
GPU_MEM="${GPU_MEM:-0.90}"
MAX_LEN="${MAX_LEN:-32768}"

case "$FAMILY" in
  qwen3)
    EXTRA=(--reasoning-parser deepseek_r1 --chat-template "$SCRIPT_DIR/templates_jinja/qwen3_open_reasoning_prefill.jinja")
    ;;
  gpt_oss)
    # harmony format: native parser; reasoning prefill NOT supported on vLLM
    # 0.11.0 (SICC patches target 0.17.1) -> P2 uses Bootstrap for this family.
    EXTRA=(--reasoning-parser openai_gptoss)
    ;;
  olmo3)
    # OLMo's tokenizer has no  IMD special tokens, so no server-side
    # reasoning parser applies; run_batch_gen splits reasoning/content from
    # raw text (handles text-form tags naturally).
    EXTRA=(--chat-template "$SCRIPT_DIR/templates_jinja/olmo3_open_reasoning_prefill.jinja")
    ;;
  olmo3_instruct)
    # Olmo-3-7B-Instruct was never trained on the <think> format and its own
    # chat template has no such token. The Think prefill template would append
    # "<think>" and force it into a thinking block, so nocot_leak would be true
    # for every sample. Use the model's built-in template instead.
    EXTRA=()
    ;;
  *) echo "unknown family $FAMILY" >&2; exit 1;;
esac

# Triton's JIT launcher links with -lcuda; the driver's dev symlink is not on
# the default linker path, so add the CUDA stubs dir when it exists.
STUBS="/usr/local/cuda-12.8/targets/x86_64-linux/lib/stubs"
if [ -d "$STUBS" ]; then
  export LIBRARY_PATH="$STUBS:${LIBRARY_PATH:-}"
fi

CUDA_VISIBLE_DEVICES="$GPU_ID" "$VLLM_BIN" serve "$WEIGHTS" \
  --served-model-name "$(basename "$WEIGHTS")" \
  --gpu-memory-utilization "$GPU_MEM" --max-model-len "$MAX_LEN" \
  --enforce-eager --port "$PORT" "${EXTRA[@]}"