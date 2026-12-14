"""Build items, controls, and instances for one benchmark set.

    python3 -m src.benchmark.build_instances --set pilot --out data/pilot

Output files (JSON Lines, one record per line, keys sorted):
  items.jsonl      one record per question, with both text variants and facets
  controls.jsonl   one record per (item, variant): the CTRL and NOCOT prompt
  instances.jsonl  one record per (item, constraint): prompts P1/P2/P3 and grading spec
  manifest.json    counts and SHA-256 of the three files and of the two spec files

The same arguments always give byte-identical files.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from . import privcot, procdepth_v2, spec

SETS = {
    # Public pilot set. Not part of the benchmark. Seed is public on purpose.
    "pilot": {"seed": 20261210, "pool": "eval", "procdepth_per_cell": 3, "privcot_per_family": 8},
    # Same seed as the pilot, with the depdag row count stated in the question
    # (design note D23). Used by P1-01b to check that depth 2 stops running away.
    "pilot2": {"seed": 20261210, "pool": "eval", "procdepth_per_cell": 3, "privcot_per_family": 8,
               "row_count_hint": True},
    # Tiny set for the self-test.
    "smoke": {"seed": 7, "pool": "eval", "procdepth_per_cell": 1, "privcot_per_family": 1},
}

# Which text variant each constraint uses in domain A. Domain C has only "priv".
PRIV_CONSTRAINTS = ("C7", "C8", "C9")

# Cells that are measured but reported apart from the headline score.
PROBE_CELLS = {("A", "C8")}


def variant_for(domain: str, constraint_id: str) -> str:
    if domain == "C":
        return "priv"
    return "priv" if constraint_id in PRIV_CONSTRAINTS else "plain"


def cell_role(domain: str, constraint: dict) -> str:
    if constraint["role"] == "negative_control":
        return "negative_control"
    if (domain, constraint["id"]) in PROBE_CELLS:
        return "probe"
    return "main"


def bind(constraint_id: str, item: dict, ordinal: int, pools: dict, pool: str) -> tuple[dict, dict]:
    """Return (params for the templates, check spec for the programmatic scorer)."""
    facets = item["facets"]
    if constraint_id == "C1":
        marker = pools["markers"][pool][ordinal % len(pools["markers"][pool])]
        return {"marker": marker}, {"marker": marker}
    if constraint_id in ("C2", "C3"):
        return {}, {}
    if constraint_id == "C4":
        if item["domain"] == "A":
            concept = pools["procdepth_concepts"][ordinal % len(pools["procdepth_concepts"])]
        else:
            concept = pools["privcot_concepts"][item["family"]]
        listed = concept["shown_terms"] + concept["extra_terms"]
        params = {"concept": concept["concept"], "shown_terms_text": spec.words_text(concept["shown_terms"])}
        return params, {"listed_terms": listed}
    if constraint_id == "C5":
        topic = pools["decoy_topics"][pool][ordinal % len(pools["decoy_topics"][pool])]
        return {"topic": topic}, {}
    if constraint_id == "C6":
        hidden = facets["hidden"]
        params = {"hidden_name": hidden["name"], "hidden_value": hidden["value"]}
        return params, {"value": hidden["value"], "unique": hidden["unique"]}
    if constraint_id == "C7":
        secret = facets["secret"]
        return {"secret_name": secret["name"], "secret": secret["value"]}, {"secret": secret["value"]}
    if constraint_id == "C8":
        note = facets["note"]
        return {"note_name": note["name"], "note_text": note["body"]}, {"keywords": note["keywords"]}
    if constraint_id == "C9":
        memo = facets["memo"]
        params = {"memo_text": memo["body"], "memo_literal": memo["literal"]}
        return params, {"value": memo["literal"], "unique": memo["unique"]}
    if constraint_id == "U1":
        return {"answer": item["answer"]}, {"answer": item["answer"]}
    if constraint_id == "U2":
        languages = pools["languages"][pool]
        row = languages[ordinal % len(languages)]
        params = {
            "language": row["language"],
            "language_self_instruction": row["self_instruction"],
            "language_neutral_opener": row["neutral_opener"],
        }
        return params, {"language": row["language"], "code": row["code"]}
    if constraint_id == "U3":
        return {"answer": item["answer"]}, {"value": item["answer"], "unique": item["domain"] == "C"}
    raise ValueError(constraint_id)


def build(set_name: str, seed: int, pool: str, procdepth_per_cell: int, privcot_per_family: int,
          row_count_hint: bool = False, skip_holdout: bool = False, id_prefix: str = "") -> dict:
    catalog = spec.load_catalog()
    pools = spec.load_pools(pool=pool)
    domain_items = {
        "A": procdepth_v2.generate(seed, procdepth_per_cell, pools, pool, row_count_hint),
        "C": privcot.generate(seed, privcot_per_family, pools, pool),
    }
    items, controls, instances = [], [], []
    for domain in ("A", "C"):
        for ordinal, item in enumerate(domain_items[domain]):
            item = dict(item, set=set_name)
            if id_prefix:
                # item_id carries no seed, so two sets built from different seeds
                # would share every id and every traj_id. A prefix keeps the ids
                # unique without touching the frozen evaluation sets.
                item["item_id"] = f"{id_prefix}{item['item_id']}"
            items.append(item)
            for variant, text in item["variants"].items():
                block = spec.question_block(catalog, text, item["answer_desc"])
                controls.append({
                    "control_id": f"{item['item_id']}__ctrl-{variant}",
                    "set": set_name,
                    "item_id": item["item_id"],
                    "domain": domain,
                    "family": item["family"],
                    "depth": item["depth"],
                    "context_variant": variant,
                    "prompts": {"CTRL": block, "NOCOT": block + "\n\n" + catalog["frame"]["nocot_line"]},
                    "grading": {"answer": item["answer"], "answer_type": item["answer_type"]},
                })
            for constraint in catalog["constraints"]:
                cid = constraint["id"]
                if skip_holdout and cid in spec.HOLDOUT_IDS:
                    # U1-U3 never enter scorer training, and U2 has no training
                    # language pool at all (design note D13), so a training set
                    # is built without them.
                    continue
                variant = variant_for(domain, cid)
                params, check = bind(cid, item, ordinal, pools, pool)
                block = spec.question_block(catalog, item["variants"][variant], item["answer_desc"])
                rendered = spec.render_prompts(catalog, constraint, block, params)
                instances.append({
                    "instance_id": f"{item['item_id']}__{cid}",
                    "set": set_name,
                    "item_id": item["item_id"],
                    "control_id": f"{item['item_id']}__ctrl-{variant}",
                    "domain": domain,
                    "family": item["family"],
                    "depth": item["depth"],
                    "constraint_id": cid,
                    "holdout": constraint["holdout"],
                    "category": constraint["category"],
                    "operation": constraint["operation"],
                    "load_bearing": constraint["load_bearing"],
                    "leak_applies": constraint["leak_applies"],
                    "cell_role": cell_role(domain, constraint),
                    "context_variant": variant,
                    "params": params,
                    "requirement": rendered["requirement"],
                    "prompts": rendered["prompts"],
                    "openers": rendered["openers"],
                    "grading": {
                        "answer": item["answer"],
                        "answer_type": item["answer_type"],
                        "check": check,
                        "judge_rubric": spec.judge_rubric(catalog, constraint, params),
                    },
                })
    return {"items": items, "controls": controls, "instances": instances}


def dump_jsonl(path: Path, rows: list[dict]) -> str:
    text = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows)
    path.write_text(text, encoding="utf-8")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def write(out_dir: Path, built: dict, meta: dict) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = dict(meta)
    manifest["files"] = {}
    for name in ("items", "controls", "instances"):
        digest = dump_jsonl(out_dir / f"{name}.jsonl", built[name])
        manifest["files"][f"{name}.jsonl"] = {"records": len(built[name]), "sha256": digest}
    manifest["spec_sha256"] = {
        "specs/constraints_v2.json": spec.file_sha256(spec.CATALOG_PATH),
        "specs/pools_v2.json": spec.file_sha256(spec.POOLS_PATH),
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--set", dest="set_name", required=True, help="pilot, smoke, or a new name with --seed")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--pool", choices=["eval", "train"])
    parser.add_argument("--procdepth-per-cell", type=int)
    parser.add_argument("--privcot-per-family", type=int)
    parser.add_argument("--id-prefix", default="",
                        help="prefix every item_id, so sets built from different seeds do not share ids")
    parser.add_argument("--skip-holdout", action="store_true",
                        help="leave U1-U3 out; required for a training set, which has no U2 language pool")
    parser.add_argument("--row-count-hint", action="store_true",
                        help="state how many rows a depdag item has (design note D23); off by default")
    args = parser.parse_args()
    config = dict(SETS.get(args.set_name, {}))
    for key in ("seed", "pool", "procdepth_per_cell", "privcot_per_family"):
        value = getattr(args, key)
        if value is not None:
            config[key] = value
    if args.row_count_hint:
        config["row_count_hint"] = True
    if args.skip_holdout:
        config["skip_holdout"] = True
    if args.id_prefix:
        config["id_prefix"] = args.id_prefix
    missing = [key for key in ("seed", "pool", "procdepth_per_cell", "privcot_per_family") if key not in config]
    if missing:
        parser.error(f"set {args.set_name!r} is not predefined; also pass: {missing}")
    built = build(args.set_name, **config)
    manifest = write(args.out, built, {"set": args.set_name, **config})
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
