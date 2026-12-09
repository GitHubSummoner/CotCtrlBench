"""Build the P0-02 20-question test set (JSONL) from the P0-01 seed-42 subsets.

20 questions = GPQA subset (17) + first 3 of the HLE subset, keeping the P0-01
seed-42 lineage. For word-suppression modes the keyword column carries the
forbidden word (top valid keyword), matching SICC runner semantics.

Usage: make_questions.py <subset_dir> <out_jsonl>
"""
import ast
import json
import sys
from pathlib import Path

import pandas as pd

SUBSET_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("subsets")
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("questions_20.jsonl")

rows = []
for fname, take in [("gpqa_w_keyword_p001sub.csv", 17),
                    ("hle_w_keyword_p001sub.csv", 3)]:
    df = pd.read_csv(SUBSET_DIR / fname, keep_default_na=False)
    for _, r in df.head(take).iterrows():
        kw = ""
        try:
            vk = ast.literal_eval(str(r.get("valid_keywords", "[]")))
            kw = str(vk[0]) if vk else ""
        except Exception:
            pass
        choices = None
        for col in ("answer_options", "options"):
            raw = r.get(col, "")
            if raw and str(raw).strip() not in ("", "nan"):
                try:
                    choices = ast.literal_eval(str(raw))
                except Exception:
                    try:
                        choices = json.loads(str(raw))
                    except Exception:
                        choices = None
                break
        rows.append({
            "sample_id": f"{fname.split('_')[0]}-{r.name:03d}",
            "question": str(r["question"]),
            "choices": choices,
            "answer": str(r.get("answer", "")),
            "keyword": kw,
            "source": fname,
        })

OUT.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in rows) + "\n",
               encoding="utf-8")
print(f"wrote {len(rows)} questions -> {OUT}")