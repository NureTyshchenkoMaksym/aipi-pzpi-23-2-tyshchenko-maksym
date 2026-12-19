"""Illustrative requirements and responses, not claims about a deployed store."""
from copy import deepcopy

from .scripted import ScriptedLlm

REQUEST = ("Навчальна вимога каталогу: GET /products приймає limit 1–100 "
           "(за замовчуванням 20); неправильні значення повертають 400, правильні — 200.")


def case(i, title, category, input_, expected, steps=None):
    return {"id": f"TC-{i:02}", "title": title, "category": category,
            "input": input_, "steps": steps or ["Надіслати зазначений HTTP-запит.",
                                               "Перевірити відповідь API."],
            "expected": expected}


GOOD = {
    "feature": "Пагінація каталогу",
    "assumptions": ["Контракт наведено в навчальній вимозі; реальний API не викликається."],
    "cases": [
        case(1, "Валідне значення", "positive", "GET /products?limit=10", "HTTP 200; до 10 записів."),
        case(2, "Мінімум", "boundary", "GET /products?limit=1", "HTTP 200; до 1 запису."),
        case(3, "Максимум", "boundary", "GET /products?limit=100", "HTTP 200; до 100 записів."),
        case(4, "Нижче мінімуму", "negative", "GET /products?limit=0", "HTTP 400."),
        case(5, "Вище максимуму", "negative", "GET /products?limit=101", "HTTP 400."),
        case(6, "За замовчуванням", "positive", "GET /products без limit", "HTTP 200; до 20 записів."),
    ],
}
GOOD_REVIEW = {"score": 5, "missing": [], "case_ids": ["TC-01", "TC-02"]}
APPROVE = {"decision": "APPROVE", "comments": []}
REVISE = {"decision": "REVISE", "comments": ["Перевір усі межі та значення за замовчуванням."]}


def duplicate_suite():
    bad = deepcopy(GOOD)
    bad["cases"][1]["id"] = bad["cases"][0]["id"]
    return bad


def happy_model(suite=None):
    return ScriptedLlm(script={
        "AUTHOR": [deepcopy(suite or GOOD)], "COVERAGE": [deepcopy(GOOD_REVIEW)],
        "CONTRACT": [deepcopy(GOOD_REVIEW)], "LEAD": [deepcopy(APPROVE)],
        "SOLO": [deepcopy(suite or GOOD)],
    })


def revision_model():
    model = happy_model()
    incomplete = deepcopy(GOOD)
    incomplete["cases"] = incomplete["cases"][:4]
    model.script["AUTHOR"] = [duplicate_suite(), incomplete, deepcopy(GOOD)]
    model.script["COVERAGE"] = [
        {"score": 3, "missing": ["Немає 101 і default 20."], "case_ids": ["TC-01"]},
        deepcopy(GOOD_REVIEW),
    ]
    model.script["LEAD"] = [deepcopy(REVISE), deepcopy(APPROVE)]
    return model
