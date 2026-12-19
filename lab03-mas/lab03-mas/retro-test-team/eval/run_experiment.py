"""Execute five requests in both modes; produce blind packet, separate hidden mapping."""
import argparse
import asyncio
import csv
import json
import os
import random
from pathlib import Path

from app.agent import build_workflow, cloud_model
from app.baseline import build_solo_agent
from app.nodes import format_issues, render_report
from run_cli import run_once, write_result

HERE = Path(__file__).parent


def metrics(item, system, result):
    state = result["state"]
    suite = state.get("result") or {}
    return {
        "id": item["id"], "system": system, "mode": result["mode"],
        "cases": len(suite.get("cases", [])),
        "categories": len({c["category"] for c in suite.get("cases", [])}),
        "format_issues": len(format_issues(suite)),
        "drafts": state.get("drafts", 1), "stop_reason": state.get("stop_reason", "single_call"),
        "model_events": sum(result["calls"].values()),
        "fixture_calls": len(result["fixture_calls"]) if "fixture_calls" in result else None,
        "tokens": sum(result["tokens"].values()) if result["tokens"] is not None else None,
        "seconds": result["seconds"],
        "quality_0_2": None,
    }


async def experiment(out: Path, scripted: bool):
    requests = json.loads((HERE / "requests.json").read_text(encoding="utf-8"))
    rows, packet = [], []
    for item in requests:
        for system, builder in (("team", build_workflow), ("solo", build_solo_agent)):
            if scripted:
                from tests.fixtures import happy_model, revision_model

                from .fixtures import FIXTURES
                model = (revision_model() if system == "team" and item["id"] == "R1"
                         else happy_model(FIXTURES[item["id"]]))
            else:
                model = cloud_model()
            result = await run_once(builder(model), item["request"], model,
                                    "scripted" if scripted else "cloud")
            write_result(result, out / "traces", f'{item["id"]}_{system}')
            row = metrics(item, system, result)
            rows.append(row)
            suite = result["state"].get("result") or {}
            # Only the shared output, not role labels or reviewer notes, is shown to grader.
            report = render_report({"result": suite}).split("\n## Рішення")[0]
            packet.append((row, item["request"], item["checkpoints"], report))
            if not scripted:
                await asyncio.sleep(2)
    out.mkdir(parents=True, exist_ok=True)
    random.Random(20261219).shuffle(packet)
    mapping, blind = {}, []
    for i, (row, request, checks, report) in enumerate(packet, 1):
        blind_id = f"B{i:02d}"
        mapping[blind_id] = {"id": row["id"], "system": row["system"]}
        blind.append({"blind_id": blind_id, "request": request,
                      "checkpoints": checks, "report": report})
    (out / "blind_packet.json").write_text(json.dumps(blind, ensure_ascii=False, indent=2),
                                            encoding="utf-8")
    (out / "blind_mapping.json").write_text(json.dumps(mapping, ensure_ascii=False, indent=2),
                                             encoding="utf-8")
    (out / "blind_scores_template.csv").write_text(
        "blind_id,quality_0_2,comment\n" + "".join(f"B{i:02d},,\n" for i in range(1, 11)),
        encoding="utf-8")
    with (out / "results.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    (out / "results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2),
                                      encoding="utf-8")
    for row in rows:
        print(row)
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scripted", action="store_true")
    parser.add_argument("--out", type=Path, default=Path("runs/experiment"))
    args = parser.parse_args()
    if not args.scripted and not os.getenv("GEMINI_API_KEY"):
        parser.error("Set GEMINI_API_KEY locally first")
    asyncio.run(experiment(args.out, args.scripted))


if __name__ == "__main__":
    main()
