"""Observe–Reason–Act–Evaluate from LR1 with new read-only actions."""

import json
import time
from dataclasses import asdict
from pathlib import Path

from eval.citations import check_citations

from .errors import DecisionError, ModelError
from .state import AgentState
from .validator import validate_decision

MAX_STEPS = 8
MAX_LLM_CALLS = 8
MAX_OBSERVATION_CHARS = 9000


def execute_action(decision, tools):
    valid = validate_decision(decision)
    dispatch = {"search_knowledge": tools.search_knowledge, "read_note": tools.read_note}
    if valid["action"] not in dispatch:
        raise DecisionError("finish is controlled by loop")
    return dispatch[valid["action"]](**valid["arguments"])


def run_agent(
    goal,
    policy,
    tools,
    *,
    max_steps=MAX_STEPS,
    max_llm_calls=MAX_LLM_CALLS,
    trace_path=None,
    model_kind="gemini",
):
    state = AgentState(goal=goal)
    trace = []
    started = time.perf_counter()
    initial_calls = tools.store.embedder.calls
    while state.step < max_steps and state.llm_calls < max_llm_calls:
        state.step += 1
        state.llm_calls += 1
        event = {"step": state.step, "decision": None, "observation": None}
        try:
            decision = validate_decision(policy(state))
            event["decision"] = decision
            if decision["action"] == "finish":
                # Require a genuine search before accepting finish.
                if not any(
                    (x["decision"] or {}).get("action") == "search_knowledge"
                    and x.get("observation")
                    and not x["observation"].startswith("ERROR")
                    for x in trace
                ):
                    raise DecisionError("search_knowledge required before finish")
                answer = decision["arguments"]["answer"]
                audit = check_citations(answer, trace, tools.root)
                if audit["invalid"] or (not audit["grounded"] and not audit["refusal"]):
                    raise DecisionError("cite retrieved notes or explicitly report no knowledge")
                state.answer = answer
                state.status = "FINISHED"
                trace.append(event)
                break
            result = execute_action(decision, tools)
            state.actions += 1
            # Cut whole fragments, not markup, whenever possible.
            if len(result) > MAX_OBSERVATION_CHARS:
                boundary = result.rfind("</fragment>", 0, MAX_OBSERVATION_CHARS)
                result = (
                    result[: boundary + len("</fragment>")]
                    if boundary >= 0
                    else result[:MAX_OBSERVATION_CHARS]
                )
            state.observations.append(
                {"action": decision["action"], "arguments": decision["arguments"], "result": result}
            )
            event["observation"] = result
        except DecisionError as exc:
            result = f"ERROR: {exc}"
            state.observations.append({"result": result})
            event["observation"] = result
        except (ModelError, RuntimeError) as exc:
            state.status = "MODEL_ERROR"
            state.answer = f"Виконання перервано ({type(exc).__name__})."
            event["observation"] = state.answer
            trace.append(event)
            break
        trace.append(event)
    if state.status == "RUNNING":
        state.status = "MAX_STEPS" if state.step >= max_steps else "MAX_LLM_CALLS"
        state.answer = "Ліміт вичерпано; перевірена відповідь не сформована."
    result = {
        "model_kind": model_kind,
        "state": asdict(state),
        "events": trace,
        "embedding_calls": tools.store.embedder.calls - initial_calls,
        "actual_llm_calls": state.llm_calls if model_kind == "gemini" else 0,
        "elapsed_s": round(time.perf_counter() - started, 6),
    }
    if trace_path:
        path = Path(trace_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result
