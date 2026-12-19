import asyncio
from copy import deepcopy

from app.agent import build_workflow
from app.baseline import build_solo_agent
from app.nodes import format_issues, render_report, request_problem, review_issues
from run_cli import run_once
from tests.fixtures import (
    APPROVE,
    GOOD,
    GOOD_REVIEW,
    REQUEST,
    REVISE,
    duplicate_suite,
    happy_model,
    revision_model,
)


def execute(model, request=REQUEST):
    result = asyncio.run(run_once(build_workflow(model), request, model, "scripted"))
    assert sum(result["calls"].values()) == len(model.calls)
    return result


def routes(result):
    return [e["route"] for e in result["trace"] if e["route"]]


def test_happy_path_and_parallel_join():
    model = happy_model()
    result = execute(model)
    assert result["state"]["stop_reason"] == "approved"
    assert result["state"]["drafts"] == 1
    assert model.calls[0] == "AUTHOR" and model.calls[-1] == "LEAD"
    assert set(model.calls[1:3]) == {"COVERAGE", "CONTRACT"}
    assert len(model.calls) == 4 and model.peak == 2
    assert result["state"]["result"] == GOOD


def test_review_revision():
    model = happy_model()
    model.script["LEAD"] = [deepcopy(REVISE), deepcopy(APPROVE)]
    result = execute(model)
    assert result["state"]["drafts"] == 2 and result["state"]["stop_reason"] == "approved"
    assert routes(result).count("revise") == 1 and len(model.calls) == 8


def test_loop_limit():
    model = happy_model()
    model.script["LEAD"] = [deepcopy(REVISE)]
    result = execute(model)
    assert result["state"]["stop_reason"] == "max_drafts_unapproved"
    assert result["state"]["drafts"] == 3 and len(model.calls) == 12
    assert routes(result).count("revise") == 2


def test_invalid_draft_skips_review():
    model = happy_model()
    model.script["AUTHOR"] = [duplicate_suite(), deepcopy(GOOD)]
    result = execute(model)
    assert routes(result).count("fix") == 1
    assert result["state"]["drafts"] == 2 and len(model.calls) == 5
    assert model.calls[:2] == ["AUTHOR", "AUTHOR"]


def test_invalid_suite_at_limit_not_approved():
    model = happy_model()
    model.script["AUTHOR"] = [duplicate_suite()]
    result = execute(model)
    assert result["state"]["stop_reason"] == "max_drafts_invalid_suite"
    assert result["state"]["result"] == {} and model.calls == ["AUTHOR"] * 3
    assert "blocked" in routes(result)


def test_reject_without_model():
    model = happy_model()
    result = execute(model, "API?")
    assert result["state"]["stop_reason"] == "invalid_request"
    assert model.calls == [] and "reject" in routes(result)


def test_review_unknown_case_id():
    model = happy_model()
    model.script["CONTRACT"] = [{"score": 5, "missing": [], "case_ids": ["TC-99"]},
                                deepcopy(GOOD_REVIEW)]
    result = execute(model)
    assert result["state"]["stop_reason"] == "approved" and len(model.calls) == 7
    assert routes(result).count("fix") == 1


def test_gate_does_not_accept_low_review():
    model = happy_model()
    model.script["COVERAGE"] = [{"score": 2, "missing": [], "case_ids": ["TC-01"]}]
    result = execute(model)
    assert result["state"]["stop_reason"] == "max_drafts_unapproved"


def test_two_feedback_paths():
    result = execute(revision_model())
    assert result["state"]["stop_reason"] == "approved"
    assert result["state"]["drafts"] == 3 and len(result["fixture_calls"]) == 9
    assert routes(result).count("fix") == routes(result).count("revise") == 1


def test_format_module():
    assert format_issues(GOOD) == []
    assert "унікальними" in format_issues(duplicate_suite())[0]
    broken = deepcopy(GOOD)
    broken["cases"][0]["expected"] = ""
    assert format_issues(broken)
    broken = deepcopy(GOOD)
    broken["cases"][0]["steps"] = [" "]
    assert format_issues(broken)


def test_reviews_module():
    assert review_issues(GOOD, GOOD_REVIEW, GOOD_REVIEW) == []
    assert review_issues(GOOD, {"score": 0}, GOOD_REVIEW)


def test_render_and_input():
    assert not request_problem(REQUEST)
    assert request_problem("x" * 2001)
    assert "TC-01" in render_report({"result": GOOD, "stop_reason": "approved"})
    assert "Не сформовано" in render_report({"suite": duplicate_suite()})


def test_solo_contract():
    model = happy_model()
    result = asyncio.run(run_once(build_solo_agent(model), REQUEST, model, "scripted"))
    assert result["state"]["result"] == GOOD and model.calls == ["SOLO"]
    assert sum(result["calls"].values()) == 1
