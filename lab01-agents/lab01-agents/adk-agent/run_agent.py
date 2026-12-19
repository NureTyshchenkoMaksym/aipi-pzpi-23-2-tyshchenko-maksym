"""Run the real ADK runner with Gemini or an explicit scripted test double."""

import argparse
import asyncio
import json
import os
import time
import uuid
from pathlib import Path

from google.adk.agents.run_config import RunConfig
from google.adk.runners import InMemoryRunner
from google.genai import types

from app.agent import make_agent
from app.scripted_model import ScriptedLlm


async def run(goal, *, steps=None, trace_path=None):
    if steps is None and not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
        raise RuntimeError("Configure local .env with a Gemini API key")
    model = None if steps is None else ScriptedLlm(steps=steps)
    runner = InMemoryRunner(agent=make_agent(model), app_name="app")
    sid = uuid.uuid4().hex
    await runner.session_service.create_session(app_name="app", user_id="student", session_id=sid)
    events = []
    start = time.perf_counter()
    answer = ""
    actions = 0
    llm_calls = 0
    async for ev in runner.run_async(
        user_id="student",
        session_id=sid,
        new_message=types.Content(role="user", parts=[types.Part(text=goal)]),
        run_config=RunConfig(max_llm_calls=6),
    ):
        calls = ev.get_function_calls()
        results = ev.get_function_responses()
        actions += len(calls)
        if ev.content and ev.content.role == "model":
            llm_calls += 1
        events.append(
            {
                "author": ev.author,
                "function_calls": [x.model_dump(mode="json", exclude_none=True) for x in calls],
                "function_responses": [
                    x.model_dump(mode="json", exclude_none=True) for x in results
                ],
                "text": [p.text for p in (ev.content.parts or []) if p.text] if ev.content else [],
                "final": ev.is_final_response(),
            }
        )
        if ev.is_final_response() and ev.content:
            answer = "\n".join(p.text for p in ev.content.parts or [] if p.text)
    result = {
        "model_kind": "scripted" if model is not None else "gemini",
        "goal": goal,
        "answer": answer,
        "decision_calls": model.calls if model is not None else llm_calls,
        "actual_llm_calls": 0 if model is not None else llm_calls,
        "actions": actions,
        "elapsed_s": round(time.perf_counter() - start, 6),
        "events": events,
    }
    if trace_path:
        path = Path(trace_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("goal")
    p.add_argument("--offline", action="store_true")
    p.add_argument("--methods", nargs="*", default=["get", "post"])
    p.add_argument("--trace", default=None)
    opts = p.parse_args()
    steps = (
        [{"name": "lookup_http_method", "args": {"name": m}} for m in opts.methods]
        if opts.offline
        else None
    )
    trace = opts.trace or f"traces/adk-{uuid.uuid4().hex[:10]}.json"
    print(
        json.dumps(
            asyncio.run(run(opts.goal, steps=steps, trace_path=trace)), ensure_ascii=False, indent=2
        )
    )


if __name__ == "__main__":
    main()
