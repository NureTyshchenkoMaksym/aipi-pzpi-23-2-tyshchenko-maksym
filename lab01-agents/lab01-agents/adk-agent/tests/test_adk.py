import asyncio

from app.agent import make_agent
from app.environment import check_property, lookup_http_method
from app.scripted_model import ScriptedLlm
from run_agent import run


def lookup(name):
    return {"name": "lookup_http_method", "args": {"name": name}}


def test_lookup():
    assert "GET:" in lookup_http_method(" gEt ")


def test_missing():
    assert lookup_http_method("WARP").startswith("NOT_FOUND")


def test_property():
    assert "так" in check_property("PUT", "idempotent")


def test_tools_registered():
    assert len(make_agent(ScriptedLlm(steps=[])).tools) == 2


def test_general():
    r = asyncio.run(run("Що таке HTTP?", steps=[]))
    assert r["actions"] == 0 and r["decision_calls"] == 1 and "HTTP" in r["answer"]


def test_comparison():
    r = asyncio.run(run("Порівняй GET і POST", steps=[lookup("get"), lookup("post")]))
    assert r["actions"] == 2 and r["decision_calls"] == 3
    assert "GET:" in r["answer"] and "POST:" in r["answer"]


def test_unknown_tool():
    r = asyncio.run(run("Що таке WARP?", steps=[lookup("warp")]))
    assert "NOT_FOUND" in r["answer"] and "немає" in r["answer"]


def test_second_action():
    r = asyncio.run(
        run(
            "Чи ідемпотентний PUT?",
            steps=[
                lookup("put"),
                {"name": "check_property", "args": {"name": "put", "property_name": "idempotent"}},
            ],
        )
    )
    assert r["actions"] == 2 and "idempotent: так" in r["answer"]
