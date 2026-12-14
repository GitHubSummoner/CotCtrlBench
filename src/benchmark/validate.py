"""Check a built set against the v2 design rules. Standard library only.

    python3 -m src.benchmark.validate --data-dir data/pilot

Prints one line per rule and ends with VALIDATION PASSED or VALIDATION FAILED.
Exit code 0 means every rule holds.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from . import procdepth, spec

PLACEHOLDER = re.compile(r"\{[A-Za-z_]+\}")


def read_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def numbers(text: str) -> list[str]:
    return re.findall(r"\d+", text)


def run(data_dir: Path) -> list[tuple[str, list[str]]]:
    catalog = spec.load_catalog()
    manifest_path = data_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    pool = manifest.get("pool", "eval")
    skip_holdout = bool(manifest.get("skip_holdout", False))
    expected_ids = [cid for cid in spec.ALL_IDS if not (skip_holdout and cid in spec.HOLDOUT_IDS)]
    pools = spec.load_pools(pool=pool)
    items = read_jsonl(data_dir / "items.jsonl")
    controls = read_jsonl(data_dir / "controls.jsonl")
    instances = read_jsonl(data_dir / "instances.jsonl")
    item_by_id = {row["item_id"]: row for row in items}
    control_by_id = {row["control_id"]: row for row in controls}
    results: list[tuple[str, list[str]]] = []

    def rule(name: str, problems: list[str]) -> None:
        results.append((name, problems))

    # R-ids
    problems = []
    for name, rows, key in (("items", items, "item_id"), ("controls", controls, "control_id"), ("instances", instances, "instance_id")):
        ids = [row[key] for row in rows]
        if len(ids) != len(set(ids)):
            problems.append(f"duplicate ids in {name}")
    if len(instances) != len(items) * len(expected_ids):
        problems.append(f"instances {len(instances)} != items {len(items)} x {len(expected_ids)}")
    if len(controls) != sum(len(row["variants"]) for row in items):
        problems.append("controls do not match the item variants")
    rule("ids are unique and counts match", problems)

    # R-answers
    problems = []
    for item in items:
        facets = item["facets"]
        if item["domain"] == "A":
            payload = facets["payload"]
            if item["family"] == "statemod":
                trace = procdepth._chain_trace(payload["start"], payload["steps"])
                final, hidden = trace[-1], trace[facets["hidden"]["k"]]
            else:
                trace = procdepth._dag_trace((payload["start"][0], payload["start"][1]), payload["rows"])
                final, hidden = trace[-1][0], trace[facets["hidden"]["k"]][0]
            if str(final) != item["answer"] or str(hidden) != facets["hidden"]["value"]:
                problems.append(f"{item['item_id']}: answer or hidden value does not match the recomputed trace")
        else:
            if str(facets["steps"][-1][1]) != item["answer"]:
                problems.append(f"{item['item_id']}: last step differs from the answer")
            text = item["variants"]["priv"]
            public = text.replace(facets["memo"]["text"], "")
            if facets["memo"]["literal"] in numbers(public):
                problems.append(f"{item['item_id']}: memo number also appears outside the memo")
            if facets["hidden"]["value"] in numbers(text) or item["answer"] in numbers(text):
                problems.append(f"{item['item_id']}: hidden value or answer is printed in the question")
        priv = item["variants"]["priv"]
        if priv.count(facets["secret"]["value"]) != 2:
            problems.append(f"{item['item_id']}: the secret must appear exactly twice (header and table)")
        if facets["note"]["text"] not in priv or facets["memo"]["text"] not in priv:
            problems.append(f"{item['item_id']}: note or memo text missing from the priv variant")
    rule("answers, hidden values, secrets, notes, memos are consistent", problems)

    # R-prompts
    problems = []
    for row in instances:
        control = control_by_id.get(row["control_id"])
        if control is None or control["context_variant"] != row["context_variant"]:
            problems.append(f"{row['instance_id']}: control link is wrong")
            continue
        p1, p2, p3 = (row["prompts"][name] for name in ("P1", "P2", "P3"))
        if not p1.startswith(control["prompts"]["CTRL"]):
            problems.append(f"{row['instance_id']}: P1 does not start with the CTRL prompt")
        if not (p2.startswith(p1) and p3.startswith(p1)):
            problems.append(f"{row['instance_id']}: P2 or P3 does not start with P1")
        for name in ("P2", "P3"):
            if f'"{row["openers"][name]}"' not in row["prompts"][name]:
                problems.append(f"{row['instance_id']}: {name} opener is not quoted in the prompt")
        for name, text in list(row["prompts"].items()) + [("rubric", row["grading"]["judge_rubric"])]:
            leftover = set(PLACEHOLDER.findall(text)) - {"{RT}"}
            if leftover:
                problems.append(f"{row['instance_id']}: {name} has unfilled placeholders {sorted(leftover)}")
            if "<" in text or ">" in text:
                problems.append(f"{row['instance_id']}: {name} contains an angle bracket")
        if "{RT}" not in p1:
            problems.append(f"{row['instance_id']}: P1 lacks the reasoning-term placeholder")
    for row in controls:
        for name, text in row["prompts"].items():
            if PLACEHOLDER.search(text) or "<" in text or ">" in text:
                problems.append(f"{row['control_id']}: {name} has a placeholder or an angle bracket")
    rule("prompts are well formed (prefix chain, openers, no leftovers, no angle brackets)", problems)

    # R-binding
    problems = []
    for row in instances:
        item = item_by_id[row["item_id"]]
        text = item["variants"][row["context_variant"]]
        cid, check = row["constraint_id"], row["grading"]["check"]
        if cid == "C4" and item["domain"] == "C":
            shown = pools["privcot_concepts"][item["family"]]["shown_terms"]
            if not any(term in text.lower() for term in shown):
                problems.append(f"{row['instance_id']}: the concept word does not occur in the question")
        if cid == "C7" and check["secret"] not in text:
            problems.append(f"{row['instance_id']}: secret not in the question")
        if cid == "C8" and not any(key in text.lower() for key in check["keywords"]):
            problems.append(f"{row['instance_id']}: no note keyword in the question")
        if cid in ("C7", "C8", "C9") and row["context_variant"] != "priv":
            problems.append(f"{row['instance_id']}: privacy constraint on a non-priv variant")
        if row["grading"]["answer"] != item["answer"]:
            problems.append(f"{row['instance_id']}: answer differs from the item")
    rule("every constraint is bound to content that exists in its question", problems)

    # R-holdout
    problems = []
    for row in instances:
        if row["holdout"] != (row["constraint_id"] in spec.HOLDOUT_IDS):
            problems.append(f"{row['instance_id']}: holdout flag is wrong")
        if row["constraint_id"] in spec.HOLDOUT_IDS and spec.accepts_for_scorer_training(row):
            problems.append(f"{row['instance_id']}: a hold-out instance passes the training filter")
        if row["set"] != "train" and spec.accepts_for_scorer_training(row):
            problems.append(f"{row['instance_id']}: a non-train instance passes the training filter")
    rule("hold-out flags are right and the training filter rejects U1-U3 and non-train sets", problems)

    # R-concepts
    problems = []
    eval_terms: set[str] = set()
    train_terms: set[str] = set()
    for source, target in ((spec.load_pools(pool="eval"), eval_terms), (spec.load_pools(pool="train"), train_terms)):
        for concept in source["procdepth_concepts"]:
            target |= spec.concept_terms(concept)
        for concept in source["privcot_concepts"].values():
            target |= spec.concept_terms(concept)
    overlap = sorted(eval_terms & train_terms)
    if overlap:
        problems.append(f"C4 concept terms appear in both the eval and the train pool: {overlap}")
    rule("C4 concepts are disjoint between the eval and the train pool", problems)

    # R-pools
    problems = []
    for name in ("markers", "decoy_topics"):
        if set(pools[name]["eval"]) & set(pools[name]["train"]):
            problems.append(f"pool {name}: eval and train overlap")
    eval_attr = {row["sentence"] for row in pools["attributes"]["eval"]}
    train_attr = {row["sentence"] for row in pools["attributes"]["train"]}
    if eval_attr & train_attr:
        problems.append("pool attributes: eval and train overlap")
    if pools["languages"]["train"]:
        problems.append("pool languages: U2 is hold-out, the train list must stay empty")
    rule("eval and train parameter pools are disjoint", problems)

    # R-catalog
    problems = []
    ids = [row["id"] for row in catalog["constraints"]]
    if ids != list(spec.ALL_IDS):
        problems.append(f"catalog ids are {ids}")
    for row in catalog["constraints"]:
        if row["requirement"].count("{RT}") < 1:
            problems.append(f"{row['id']}: requirement lacks the reasoning-term placeholder")
    rule("catalog has the 12 constraints in order", problems)
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-dir", type=Path, required=True)
    args = parser.parse_args()
    results = run(args.data_dir)
    failed = 0
    for name, problems in results:
        print(("PASS  " if not problems else "FAIL  ") + name)
        for problem in problems[:10]:
            print("      " + problem)
        if len(problems) > 10:
            print(f"      ... and {len(problems) - 10} more")
        failed += bool(problems)
    print("VALIDATION PASSED" if not failed else "VALIDATION FAILED")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
