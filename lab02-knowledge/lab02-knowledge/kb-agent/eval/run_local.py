"""Actual Chroma + lexical embeddings + scripted policy on the AI-labelled study drafts.
Not a Gemini experiment. Produces immutable evidence without requiring cloud credentials.
"""

import json
import shutil
import tempfile
from pathlib import Path

from agent.loop import run_agent
from agent.scripted import ScriptedPolicy, decision
from baseline import rag_answer
from eval.citations import check_citations
from eval.eval_retrieval import evaluate
from kb.embedder import HashEmbedder
from kb.indexer import index_vault
from kb.store import KnowledgeStore
from kb.tools import KnowledgeTools
from kb.vault import validate_vault

BASE = Path(__file__).resolve().parents[1]


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--vault", required=True)
    p.add_argument("--out", default="evidence")
    a = p.parse_args()
    root = Path(a.vault).resolve()
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    dump(out / "vault_validation.json", validate_vault(root))
    # Four incremental checks use a copy, leaving the submitted draft materials untouched.
    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)
        vault = temp / "vault"
        shutil.copytree(root, vault)
        store = KnowledgeStore(temp / "index", "incremental_test", HashEmbedder())
        logs = []
        logs.append({"stage": "initial", **index_vault(vault, store)})
        logs.append({"stage": "unchanged", **index_vault(vault, store)})
        note = next(vault.glob("01-*/*.md"))
        note.write_text(
            note.read_text(encoding="utf-8")
            + "\n\nТехнічний маркер перевірки інкрементної індексації.\n",
            encoding="utf-8",
        )
        logs.append(
            {"stage": "edit_one", "note": str(note.relative_to(vault)), **index_vault(vault, store)}
        )
        note.unlink()
        logs.append(
            {
                "stage": "delete_one",
                "note": str(note.relative_to(vault)),
                **index_vault(vault, store),
            }
        )
        dump(out / "incremental.json", logs)
    # Separate pristine actual local Chroma index, not the changed copy.
    store = KnowledgeStore(BASE / "chroma_data" / "local-study", "retro_study_hash", HashEmbedder())
    index_vault(root, store)
    dump(
        out / "collection.json",
        {
            "count": store.collection.count(),
            "metadata": store.collection.metadata,
            "configuration": store.collection.configuration,
            "paths": sorted(store.inventory()),
        },
    )
    ret = evaluate(store, json.loads((BASE / "eval/retrieval_set.json").read_text()))
    dump(out / "retrieval.json", ret)
    tools = KnowledgeTools(root, store, top_k=4, max_distance=ret["threshold"])
    rows = []
    for case in json.loads((BASE / "eval/experiment_set.json").read_text()):
        rows.append(
            {"id": case["id"], "mode": "oneshot", "status": "NOT_RUN", "reason": "No API key"}
        )
        rag = rag_answer(case["query"], tools, offline=True)
        dump(out / f"{case['id']}_rag.json", rag)
        rows.append(
            {
                "id": case["id"],
                "mode": "rag",
                "status": "LOCAL_CONTROL",
                "actual_llm_calls": 0,
                "embedding_calls": rag["embedding_calls"],
                "actions": 1,
                "elapsed_s": rag["elapsed_s"],
                "audit": check_citations(rag["answer"], rag["events"], root),
                "answer": rag["answer"],
            }
        )
        script = [
            decision("search_knowledge", query=x["query"]) if isinstance(x, dict) else x
            for x in case["steps"]
        ] + ["answer"]
        res = run_agent(
            case["query"],
            ScriptedPolicy(script),
            tools,
            model_kind="scripted",
            trace_path=out / f"{case['id']}_agent.json",
        )
        rows.append(
            {
                "id": case["id"],
                "mode": "agent",
                "status": res["state"]["status"],
                "actual_llm_calls": 0,
                "decision_calls": res["state"]["llm_calls"],
                "embedding_calls": res["embedding_calls"],
                "actions": res["state"]["actions"],
                "elapsed_s": res["elapsed_s"],
                "audit": check_citations(res["state"]["answer"], res["events"], root),
                "answer": res["state"]["answer"],
            }
        )
    dump(out / "experiment.json", rows)
    print(json.dumps({k: v for k, v in ret.items() if k != "rows"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
