"""Run team or baseline with real ADK Runner, collecting trace and final state."""
import argparse
import asyncio
import json
import time
from collections import Counter
from pathlib import Path
from uuid import uuid4

from google.adk import Workflow
from google.adk.runners import InMemoryRunner
from google.genai import types

from app.agent import build_workflow, cloud_model
from app.baseline import build_solo_agent
from app.nodes import render_report, request_problem

APP_NAME = "retro_lab04"


async def run_once(agent, request: str, model=None, mode="cloud", on_event=None) -> dict:
    started = time.perf_counter()
    if not isinstance(agent, Workflow) and request_problem(request):
        return {"state": {"stop_reason": "invalid_request", "report": request_problem(request)},
                "trace": [], "calls": {}, "tokens": None, "seconds": 0.0,
                "mode": mode, "model": getattr(model, "model", None)}
    runner = InMemoryRunner(agent=agent, app_name=APP_NAME)
    session = await runner.session_service.create_session(app_name=APP_NAME, user_id="student")
    trace, calls, tokens = [], Counter(), Counter()
    message = types.Content(role="user", parts=[types.Part(text=request)])
    async for event in runner.run_async(
        user_id="student", session_id=session.id, new_message=message
    ):
        content = event.content
        text = "".join(p.text or "" for p in (content.parts or [])) if content else ""
        route = event.actions.route if event.actions else None
        path = (event.node_info.path or "") if event.node_info else ""
        usage = event.usage_metadata
        is_agent = event.author in {"test_author", "coverage_reviewer", "contract_reviewer",
                                     "review_lead", "solo_test_designer"}
        if is_agent and not event.partial and (text or usage):
            calls[event.author] += 1
        if usage and usage.total_token_count is not None:
            tokens[event.author] += usage.total_token_count
        trace.append({
            "t": round(time.perf_counter() - started, 6), "author": event.author,
            "node": path.split("/")[-1], "route": route, "text": text,
            "usage_total_tokens": usage.total_token_count if usage else None,
        })
        if on_event:
            on_event(trace[-1])
    session = await runner.session_service.get_session(
        app_name=APP_NAME, user_id="student", session_id=session.id)
    state = dict(session.state)
    if state.get("result") and not state.get("report"):
        state["report"] = render_report(state)
    result = {
        "state": state, "trace": trace, "calls": dict(calls),
        "tokens": dict(tokens) if tokens else None,
        "seconds": round(time.perf_counter() - started, 6), "mode": mode,
        "model": getattr(model, "model", None),
    }
    if mode == "scripted":
        result["fixture_calls"] = list(model.calls)
        result["peak_fixture_concurrency"] = model.peak
    return result

