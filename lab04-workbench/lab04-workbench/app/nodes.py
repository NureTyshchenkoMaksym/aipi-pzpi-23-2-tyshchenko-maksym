"""Guardrails and routing; never call the model from a deterministic node."""
from google.adk import Context, Event
from pydantic import ValidationError

from .schemas import Review, TestSuite, Verdict

MAX_DRAFTS = 3
MAX_REQUEST_CHARS = 2000
MIN_REQUEST_CHARS = 20


def as_text(node_input) -> str:
    if hasattr(node_input, "parts"):
        return "".join(p.text or "" for p in node_input.parts or [])
    return str(node_input or "")


def request_problem(text: str) -> str:
    if len(text.strip()) < MIN_REQUEST_CHARS:
        return f"Опишіть вимогу щонайменше {MIN_REQUEST_CHARS} символами."
    if len(text.strip()) > MAX_REQUEST_CHARS:
        return f"Скоротіть запит до {MAX_REQUEST_CHARS} символів."
    return ""


def intake(ctx: Context, node_input) -> Event:
    text = as_text(node_input).strip()
    for key, value in {
        "request": text, "drafts": 0, "feedback": "", "format_issues": [],
        "review_issues": [], "suite": {}, "coverage_review": {}, "contract_review": {},
        "kb_context": "", "kb_sources": [], "verdict": {}, "stop_reason": "", "report": "", "result": {},
    }.items():
        ctx.state[key] = value
    problem = request_problem(text)
    if problem:
        ctx.state["stop_reason"] = "invalid_request"
        return Event(route="reject", output=problem)
    return Event(route="ok", output=text)


def format_issues(raw) -> list[str]:
    try:
        suite = TestSuite.model_validate(raw)
    except ValidationError as exc:
        return [f"Схема: {'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()][:10]
    issues = []
    ids = [c.id for c in suite.cases]
    if len(ids) != len(set(ids)):
        issues.append("Ідентифікатори тест-кейсів мають бути унікальними.")
    for case in suite.cases:
        if any(not step.strip() for step in case.steps):
            issues.append(f"{case.id}: порожній крок.")
    return issues


def format_check(ctx: Context, node_input) -> Event:
    ctx.state["drafts"] = ctx.state.get("drafts", 0) + 1
    ctx.state["suite"] = node_input
    for key, value in {"coverage_review": {}, "contract_review": {}, "verdict": {},
                       "review_issues": [], "result": {}}.items():
        ctx.state[key] = value
    issues = format_issues(node_input)
    ctx.state["format_issues"] = issues
    if not issues:
        return Event(route="ok", output=node_input)
    if ctx.state["drafts"] < MAX_DRAFTS:
        ctx.state["feedback"] = "Виправ формат: " + "; ".join(issues)
        return Event(route="fix", output=issues)
    ctx.state["stop_reason"] = "max_drafts_invalid_suite"
    return Event(route="blocked", output=issues)


def review_issues(suite, coverage, contract) -> list[str]:
    try:
        ids = {c.id for c in TestSuite.model_validate(suite).cases}
    except ValidationError:
        return ["Некоректна чернетка перед рецензуванням."]
    problems = []
    for name, raw in (("coverage", coverage), ("contract", contract)):
        try:
            review = Review.model_validate(raw)
        except ValidationError:
            problems.append(f"Некоректний контракт {name}.")
            continue
        if not set(review.case_ids) <= ids:
            problems.append(f"{name}: посилання на невідомий тест-кейс.")
    return problems


def review_check(ctx: Context, node_input) -> Event:
    state = ctx.state
    issues = review_issues(state.get("suite"), state.get("coverage_review"),
                           state.get("contract_review"))
    state["review_issues"] = issues
    if not issues:
        return Event(route="ok", output=node_input)
    if state["drafts"] < MAX_DRAFTS:
        state["feedback"] = "Уточни структуру для рецензентів: " + "; ".join(issues)
        return Event(route="fix", output=issues)
    state["stop_reason"] = "max_drafts_invalid_review"
    return Event(route="blocked", output=issues)


def gate(ctx: Context, node_input) -> Event:
    state = ctx.state
    reviews = [Review.model_validate(state.get("coverage_review")),
               Review.model_validate(state.get("contract_review"))]
    try:
        verdict = Verdict.model_validate(node_input)
    except ValidationError:
        verdict = Verdict(decision="REVISE", comments=["Невалідне рішення рецензента."])
    state["verdict"] = verdict.model_dump()
    issues = [issue for review in reviews for issue in review.missing]
    if any(review.score < 4 for review in reviews):
        issues.append("Оцінка одного рецензента нижча за 4/5.")
    if verdict.decision == "APPROVE" and not issues and not verdict.comments:
        state["stop_reason"] = "approved"
        return Event(route="publish", output=verdict.model_dump())
    if state["drafts"] >= MAX_DRAFTS:
        state["stop_reason"] = "max_drafts_unapproved"
        return Event(route="publish", output=verdict.model_dump())
    state["feedback"] = "; ".join([*verdict.comments, *issues]) or "Повторно перевір покриття."
    return Event(route="revise", output=verdict.model_dump())


def render_report(state: dict) -> str:
    raw = state.get("result") or state.get("suite") or {}
    reason = state.get("stop_reason", "single_call")
    lines = ["# Набір тест-кейсів Retro Garage", ""]
    problems = format_issues(raw)
    if not problems:
        suite = TestSuite.model_validate(raw)
        lines.extend([f"Об'єкт: {suite.feature}", "", "## Припущення",
                      *[f"- {x}" for x in suite.assumptions], "", "## Тест-кейси"])
        for case in suite.cases:
            lines.extend(["", f"### {case.id} — {case.title} ({case.category})",
                          f"Вхід: {case.input}", "Кроки:",
                          *[f"{i}. {s}" for i, s in enumerate(case.steps, 1)],
                          f"Очікуваний результат: {case.expected}"])
    else:
        lines.extend(["Не сформовано валідний набір:", *[f"- {p}" for p in problems]])
    lines.extend(["", "## Рішення", f"Статус: {reason}; чернеток: {state.get('drafts', 1)}."])
    for key in ("coverage_review", "contract_review", "verdict"):
        review = state.get(key) or {}
        if isinstance(review, dict) and review:
            lines.append(f"{key}: " + str(review))
    lines.extend(f"- {p}" for p in state.get("review_issues", []))
    if reason != "approved" and reason != "single_call":
        lines.append("Не використовувати як затверджений набір без ручної перевірки.")
    return "\n".join(lines)


def publish(ctx: Context, node_input) -> Event:
    state = ctx.state
    suite = state.get("suite")
    if not format_issues(suite):
        state["result"] = TestSuite.model_validate(suite).model_dump()
    report = render_report(state.to_dict())
    state["report"] = report
    return Event(message=report, output=report)


def reject(ctx: Context, node_input) -> Event:
    message = f"Запит відхилено: {node_input}"
    ctx.state["report"] = message
    return Event(message=message, output=message)
