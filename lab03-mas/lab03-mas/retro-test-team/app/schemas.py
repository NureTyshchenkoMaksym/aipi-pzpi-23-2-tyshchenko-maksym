"""Контракти між агентами; спільна схема результату команди і базової лінії."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Category = Literal["positive", "negative", "boundary", "permission"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Case(StrictModel):
    id: str = Field(pattern=r"^TC-[0-9]{2}$", description="Унікальний ідентифікатор TC-01...")
    title: str = Field(min_length=3, max_length=160, description="Сценарій перевірки")
    category: Category = Field(description="Категорія перевірки")
    input: str = Field(min_length=1, max_length=500, description="Передумови і вхідні дані")
    steps: list[str] = Field(min_length=1, max_length=5, description="Відтворювані дії")
    expected: str = Field(min_length=1, max_length=500, description="Спостережуваний результат")


class TestSuite(StrictModel):
    feature: str = Field(min_length=3, max_length=160, description="Об'єкт тестування")
    assumptions: list[str] = Field(max_length=5, description="Припущення, а не факти")
    cases: list[Case] = Field(min_length=4, max_length=8, description="Тест-кейси для вимоги")


class Review(StrictModel):
    score: int = Field(ge=1, le=5, description="Оцінка за критерієм рецензента")
    missing: list[str] = Field(max_length=5, description="Конкретні пропуски або суперечності")
    case_ids: list[str] = Field(max_length=8, description="Посилання лише на TC з чернетки")


class Verdict(StrictModel):
    decision: Literal["APPROVE", "REVISE"] = Field(description="Рішення після двох відгуків")
    comments: list[str] = Field(max_length=5, description="Конкретні виправлення")
