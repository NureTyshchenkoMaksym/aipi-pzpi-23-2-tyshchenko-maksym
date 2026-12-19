"""ADK 2.x graph. Each route is explicit and has a bounded revision path."""
import os

from dotenv import load_dotenv
from google.adk import Workflow, Context, Event
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.models.base_llm import BaseLlm
from google.adk.workflow import JoinNode
from google.genai import types

from .agents import build_agents
from .nodes import format_check, gate, intake, publish, reject, review_check

load_dotenv()
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
MAX_CONCURRENCY = 2


def build_workflow(model: BaseLlm | str, retrieve=None) -> Workflow:
    def retrieve_context(ctx: Context, node_input) -> Event:
        sources = retrieve(ctx.state["request"]) if retrieve else []
        ctx.state["kb_sources"] = sources
        ctx.state["kb_context"] = "\n\n".join(
            f"[S{i}] {s['path']} — {s['heading']}: {s['text']}"
            for i, s in enumerate(sources, 1)
        ) or "No relevant notes found."
        return Event(output=f"Retrieved {len(sources)} source fragments.")
    a = build_agents(model)
    joins = JoinNode(name="reviews")
    return Workflow(
        name="retro_test_team", max_concurrency=MAX_CONCURRENCY,
        edges=[
            ("START", intake),
            (intake, {"ok": retrieve_context, "reject": reject}),
            (retrieve_context, a["author"]),
            (a["author"], format_check),
            (format_check, {"ok": (a["coverage"], a["contract"]),
                            "fix": a["author"], "blocked": publish}),
            (a["coverage"], joins),
            (a["contract"], joins),
            (joins, review_check),
            (review_check, {"ok": a["lead"], "fix": a["author"], "blocked": publish}),
            (a["lead"], gate),
            (gate, {"revise": a["author"], "publish": publish}),
        ],
    )


def cloud_model() -> Gemini:
    return Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=3))


if os.getenv("RETRO_SCRIPTED_DEMO") == "1":
    from tests.fixtures import happy_model
    root_agent = build_workflow(happy_model())
else:
    root_agent = build_workflow(cloud_model())

app = App(root_agent=root_agent, name="app")
