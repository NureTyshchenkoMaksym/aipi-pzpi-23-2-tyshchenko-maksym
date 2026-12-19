"""ADK implementation with the same deterministic knowledge base as manual-agent."""

import os
from pathlib import Path

from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models.google_llm import Gemini

from .environment import check_property, lookup_http_method

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "FALSE")
INSTRUCTION = """ROLE: консультант із методів HTTP для тестування Retro Garage.
PURPOSE: надавати перевірені пояснення семантики HTTP українською мовою.
LANGUAGE: українська.
BEHAVIOR RULES:
1. Для кожного конкретного методу спочатку викликай lookup_http_method.
2. Для порівняння отримай відомості про всі названі методи.
3. Якщо запитана властивість, використовуй check_property з safe або idempotent.
4. Якщо інструмент повертає NOT_FOUND, визнай відсутність даних, не вигадуй фактів.
5. Для загального запиту без конкретного методу відповідай без інструмента.
6. Не стверджуй, що гіпотетичні кінцеві точки Retro Garage реально існують.
7. Відповідай стисло, посилайся на RFC з результатів інструментів;
   після достатніх даних завершуй відповідь.
LIMITATIONS: не виконуй HTTP-запитів і не змінюй стан магазину."""


def make_agent(model=None):
    return Agent(
        name="retro_http_agent",
        model=model or Gemini(model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash")),
        instruction=INSTRUCTION,
        description="Verified HTTP method reference for Retro Garage QA",
        tools=[lookup_http_method, check_property],
    )


root_agent = make_agent()
app = App(name="app", root_agent=root_agent)
