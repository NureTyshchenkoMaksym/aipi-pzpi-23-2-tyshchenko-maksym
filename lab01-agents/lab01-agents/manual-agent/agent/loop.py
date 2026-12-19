import json
import time
from dataclasses import asdict
from pathlib import Path

from .environment import check_property, lookup_http_method
from .errors import DecisionError, ModelError
from .state import AgentState
from .validator import validate_decision

MAX_STEPS = 6
MAX_LLM_CALLS = 6
TOOLS = {"lookup_http_method": lookup_http_method, "check_property": check_property}


def execute_action(decision: dict) -> str:
    # Defense in depth: direct callers also pass the whitelist.
    valid = validate_decision(decision)
    if valid["action"] not in TOOLS:
        raise DecisionError("finish is handled by the control loop")
    return TOOLS[valid["action"]](**valid["arguments"])


def run_agent(
    goal,
    policy,
    *,
    max_steps=MAX_STEPS,
    max_llm_calls=MAX_LLM_CALLS,
    trace_path=None,
    model_kind="gemini",
):
    state = AgentState(goal=goal)
    trace = []
    started = time.perf_counter()
    while state.step < max_steps and state.llm_calls < max_llm_calls:
        state.step += 1
        state.llm_calls += 1
        event = {"step": state.step, "decision": None, "observation": None}
        try:
            decision = validate_decision(policy(state))
            event["decision"] = decision
            if decision["action"] == "finish":
                state.answer = decision["arguments"]["answer"]
                state.status = "FINISHED"
                trace.append(event)
                break
            result = execute_action(decision)
            state.actions += 1
            state.observations.append(
                {"action": decision["action"], "arguments": decision["arguments"], "result": result}
            )
            event["observation"] = result
        except DecisionError as exc:
            result = f"ERROR: {exc}"
            state.observations.append({"result": result})
            event["observation"] = result
        except ModelError as exc:
            state.status = "MODEL_ERROR"
            state.answer = str(exc)
            event["observation"] = str(exc)
            trace.append(event)
            break
        trace.append(event)
    if state.status == "RUNNING":
        state.status = "MAX_STEPS" if state.step >= max_steps else "MAX_LLM_CALLS"
        state.answer = "Ліміт вичерпано. Перевірена відповідь не сформована."
    result = {
        "model_kind": model_kind,
        "state": asdict(state),
        "events": trace,
        "elapsed_s": round(time.perf_counter() - started, 6),
    }
    if trace_path:
        path = Path(trace_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result
