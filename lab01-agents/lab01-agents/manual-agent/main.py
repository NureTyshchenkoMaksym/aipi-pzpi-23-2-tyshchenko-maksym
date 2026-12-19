import argparse
import json
import time
import uuid
from pathlib import Path

from agent.errors import ModelError
from agent.loop import run_agent
from agent.reasoning import GeminiPolicy, one_shot_answer
from agent.scripted import ScriptedPolicy, action


def main():
    p = argparse.ArgumentParser()
    p.add_argument("goal")
    p.add_argument("--mode", choices=["agent", "oneshot", "offline"], default="agent")
    p.add_argument("--trace", default=None)
    p.add_argument("--max-steps", type=int, choices=range(1, 11), default=6)
    p.add_argument("--methods", nargs="*", default=["get", "post"])
    opts = p.parse_args()
    path = opts.trace or f"traces/{opts.mode}-{uuid.uuid4().hex[:10]}.json"
    try:
        if opts.mode == "oneshot":
            start = time.perf_counter()
            ans = one_shot_answer(opts.goal)
            result = {
                "model_kind": "gemini",
                "answer": ans,
                "llm_calls": 1,
                "actions": 0,
                "elapsed_s": round(time.perf_counter() - start, 6),
            }
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            Path(path).write_text(
                json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        else:
            if opts.mode == "offline":
                policy = ScriptedPolicy(
                    [action("lookup_http_method", name=m) for m in opts.methods]
                    + ["answer_from_observations"]
                )
            else:
                policy = GeminiPolicy()
            result = run_agent(
                opts.goal,
                policy,
                max_steps=opts.max_steps,
                trace_path=path,
                model_kind="scripted" if opts.mode == "offline" else "gemini",
            )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except ModelError as exc:
        print(exc)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
