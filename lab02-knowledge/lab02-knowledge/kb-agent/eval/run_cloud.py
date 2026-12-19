"""Run all fifteen experiment combinations with real Gemini configured locally."""

import json
from pathlib import Path

from agent.loop import run_agent
from agent.reasoning import GeminiPolicy
from baseline import oneshot, rag_answer
from eval.citations import check_citations
from kb.config import Config
from kb.runtime import build_store
from kb.tools import KnowledgeTools


def main():
    c = Config.from_env()
    tools = KnowledgeTools(c.vault, build_store(c), c.top_k, c.max_distance)
    out = Path("traces/cloud")
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for case in json.loads(Path("eval/experiment_set.json").read_text()):
        for mode in ("oneshot", "rag", "agent"):
            try:
                r = (
                    oneshot(case["query"])
                    if mode == "oneshot"
                    else (
                        rag_answer(case["query"], tools)
                        if mode == "rag"
                        else run_agent(case["query"], GeminiPolicy(), tools)
                    )
                )
                ans = r.get("state", {}).get("answer", r.get("answer", ""))
                row = {
                    "id": case["id"],
                    "mode": mode,
                    "status": r.get("state", {}).get("status", "FINISHED"),
                    "actual_llm_calls": r["actual_llm_calls"],
                    "embedding_calls": r["embedding_calls"],
                    "elapsed_s": r["elapsed_s"],
                    "answer": ans,
                    "audit": check_citations(ans, r["events"], c.vault),
                }
                (out / f"{case['id']}_{mode}.json").write_text(
                    json.dumps(r, ensure_ascii=False, indent=2)
                )
            except Exception as e:  # noqa: BLE001 - record an experiment failure without exposing secrets
                row = {"id": case["id"], "mode": mode, "status": "ERROR", "error": type(e).__name__}
            rows.append(row)
    (out / "results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
