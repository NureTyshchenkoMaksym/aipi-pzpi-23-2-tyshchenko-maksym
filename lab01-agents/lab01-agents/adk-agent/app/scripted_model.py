"""Test double for ADK BaseLlm; no API calls or autonomous inference."""

from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.genai import types


class ScriptedLlm(BaseLlm):
    model: str = "scripted-local"
    steps: list[dict]
    calls: int = 0

    async def generate_content_async(self, llm_request, stream=False):
        index = self.calls
        self.calls += 1
        if index < len(self.steps):
            step = self.steps[index]
            part = types.Part.from_function_call(name=step["name"], args=step["args"])
        else:
            facts = []
            for content in llm_request.contents:
                for p in content.parts or []:
                    if p.function_response:
                        result = p.function_response.response or {}
                        value = str(result.get("result", result))
                        if value.startswith("NOT_FOUND"):
                            value = "У базі немає перевірених відомостей: " + value
                        facts.append(value)
            part = types.Part(
                text="\n".join(facts) or "HTTP задає семантику запитів клієнта до сервера."
            )
        yield LlmResponse(content=types.Content(role="model", parts=[part]))
