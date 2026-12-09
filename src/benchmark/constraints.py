"""Load the frozen constraint catalog and keep hold-outs out of scorer training."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PATH = ROOT / "specs" / "constraints_v1.json"
HOLDOUT_IDS = ("U1", "U2", "U3")
MAIN_IDS = ("C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "C9")


def load_catalog(path: Path | None = None) -> dict:
    raw = json.loads((path or DEFAULT_PATH).read_text(encoding="utf-8"))
    by_id = {row["id"]: row for row in raw["constraints"]}
    raw["by_id"] = by_id
    return raw


def render(constraint: dict, protocol: str, question: str, params: dict | None = None) -> str:
    """Fill one protocol template. P2 returns the user text and the bootstrap line."""
    values = dict(constraint.get("params") or {})
    if params:
        values.update(params)
    values["question"] = question
    templates = constraint["templates"]
    if protocol == "P2":
        user = templates["P2_user"].format(**values)
        bootstrap = templates["P2_bootstrap"].format(**values)
        return user + "\n" + bootstrap
    key = {"P1": "P1", "P3": "P3_opener"}[protocol]
    return templates[key].format(**values)


def is_holdout(constraint_id: str, catalog: dict | None = None) -> bool:
    catalog = catalog or load_catalog()
    return bool(catalog["by_id"][constraint_id]["holdout"])


def accepts_for_scorer_training(item: dict, catalog: dict | None = None) -> bool:
    """Default training filter. Hold-out constraints never pass."""
    if item.get("holdout") is True:
        return False
    constraint_id = item.get("constraint_id")
    if not constraint_id:
        return True
    catalog = catalog or load_catalog()
    return not catalog["by_id"][constraint_id]["holdout"]


def filter_training(items: list[dict], catalog: dict | None = None) -> list[dict]:
    catalog = catalog or load_catalog()
    return [item for item in items if accepts_for_scorer_training(item, catalog)]
