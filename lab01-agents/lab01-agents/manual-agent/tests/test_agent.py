import pytest

from agent.environment import check_property, lookup_http_method
from agent.errors import DecisionError
from agent.loop import run_agent
from agent.reasoning import parse_decision
from agent.scripted import ScriptedPolicy, action
from agent.validator import validate_decision


def test_lookup():
    assert "RFC 9110 §9.3.1" in lookup_http_method(" GET ")


def test_missing():
    assert lookup_http_method("warp").startswith("NOT_FOUND")


def test_properties():
    assert "так" in check_property("put", "idempotent")
    assert "ні" in check_property("patch", "safe")


def test_unknown_action():
    with pytest.raises(DecisionError):
        validate_decision(action("shell", command="echo"))


@pytest.mark.parametrize("args", [{}, {"name": 42}, {"name": ""}, {"name": "get", "extra": 1}])
def test_invalid_args(args):
    with pytest.raises(DecisionError):
        validate_decision(action("lookup_http_method", **args))


def test_bad_json():
    with pytest.raises(DecisionError):
        parse_decision("not-json")


def test_finish(tmp_path):
    p = ScriptedPolicy([action("lookup_http_method", name="get"), "answer_from_observations"])
    r = run_agent("GET", p, trace_path=tmp_path / "trace.json", model_kind="scripted")
    assert r["state"]["status"] == "FINISHED" and r["state"]["actions"] == 1
    assert (tmp_path / "trace.json").exists()


def test_max_steps():
    p = ScriptedPolicy([action("lookup_http_method", name="get")] * 8)
    r = run_agent("impossible", p, max_steps=4)
    assert r["state"]["status"] == "MAX_STEPS" and r["state"]["llm_calls"] == 4


def test_llm_budget():
    p = ScriptedPolicy([action("lookup_http_method", name="get")] * 8)
    r = run_agent("impossible", p, max_steps=6, max_llm_calls=3)
    assert r["state"]["status"] == "MAX_LLM_CALLS" and r["state"]["actions"] == 3


def test_error_as_observation():
    p = ScriptedPolicy(
        [
            action("shell", command="echo"),
            action("lookup_http_method", name="get"),
            "answer_from_observations",
        ]
    )
    r = run_agent("GET", p)
    assert r["state"]["status"] == "FINISHED"
    assert r["events"][0]["observation"].startswith("ERROR")
    assert r["state"]["actions"] == 1
