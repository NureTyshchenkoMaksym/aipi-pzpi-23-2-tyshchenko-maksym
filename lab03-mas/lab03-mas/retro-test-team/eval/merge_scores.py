"""Join independent manual annotations to hidden mapping after grading."""
import argparse
import csv
import json
from pathlib import Path


def merge(folder: Path, scores: Path):
    mapping = json.loads((folder / "blind_mapping.json").read_text(encoding="utf-8"))
    rows = json.loads((folder / "results.json").read_text(encoding="utf-8"))
    with scores.open(encoding="utf-8", newline="") as f:
        annotations = list(csv.DictReader(f))
    assert len(annotations) == len(mapping)
    assert {a["blind_id"] for a in annotations} == set(mapping)
    lookup = {}
    for a in annotations:
        score = int(a["quality_0_2"])
        assert 0 <= score <= 2 and a["comment"].strip()
        key = mapping[a["blind_id"]]
        lookup[(key["id"], key["system"])] = (score, a["comment"])
    for row in rows:
        row["quality_0_2"], row["quality_comment"] = lookup[(row["id"], row["system"])]
    (folder / "scored.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2),
                                       encoding="utf-8")
    with (folder / "scored.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("scores", type=Path)
    a = p.parse_args()
    merge(a.folder, a.scores)
