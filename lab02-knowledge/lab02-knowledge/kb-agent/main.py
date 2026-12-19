import argparse
import json
from pathlib import Path

from agent.loop import run_agent
from agent.reasoning import GeminiPolicy
from baseline import oneshot, rag_answer
from kb.config import Config
from kb.runtime import build_store
from kb.tools import KnowledgeTools


def main():
    p = argparse.ArgumentParser()
    p.add_argument("goal")
    p.add_argument("--mode", choices=["oneshot", "rag", "agent"], default="agent")
    p.add_argument("--trace", default="traces/last.json")
    a = p.parse_args()
    c = Config.from_env()
    if a.mode == "oneshot":
        result = oneshot(a.goal)
    else:
        store = build_store(c)
        tools = KnowledgeTools(c.vault, store, c.top_k, c.max_distance)
        result = (
            rag_answer(a.goal, tools)
            if a.mode == "rag"
            else run_agent(a.goal, GeminiPolicy(), tools)
        )
    path = Path(a.trace)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
