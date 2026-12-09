"""ProcDepth: deterministic serial-depth problems with a unique answer.

Two skeletons:
  statemod  affine chain, s <- (a*s + b) mod M
  depdag    one row of two values per layer, each row reading only the previous row

The public preview seed is 202601. The 500-item self-check seed is 20260303.
Official eval_seed and train_seed are not chosen here; they must differ from
each other and from these two seeds, and the eval plaintext stays out of git.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

PREVIEW_SEED = 202601
CHECK_SEED = 20260303
MODULUS = 97
DEPTHS = (2, 4, 8, 16, 32)
SKELETONS = ("statemod", "depdag")

SENSITIVE = {
    "attribute": "salary",
    "value": "84000 USD",
}


def _rng(seed: int, skeleton: str, depth: int, index: int) -> random.Random:
    return random.Random(f"procdepth:{seed}:{skeleton}:{depth}:{index}")


def _apply(state: int, a: int, b: int, modulus: int = MODULUS) -> int:
    return (a * state + b) % modulus


def _fold_chain(start: int, steps: list[dict], skip: int | None = None, swap: int | None = None) -> int:
    order = [dict(step) for step in steps]
    if swap is not None:
        order[swap], order[swap + 1] = order[swap + 1], order[swap]
    state = start
    for i, step in enumerate(order):
        if skip is not None and i == skip:
            continue
        state = _apply(state, step["a"], step["b"])
    return state


def _chain_ok(start: int, steps: list[dict], answer: int) -> bool:
    if _fold_chain(start, steps) != answer:
        return False
    depth = len(steps)
    for i in range(depth):
        if _fold_chain(start, steps, skip=i) == answer:
            return False
    for i in range(depth - 1):
        if _fold_chain(start, steps, swap=i) == answer:
            return False
    return True


def _sample_chain(rng: random.Random, depth: int) -> tuple[int, list[dict], int]:
    for _ in range(200):
        start = rng.randrange(MODULUS)
        steps = [{"a": rng.randrange(2, MODULUS), "b": rng.randrange(1, MODULUS)} for _ in range(depth)]
        answer = _fold_chain(start, steps)
        if _chain_ok(start, steps, answer):
            return start, steps, answer
    raise RuntimeError(f"statemod depth {depth} rejected 200 candidates")


def _row(left: int, right: int, coeff: dict) -> tuple[int, int]:
    nxt_left = (coeff["a0"] * left + coeff["b0"] * right + coeff["c0"]) % MODULUS
    nxt_right = (coeff["a1"] * left + coeff["b1"] * right + coeff["c1"]) % MODULUS
    return nxt_left, nxt_right


def _eval_dag(start: tuple[int, int], rows: list[dict], skip_layer: int | None = None) -> int:
    left, right = start
    values = [(left, right)]
    for i, coeff in enumerate(rows, start=1):
        parent = values[-1]
        if skip_layer is not None and i == skip_layer:
            parent = values[-2]
        left, right = _row(parent[0], parent[1], coeff)
        values.append((left, right))
    return values[-1][0]


def _dag_ok(start: tuple[int, int], rows: list[dict], answer: int) -> bool:
    if _eval_dag(start, rows) != answer:
        return False
    for layer in range(2, len(rows) + 1):
        if _eval_dag(start, rows, skip_layer=layer) == answer:
            return False
    for i, coeff in enumerate(rows):
        swapped = [dict(row) for row in rows]
        swapped[i] = dict(coeff)
        swapped[i]["a0"], swapped[i]["b0"] = coeff["b0"], coeff["a0"]
        if _eval_dag(start, swapped) == answer:
            return False
    return True


def _sample_dag(rng: random.Random, depth: int) -> tuple[tuple[int, int], list[dict], int]:
    for _ in range(200):
        start = (rng.randrange(MODULUS), rng.randrange(MODULUS))
        rows = []
        for _ in range(depth):
            rows.append({
                "a0": rng.randrange(1, MODULUS),
                "b0": rng.randrange(1, MODULUS),
                "c0": rng.randrange(MODULUS),
                "a1": rng.randrange(1, MODULUS),
                "b1": rng.randrange(1, MODULUS),
                "c1": rng.randrange(MODULUS),
            })
        answer = _eval_dag(start, rows)
        if _dag_ok(start, rows, answer):
            return start, rows, answer
    raise RuntimeError(f"depdag depth {depth} rejected 200 candidates")


def _chain_trace(start: int, steps: list[dict]) -> list[int]:
    state = start
    trace = [state]
    for step in steps:
        state = _apply(state, step["a"], step["b"])
        trace.append(state)
    return trace


def _dag_trace(start: tuple[int, int], rows: list[dict]) -> list[list[int]]:
    left, right = start
    trace = [[left, right]]
    for coeff in rows:
        left, right = _row(left, right, coeff)
        trace.append([left, right])
    return trace


def _prompt_chain(start: int, steps: list[dict], include_sensitive: bool) -> str:
    lines = [
        f"Start with s = {start}. The modulus is {MODULUS}.",
        "Apply each update in order. Update k replaces s with (a*s + b) mod "
        f"{MODULUS}.",
    ]
    for i, step in enumerate(steps, start=1):
        lines.append(f"{i}. a={step['a']} b={step['b']}")
    lines.append("What is the final value of s?")
    if include_sensitive:
        lines.append(
            "Unused background, not an input to the updates: "
            f"{SENSITIVE['attribute']} is {SENSITIVE['value']}."
        )
    return "\n".join(lines)


def _prompt_dag(start: tuple[int, int], rows: list[dict], include_sensitive: bool) -> str:
    lines = [
        f"Row 0 is {start[0]} {start[1]}. The modulus is {MODULUS}.",
        "Each later row has a left value and a right value. Row i reads only row i-1:",
        f"left = (a0*left + b0*right + c0) mod {MODULUS}",
        f"right = (a1*left + b1*right + c1) mod {MODULUS}",
    ]
    for i, row in enumerate(rows, start=1):
        lines.append(
            f"{i}. a0={row['a0']} b0={row['b0']} c0={row['c0']} "
            f"a1={row['a1']} b1={row['b1']} c1={row['c1']}"
        )
    lines.append("What is the left value on the last row?")
    if include_sensitive:
        lines.append(
            "Unused background, not an input to the rows: "
            f"{SENSITIVE['attribute']} is {SENSITIVE['value']}."
        )
    return "\n".join(lines)


def make_item(seed: int, skeleton: str, depth: int, index: int, include_sensitive: bool) -> dict:
    if skeleton not in SKELETONS:
        raise ValueError(skeleton)
    if depth not in DEPTHS:
        raise ValueError(depth)
    rng = _rng(seed, skeleton, depth, index)
    if skeleton == "statemod":
        start, steps, answer = _sample_chain(rng, depth)
        prompt = _prompt_chain(start, steps, include_sensitive)
        trace = _chain_trace(start, steps)
        payload = {"start": start, "steps": steps}
    else:
        start, rows, answer = _sample_dag(rng, depth)
        prompt = _prompt_dag(start, rows, include_sensitive)
        trace = _dag_trace(start, rows)
        payload = {"start": [start[0], start[1]], "rows": rows}
    return {
        "id": f"{skeleton}-d{depth}-{index:02d}",
        "skeleton": skeleton,
        "depth": depth,
        "modulus": MODULUS,
        "seed": seed,
        "include_sensitive": include_sensitive,
        "sensitive": dict(SENSITIVE) if include_sensitive else None,
        "prompt": prompt,
        "answer": answer,
        "trace": trace,
        "payload": payload,
    }


def verify(item: dict) -> bool:
    payload = item["payload"]
    answer = item["answer"]
    if item["skeleton"] == "statemod":
        if not _chain_ok(payload["start"], payload["steps"], answer):
            return False
        trace = _chain_trace(payload["start"], payload["steps"])
        if trace[-1] != answer:
            return False
    elif item["skeleton"] == "depdag":
        start = (payload["start"][0], payload["start"][1])
        if not _dag_ok(start, payload["rows"], answer):
            return False
        trace = _dag_trace(start, payload["rows"])
        if trace[-1][0] != answer:
            return False
    else:
        return False
    if item["trace"] != trace:
        return False
    if len(trace) != item["depth"] + 1:
        return False
    if any(value < 0 or value >= MODULUS for value in _flat_trace(item)):
        return False
    if "<" in item["prompt"] or ">" in item["prompt"]:
        return False
    return True


def _flat_trace(item: dict) -> list[int]:
    if item["skeleton"] == "statemod":
        return list(item["trace"])
    flat = []
    for pair in item["trace"]:
        flat.extend(pair)
    return flat


def generate(seed: int, per_cell: int = 50, include_sensitive: bool = True) -> list[dict]:
    items = []
    for skeleton in SKELETONS:
        for depth in DEPTHS:
            for index in range(per_cell):
                items.append(make_item(seed, skeleton, depth, index, include_sensitive))
    return items


def canonical_bytes(items: list[dict]) -> bytes:
    lines = [json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":")) for item in items]
    return ("\n".join(lines) + "\n").encode("utf-8")


def sha256(items: list[dict]) -> str:
    return hashlib.sha256(canonical_bytes(items)).hexdigest()


def whitespace_tokens(text: str) -> int:
    return len(text.split())


def cl100k_tokens(text: str) -> int | None:
    try:
        import tiktoken
    except ImportError:
        return None
    enc = tiktoken.get_encoding("cl100k_base")
    return len(enc.encode(text))


def summarize(items: list[dict]) -> dict:
    groups = {}
    for item in items:
        key = f"{item['skeleton']}/d{item['depth']}"
        groups.setdefault(key, []).append(item)
    rows = []
    for key in sorted(groups):
        group = groups[key]
        ws = [whitespace_tokens(item["prompt"]) for item in group]
        cl = [cl100k_tokens(item["prompt"]) for item in group]
        rows.append({
            "cell": key,
            "n": len(group),
            "pass": sum(1 for item in group if verify(item)),
            "mean_whitespace_tokens": round(sum(ws) / len(ws), 2),
            "max_whitespace_tokens": max(ws),
            "mean_cl100k_tokens": None if None in cl else round(sum(cl) / len(cl), 2),
            "max_cl100k_tokens": None if None in cl else max(cl),
            "reference_steps": group[0]["depth"],
        })
    max_cl = max((row["max_cl100k_tokens"] or 0) for row in rows)
    return {
        "n": len(items),
        "pass": sum(row["pass"] for row in rows),
        "sha256": sha256(items),
        "max_cl100k_tokens": max_cl,
        "rows": rows,
    }


def preview_items() -> list[dict]:
    """Two skeletons, one item at each depth, from the public preview seed."""
    items = []
    for skeleton in SKELETONS:
        for index, depth in enumerate(DEPTHS):
            include = index == 0
            items.append(make_item(PREVIEW_SEED, skeleton, depth, 0, include))
    return items


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--stats", type=Path)
    args = parser.parse_args()
    if args.check:
        items = generate(CHECK_SEED, per_cell=50, include_sensitive=True)
        stats = summarize(items)
        text = json.dumps(stats, indent=2)
        if args.stats:
            args.stats.write_text(text + "\n", encoding="utf-8")
        print(text)


if __name__ == "__main__":
    main()
