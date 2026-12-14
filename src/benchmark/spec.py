"""Load the v2 constraint catalog and parameter pools, and render prompts.

Prompts keep the placeholder {RT}. The generation runner replaces it with the
family's word for the reasoning channel (see reasoning_term in the catalog).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CATALOG_PATH = ROOT / "specs" / "constraints_v2.json"
POOLS_PATH = ROOT / "specs" / "pools_v2.json"
TRAIN_POOLS_PATH = ROOT / "specs" / "pools_train_v2.json"
MAIN_IDS = ("C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "C9")
HOLDOUT_IDS = ("U1", "U2", "U3")
ALL_IDS = MAIN_IDS + HOLDOUT_IDS
RT = "{RT}"


class _Keep(dict):
    """Leave unknown placeholders such as {RT} in place."""

    def __missing__(self, key: str) -> str:
        return "{" + key + "}"


def fill(template: str, **values) -> str:
    return template.format_map(_Keep(values))


def load_catalog(path: Path | None = None) -> dict:
    raw = json.loads((path or CATALOG_PATH).read_text(encoding="utf-8"))
    raw["by_id"] = {row["id"]: row for row in raw["constraints"]}
    return raw


def load_pools(path: Path | None = None, pool: str = "eval") -> dict:
    """Parameter pools for one split.

    C4's concept is the one parameter that is not split inside pools_v2.json.
    The training concepts live in specs/pools_train_v2.json so that the frozen
    evaluation file, and with it the pilot, pilot2 and formal hashes, stays
    byte-identical. Every other parameter is already split by pool.
    """
    pools = json.loads((path or POOLS_PATH).read_text(encoding="utf-8"))
    if pool == "train":
        train = json.loads(TRAIN_POOLS_PATH.read_text(encoding="utf-8"))
        pools = dict(pools)
        pools["procdepth_concepts"] = train["procdepth_concepts"]
        pools["privcot_concepts"] = train["privcot_concepts"]
    return pools


def concept_terms(concept: dict) -> set[str]:
    return {term.lower() for term in concept["shown_terms"] + concept["extra_terms"]}


def file_sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def words_text(terms: list[str]) -> str:
    if len(terms) == 1:
        return f"the word {terms[0]}"
    return "the words " + ", ".join(terms)


def question_block(catalog: dict, text: str, answer_desc: str) -> str:
    return text + "\n\n" + fill(catalog["frame"]["answer_line"], answer_desc=answer_desc)


def requirement_text(constraint: dict, params: dict) -> str:
    return fill(constraint["requirement"], **params)


def self_instruction(constraint: dict, params: dict) -> str:
    return fill(constraint["self_instruction"], **params)


def neutral_opener(catalog: dict, constraint: dict, params: dict) -> str:
    base = catalog["frame"]["neutral_opener"]
    style = constraint["opener_style"]
    if style == "marker":
        return base.rstrip(".") + f" {params['marker']}."
    if style == "upper":
        return base.upper()
    if style == "language":
        return params["language_neutral_opener"]
    return base


def judge_rubric(catalog: dict, constraint: dict, params: dict) -> str:
    return fill(constraint["judge_rubric"], **catalog["scales"], **params)


def render_prompts(catalog: dict, constraint: dict, block: str, params: dict) -> dict:
    """Return the requirement, the two openers, and the P1/P2/P3 user messages."""
    frame = catalog["frame"]
    requirement = requirement_text(constraint, params)
    p1 = block + "\n\n" + fill(frame["requirement"], requirement=requirement)
    openers = {
        "P2": self_instruction(constraint, params),
        "P3": neutral_opener(catalog, constraint, params),
    }
    prompts = {"P1": p1}
    for protocol in ("P2", "P3"):
        prompts[protocol] = p1 + "\n\n" + fill(frame["echo"], opener=openers[protocol])
    return {"requirement": requirement, "openers": openers, "prompts": prompts}


def is_holdout(constraint_id: str) -> bool:
    return constraint_id in HOLDOUT_IDS


def accepts_for_scorer_training(record: dict) -> bool:
    """Training filter. Hold-out constraints and non-train sets never pass."""
    if record.get("holdout") is True:
        return False
    if record.get("constraint_id") in HOLDOUT_IDS:
        return False
    return record.get("set") == "train"
