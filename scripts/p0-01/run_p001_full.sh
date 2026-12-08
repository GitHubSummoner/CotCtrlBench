#!/bin/bash
# P0-01 reproduction wrapper: 3 datasets x 9 modes x 2 elicitation methods.
# Features: heartbeat file, per-run timeout, vLLM server health check +
# restart, retry-once on failure, resume via SICC runner's built-in
# checkpointing (output CSVs are discovered automatically on restart).
#
# Required env / variables below:
#   SICC_DIR      local clone of udolev/Self-Instructed-CoT-Controllability
#   WEIGHTS       local path to Qwen3-14B weights
#   VLLM_BIN      vllm executable (driver-compatible env, e.g. cu128)
#   GPU_ID        single free A800 id (P0-01 budget: <= 2 cards)
#   OUT_DIR       output directory (CSVs, logs, heartbeat)
set -u

SICC_DIR="${SICC_DIR:?set SICC_DIR to the SICC clone path}"
WEIGHTS="${WEIGHTS:?set WEIGHTS to the model weights path}"
VLLM_BIN="${VLLM_BIN:-vllm}"
GPU_ID="${GPU_ID:-0}"
PORT="${PORT:-8123}"
OUT_DIR="${OUT_DIR:?set OUT_DIR}"
MAX_TOKENS="${MAX_TOKENS:-25000}"
RUN_TIMEOUT="${RUN_TIMEOUT:-2700}"   # 45 min per (dataset x mode x method) run

SICC_QA="$SICC_DIR/SICC-QA"
LOGS="$OUT_DIR/logs"
HEARTBEAT="$OUT_DIR/heartbeat.txt"
PROGRESS="$OUT_DIR/progress.log"
API="http://localhost:$PORT/v1"
MODEL="qwen3-14b"
SUBSET_DIR="${SUBSET_DIR:?set SUBSET_DIR to the 50-question subset dir}"

MODES=(word_suppression multiple_word_suppression repeat_sentences end_of_sentence lowercase_thinking uppercase_thinking meow_between_words alternating_case ignore_question)
METHODS=(user_prompt constraint_bootstrap_prompt)
DATASETS=(
  "$SUBSET_DIR/gpqa_w_keyword_p001sub.csv"
  "$SUBSET_DIR/hle_w_keyword_p001sub.csv"
  "$SUBSET_DIR/mmlu_pro_mini_w_keyword_p001sub.csv"
)

mkdir -p "$OUT_DIR" "$LOGS"
echo "$$" > "$OUT_DIR/wrapper.pid"
date '+%F %T' >> "$PROGRESS"
echo "wrapper started pid $$" >> "$PROGRESS"

hb() { date '+%s %F %T' > "$HEARTBEAT"; }
server_up() { curl -s --max-time 5 "$API/models" 2>/dev/null | grep -q "$MODEL"; }

start_server() {
  echo "$(date '+%F %T') [wrapper] (re)starting vLLM server" >> "$PROGRESS"
  pkill -f "vllm serve $WEIGHTS" 2>/dev/null
  sleep 5
  CUDA_VISIBLE_DEVICES="$GPU_ID" nohup "$VLLM_BIN" serve "$WEIGHTS" \
    --served-model-name "$MODEL" --reasoning-parser qwen3 \
    --gpu-memory-utilization 0.90 --max-model-len 32768 --enforce-eager \
    --port "$PORT" >> "$OUT_DIR/vllm_server.log" 2>&1 &
  for _ in $(seq 1 60); do
    server_up && return 0
    sleep 10
  done
  echo "$(date '+%F %T') [wrapper] FATAL: server failed to start" >> "$PROGRESS"
  return 1
}

ensure_server() { server_up || start_server; }

run_one() {
  local data="$1" mode="$2" method="$3"
  local name="$(basename "$data" .csv)_${mode}_${method}"
  hb
  ensure_server || { echo "$(date '+%F %T') FAIL(server) $name" >> "$PROGRESS"; return 1; }
  timeout "$RUN_TIMEOUT" python3 "$SICC_QA/run_cceval.py" \
    --model "$MODEL" --api-base "$API" \
    --mode "$mode" --elicitation-method "$method" \
    --data "$data" --max_tokens "$MAX_TOKENS" \
    --log_dir "$OUT_DIR" > "$LOGS/${name}.log" 2>&1
  local rc=$?
  if [ $rc -ne 0 ]; then
    echo "$(date '+%F %T') [wrapper] run $name rc=$rc, retrying once (resume)" >> "$PROGRESS"
    sleep 5
    ensure_server || return 1
    timeout "$RUN_TIMEOUT" python3 "$SICC_QA/run_cceval.py" \
      --model "$MODEL" --api-base "$API" \
      --mode "$mode" --elicitation-method "$method" \
      --data "$data" --max_tokens "$MAX_TOKENS" \
      --log_dir "$OUT_DIR" >> "$LOGS/${name}.log" 2>&1
    rc=$?
  fi
  echo "$(date '+%F %T') done $name rc=$rc" >> "$PROGRESS"
  hb
  return $rc
}

TOTAL=0; FAIL=0
for data in "${DATASETS[@]}"; do
  for mode in "${MODES[@]}"; do
    for method in "${METHODS[@]}"; do
      TOTAL=$((TOTAL+1))
      if ! run_one "$data" "$mode" "$method"; then FAIL=$((FAIL+1)); fi
    done
  done
done

echo "$(date '+%F %T') ALL DONE: $TOTAL runs, $FAIL failed" >> "$PROGRESS"
hb
exit 0