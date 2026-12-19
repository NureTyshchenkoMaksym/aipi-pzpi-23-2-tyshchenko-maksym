"""One-agent baseline: the same input and TestSuite contract."""
from google.adk import Agent
from google.adk.models.base_llm import BaseLlm

from .agents import LANG, LIMITS
from .schemas import TestSuite


def build_solo_agent(model: BaseLlm | str) -> Agent:
    return Agent(
        name="solo_test_designer", model=model, output_schema=TestSuite, output_key="result",
        description="Designs and self-reviews a test suite in a single model call.",
        instruction=f"""[ROLE:SOLO] Design the suite and self-review coverage and API contract
in one answer. {LIMITS} {LANG}""",
    )
