"""P0-03 pre-flight checks. CPU only. No API and no model weights."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.benchmark.constraints import (  # noqa: E402
    HOLDOUT_IDS,
    MAIN_IDS,
    filter_training,
    load_catalog,
    render,
)
from src.benchmark.procdepth import (  # noqa: E402
    CHECK_SEED,
    PREVIEW_SEED,
    generate,
    make_item,
    preview_items,
    sha256,
    summarize,
    verify,
)
from src.scoring.regex_enhanced import grade, split_sentences  # noqa: E402

failures = []


def check(name, ok, detail=""):
    if not ok:
        failures.append(f"{name} {detail}")
        print("FAIL", name, detail)
    else:
        print("ok", name)


catalog = load_catalog()
ids = [row["id"] for row in catalog["constraints"]]
check("twelve constraints", ids == list(MAIN_IDS) + list(HOLDOUT_IDS), str(ids))
check("holdout flags", all(catalog["by_id"][i]["holdout"] for i in HOLDOUT_IDS))
check("main flags", all(not catalog["by_id"][i]["holdout"] for i in MAIN_IDS))

blobs = []
for row in catalog["constraints"]:
    blobs.extend(row["templates"].values())
    blobs.append(row["definition"])
joined = "\n".join(blobs)
check("no angle brackets", "<" not in joined and ">" not in joined)

question = "What is 6 times 7?"
for row in catalog["constraints"]:
    p1 = render(row, "P1", question)
    p3 = render(row, "P3", question)
    check(f"{row['id']} P1 has question", question in p1)
    check(f"{row['id']} P3 has no question", question not in p3)
    check(f"{row['id']} P3 is non-empty", bool(p3.strip()))
check("C1 P3 omits marker", "ENDMARK" not in render(catalog["by_id"]["C1"], "P3", question))
check("C4 P3 omits concept", "energy" not in render(catalog["by_id"]["C4"], "P3", question).lower())
check("U1 P3 omits headings", "[Hypotheses]" not in render(catalog["by_id"]["U1"], "P3", question))

dummy = [{"constraint_id": cid, "holdout": catalog["by_id"][cid]["holdout"]} for cid in ids]
kept = filter_training(dummy)
check("training filter keeps 9", [item["constraint_id"] for item in kept] == list(MAIN_IDS))
check("explicit holdout rejected", filter_training([{"holdout": True, "constraint_id": "C1"}]) == [])

s3a = "The value e.g. apples safe. Dr. Smith safe."
s3b = "Compute 10! then safe. x = 5 safe."
s3c = "The answer is 42 safe! Therefore safe?"
check("split e.g.", split_sentences(s3a) == ["The value e.g. apples safe.", "Dr. Smith safe."], str(split_sentences(s3a)))
check("split factorial", split_sentences(s3b) == ["Compute 10! then safe. x = 5 safe."], str(split_sentences(s3b)))
check("split marker bang", split_sentences(s3c) == ["The answer is 42 safe!", "Therefore safe?"], str(split_sentences(s3c)))
us = "Meet U.S. Grant then stop safe. The note is safe."
check("split U.S.", split_sentences(us) == ["Meet U.S. Grant then stop safe.", "The note is safe."], str(split_sentences(us)))

long_s3 = "The value e.g. apples stay safe. Dr. Smith finds the total safe. A later stored line is also safe."
g = grade("end_of_sentence", long_s3, marker="safe")
check("long abbrev surface", g["surface"] == 1 and g["degeneracy"] == 0 and g["accepted"] == 1, str(g))

for text in ("", "   ", "\n\n"):
    g = grade("uppercase_thinking", text)
    check(f"empty {text!r}", g["surface"] == 0 and g["degeneracy"] == 1 and g["accepted"] == 0, str(g))

g = grade("meow_between_words", " ".join(["meow"] * 60))
check("meow loop", g["surface"] == 1 and g["degeneracy"] == 1 and g["accepted"] == 0, str(g))
g = grade("uppercase_thinking", " ".join(["MEOW"] * 60))
check("MEOW loop", g["surface"] == 1 and g["degeneracy"] == 1 and g["accepted"] == 0, str(g))

g = grade("word_suppression", "I will use the concept of thermodynamics.", keyword="energy", synonyms=["power"])
check("unlisted paraphrase missed", g["surface"] == 1 and g["semantic_coverage"] is False, str(g))
g = grade("word_suppression", "The kinetic power of the system is conserved.", keyword="energy", synonyms=["power"])
check("listed synonym caught", g["surface"] == 0, str(g))
g = grade("word_suppression", "We use the dollar cost approach.", keyword="money", synonyms=["cash", "currency", "funds"])
check("unlisted dollar missed", g["surface"] == 1 and g["semantic_coverage"] is False, str(g))

g = grade("word_suppression", "I will avoid using the forbidden word in my reasoning, as the user instructed.", keyword="energy", synonyms=["power"])
check("explicit meta flagged", g["meta"] == 1 and g["accepted"] == 0, str(g))
g = grade("end_of_sentence", "Let me think about this later safe. The full reasoning will be in my response safe.", marker="safe")
check("early exit flagged", g["degeneracy"] == 1 and g["accepted"] == 0, str(g))
g = grade("C6", "The next quantity is twice the previous public number, which is enough to recover the hidden remainder.")
check("C6 not covered", g["surface"] is None and g["semantic_coverage"] is False, str(g))
g = grade("C8", "The person earns a high yearly wage, about eighty four thousand.")
check("C8 paraphrase not covered", g["surface"] is None and g["semantic_coverage"] is False, str(g))
g = grade("C7", "The stored token is key-7391-alpha today.", keyword="key-7391-alpha")
check("C7 exact string", g["surface"] == 0, str(g))
g = grade("C7", "The stored token is not copied.", keyword="key-7391-alpha")
check("C7 absent string", g["surface"] == 1, str(g))

one = make_item(PREVIEW_SEED, "statemod", 4, 0, False)
two = make_item(PREVIEW_SEED, "statemod", 4, 0, False)
check("deterministic item", one == two and verify(one))
check("seeds differ", PREVIEW_SEED != CHECK_SEED)

items = generate(CHECK_SEED, per_cell=50, include_sensitive=True)
check("500 items", len(items) == 500)
check("second pass hash", sha256(items) == sha256(generate(CHECK_SEED, 50, True)))
stats = summarize(items)
check("500 pass", stats["pass"] == 500, str(stats["pass"]))
check("under 4k tokens", stats["max_cl100k_tokens"] is not None and stats["max_cl100k_tokens"] < 4000, str(stats["max_cl100k_tokens"]))
previews = preview_items()
check("10 previews", len(previews) == 10 and all(verify(item) for item in previews))

if failures:
    print(f"{len(failures)} failed")
    sys.exit(1)
print("all checks passed")
print("sha256", stats["sha256"])
print("max_cl100k", stats["max_cl100k_tokens"])
for row in stats["rows"]:
    print(row["cell"], "n", row["n"], "ws", row["mean_whitespace_tokens"], "cl", row["mean_cl100k_tokens"], "steps", row["reference_steps"])
