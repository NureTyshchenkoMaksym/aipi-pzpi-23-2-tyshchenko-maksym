"""Scripted model exercises real ADK Runner; no network, no token simulation."""
import asyncio
import json
from collections.abc import AsyncGenerator

from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types
from pydantic import Field


class ScriptedLlm(BaseLlm):
    model: str = "scripted-fixture"
    script: dict[str, list] = Field(default_factory=dict)
    calls: list[str] = Field(default_factory=list)
    active: int = 0
    peak: int = 0
    delay: float = 0.001

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        instruction = str(llm_request.config.system_instruction or "")
        for marker, replies in self.script.items():
            if f"[ROLE:{marker}]" not in instruction:
                continue
            self.calls.append(marker)
            self.active += 1
            self.peak = max(self.peak, self.active)
            try:
                await asyncio.sleep(self.delay)
                reply = replies.pop(0) if len(replies) > 1 else replies[0]
                content = types.Content(
                    role="model", parts=[types.Part(text=json.dumps(reply, ensure_ascii=False))]
                )
                yield LlmResponse(content=content)
            finally:
                self.active -= 1
            return
        raise AssertionError(f"No fixture for {instruction[:200]}")
