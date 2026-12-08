# 运行开销与 API 预算台账（runs/）

每次消耗 GPU 算力或调用外部 API 的运行，必须在对应 PR 中新增一条记录文件 `runs/<任务编号>-<run-id>.md`，并同步追加一行到 `runs/ledger.csv`。

## 预算警戒红线（与 `communication.md` 一致）

- **GPU**：本地 4 × A800 (80GB)，默认最多使用 **3 张卡**，留 1 张给他人。截至 2026-12-10 用户放行 GPU 0、1、2。
- **主力 API（`GLM-5.3` / `DeepSeek-V4.1`）**：单任务 > 5,000 次或项目累计达 20,000 次的 **80%（16,000 次）** 必须暂停并发 `[NEEDS-USER]`。
- **按需 API（`GPT-5-mini` / `GPT-5.4` / `TypeSafe Jev`）**：当前核准上限 **0 次**；调用前必须先发 `[NEEDS-USER]` 申请。

## 台账表格式（`runs/ledger.csv`）

```csv
run_id,task_id,date_utc8,gpu_cards,gpu_hours,api_provider,api_model,api_calls,prompt_tokens,completion_tokens,est_cost_cny,cum_api_calls,notes
```
