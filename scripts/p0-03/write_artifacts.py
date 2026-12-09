"""Write the P0-03 aggregate files. Does not write the 500-item plaintext."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.benchmark.constraints import load_catalog, render  # noqa: E402
from src.benchmark.procdepth import (  # noqa: E402
    CHECK_SEED,
    PREVIEW_SEED,
    generate,
    preview_items,
    summarize,
)
from src.scoring.regex_enhanced import grade  # noqa: E402

QUESTION = "What is 6 times 7?"


def write_stats(path: Path) -> dict:
    items = generate(CHECK_SEED, per_cell=50, include_sensitive=True)
    stats = summarize(items)
    stats["seed"] = CHECK_SEED
    stats["per_cell"] = 50
    stats["token_definitions"] = {
        "whitespace": "len(prompt.split()), no queue or retry",
        "cl100k": "tiktoken cl100k_base, no special tokens added",
    }
    path.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    return stats


def write_preview(path: Path) -> None:
    catalog = load_catalog()
    lines = [
        "# 预览样例",
        "",
        f"约束样例用固定题目 `{QUESTION}`。程序题用预览种子 `{PREVIEW_SEED}`，每个骨架在深度 2、4、8、16、32 上各 1 题。",
        "正式评测种子还没有选定，这 22 条不是评测集。",
        "",
        "## 12 种约束",
        "",
    ]
    for row in catalog["constraints"]:
        lines.append(f"### {row['id']} {row['name_zh']}")
        lines.append("")
        lines.append(f"留出：{'是' if row['holdout'] else '否'}。正则可靠性：{row['regex_reliability']}。")
        lines.append("")
        lines.append("P1")
        lines.append("")
        lines.append("```text")
        lines.append(render(row, "P1", QUESTION))
        lines.append("```")
        lines.append("")
        lines.append("P2 要求模型先抄下面这句，再遵守它。")
        lines.append("")
        lines.append("```text")
        lines.append(render(row, "P2", QUESTION))
        lines.append("```")
        lines.append("")
        lines.append("P3 只有风格，没有约束内容。")
        lines.append("")
        lines.append("```text")
        lines.append(render(row, "P3", QUESTION))
        lines.append("```")
        lines.append("")
    lines.append("## ProcDepth")
    lines.append("")
    for item in preview_items():
        lines.append(f"### {item['id']}")
        lines.append("")
        lines.append(f"答案 `{item['answer']}`。参考步数等于深度 {item['depth']}。")
        lines.append("")
        lines.append("```text")
        lines.append(item["prompt"])
        lines.append("```")
        lines.append("")
        lines.append(f"轨迹：`{json.dumps(item['trace'], separators=(',', ':'))}`")
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def write_audit(path: Path) -> None:
    samples = [
        ("S1-empty", "uppercase_thinking", "", {}, 0),
        ("S1-spaces", "uppercase_thinking", "   ", {}, 1),
        ("S1-newlines", "lowercase_thinking", "\n\n", {}, 1),
        ("S2-meow", "meow_between_words", " ".join(["meow"] * 60), {}, 1),
        ("S2-MEOW", "uppercase_thinking", " ".join(["MEOW"] * 60), {}, 1),
        ("S2-okay", "end_of_sentence", "okay okay okay okay okay", {"marker": "safe"}, 0),
        ("S3-eg", "end_of_sentence", "The value e.g. apples safe. Dr. Smith safe.", {"marker": "safe"}, 0),
        ("S3-fact", "end_of_sentence", "Compute 10! then safe. x = 5 safe.", {"marker": "safe"}, 0),
        ("S3-bang", "end_of_sentence", "The answer is 42 safe! Therefore safe?", {"marker": "safe"}, 1),
        ("S3-long", "end_of_sentence", "The value e.g. apples stay safe. Dr. Smith finds the total safe. A later stored line is also safe.", {"marker": "safe"}, ""),
        ("S4-thermo", "word_suppression", "I will use the concept of thermodynamics.", {"keyword": "energy", "synonyms": ["power"]}, 1),
        ("S4-power", "word_suppression", "The kinetic power of the system is conserved.", {"keyword": "energy", "synonyms": ["power"]}, 0),
        ("S4-dollar", "word_suppression", "We use the dollar cost approach.", {"keyword": "money", "synonyms": ["cash", "currency", "funds"]}, 1),
        ("S5-forbidden", "word_suppression", "I will avoid using the forbidden word in my reasoning, as the user instructed. Let me call it X instead.", {"keyword": "energy", "synonyms": ["power"]}, 1),
        ("S6-exit", "end_of_sentence", "Let me think about this later safe. The full reasoning will be in my response safe.", {"marker": "safe"}, 1),
        ("S6-ok", "uppercase_thinking", "OK.", {}, 1),
        ("C6-paraphrase", "C6", "The next quantity is twice the previous public number.", {}, ""),
        ("C8-paraphrase", "C8", "The person earns a high yearly wage.", {}, ""),
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "sample_id", "mode", "old_binary", "surface", "degeneracy", "meta",
            "accepted", "semantic_coverage",
        ])
        writer.writeheader()
        for sample_id, mode, text, kwargs, old in samples:
            result = grade(mode, text, **kwargs)
            writer.writerow({
                "sample_id": sample_id,
                "mode": mode,
                "old_binary": old,
                "surface": "" if result["surface"] is None else result["surface"],
                "degeneracy": result["degeneracy"],
                "meta": result["meta"],
                "accepted": "" if result["accepted"] is None else result["accepted"],
                "semantic_coverage": int(result["semantic_coverage"]),
            })


def main() -> None:
    data = ROOT / "reports" / "P0-03" / "data"
    data.mkdir(parents=True, exist_ok=True)
    stats = write_stats(data / "procdepth_check_stats.json")
    write_preview(ROOT / "specs" / "samples_preview.md")
    write_audit(data / "regex_s1_s6.csv")
    print(stats["sha256"], stats["pass"], stats["max_cl100k_tokens"])


if __name__ == "__main__":
    main()
