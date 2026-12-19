"""Evaluate ranked fragment retrieval; calibrate threshold from actual distances."""

import argparse
import itertools
import json
from pathlib import Path

from kb.config import Config
from kb.runtime import build_store


def evaluate(store, items, top_k=4):
    rows = []
    for item in items:
        hits = store.raw_search(item["query"], top_k)
        expected = set(item["expected"])
        rank = next((i for i, hit in enumerate(hits, 1) if hit["path"] in expected), None)
        correct_distance = min(
            (hit["distance"] for hit in hits if hit["path"] in expected), default=None
        )
        rows.append(
            {
                **item,
                "rank": rank,
                "correct_distance": correct_distance,
                "best_distance": hits[0]["distance"] if hits else None,
                "results": hits,
            }
        )
    positives = [r for r in rows if r["expected"]]
    negatives = [r for r in rows if not r["expected"]]
    # Threshold candidates: observed boundaries and midpoints.
    values = sorted(
        {v for r in rows for v in [r["correct_distance"], r["best_distance"]] if v is not None}
    )
    candidates = [0.0, *values, *[(a + b) / 2 for a, b in itertools.pairwise(values)], 2.0]

    def counts(t):
        missed = sum(r["correct_distance"] is None or r["correct_distance"] > t for r in positives)
        false = sum(r["best_distance"] is not None and r["best_distance"] <= t for r in negatives)
        return missed, false

    upper = min(
        (r["best_distance"] for r in negatives if r["best_distance"] is not None), default=None
    )
    lower = max(
        (r["correct_distance"] for r in positives if r["correct_distance"] is not None),
        default=None,
    )
    gap = (
        lower is not None
        and upper is not None
        and lower < upper
        and all(r["rank"] for r in positives)
    )
    t = (
        (lower + upper) / 2
        if gap
        else min(candidates, key=lambda v: (sum(counts(v)), counts(v)[1], v))
    )
    missed, false = counts(t)
    return {
        "model": store.embedder.model,
        "dimension": store.embedder.dim,
        "top_k": top_k,
        "in_base": len(positives),
        "out_of_base": len(negatives),
        "hit_at_4": sum(r["rank"] is not None for r in positives) / len(positives),
        "mrr": sum(1 / r["rank"] if r["rank"] else 0 for r in positives) / len(positives),
        "correct_distance_max": lower,
        "outside_best_min": upper,
        "separable": gap,
        "threshold": t,
        "missed_at_threshold": missed,
        "false_accepts": false,
        "rows": rows,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--set", default="eval/retrieval_set.json")
    p.add_argument("--output", default="traces/retrieval.json")
    a = p.parse_args()
    c = Config.from_env()
    result = evaluate(build_store(c), json.loads(Path(a.set).read_text()), c.top_k)
    output = Path(a.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print(
        json.dumps({k: v for k, v in result.items() if k != "rows"}, ensure_ascii=False, indent=2)
    )


if __name__ == "__main__":
    main()
