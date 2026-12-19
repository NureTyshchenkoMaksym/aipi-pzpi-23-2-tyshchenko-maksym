"""Stable HTTP semantics: RFC 9110 §§9.2, 9.3; RFC 5789 §2.
Sources: https://www.rfc-editor.org/rfc/rfc9110.html#section-9
https://www.rfc-editor.org/rfc/rfc5789.html#section-2
Examples for Retro Garage are hypothetical, not verified endpoints of the real shop.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Method:
    description: str
    safe: bool
    idempotent: bool
    source: str


METHODS = {
    "get": Method("Отримує поточне представлення ресурсу.", True, True, "RFC 9110 §9.3.1"),
    "head": Method("Семантика GET без вмісту відповіді.", True, True, "RFC 9110 §9.3.2"),
    "post": Method(
        "Передає вміст на обробку за правилами цільового ресурсу.", False, False, "RFC 9110 §9.3.3"
    ),
    "put": Method(
        "Створює або замінює стан цільового ресурсу на передане представлення.",
        False,
        True,
        "RFC 9110 §9.3.4",
    ),
    "delete": Method(
        "Просить сервер усунути зв’язок URI з поточною функціональністю ресурсу.",
        False,
        True,
        "RFC 9110 §9.3.5",
    ),
    "options": Method(
        "Запитує доступні параметри комунікації для ресурсу.", True, True, "RFC 9110 §9.3.7"
    ),
    "patch": Method(
        "Застосовує часткові зміни; ідемпотентність може забезпечувати конкретний запит.",
        False,
        False,
        "RFC 5789 §2",
    ),
}


# In the standard HTTP wire protocol method tokens are case sensitive.
# Normalization below is only for human lookup of terms, not HTTP execution.
def normalize_name(name: str) -> str:
    return name.strip().casefold()


def lookup_http_method(name: str) -> str:
    """Look up a named HTTP method (GET, HEAD, POST, PUT, DELETE, OPTIONS, PATCH).
    Returns verified Ukrainian description, safe/idempotent flags and RFC source;
    returns NOT_FOUND for a method outside the knowledge base. No network calls.
    """
    if not isinstance(name, str) or not name.strip():
        return "NOT_FOUND: invalid name"
    key = normalize_name(name)
    method = METHODS.get(key)
    if method is None:
        return f"NOT_FOUND: {key}"
    yesno = lambda value: "так" if value else "ні (не гарантовано стандартом)"
    return (
        f"{key.upper()}: {method.description} Безпечний: {yesno(method.safe)}; "
        f"ідемпотентний: {yesno(method.idempotent)}. Джерело: {method.source}."
    )


def check_property(name: str, property_name: str) -> str:
    """Check a verified method's property: safe or idempotent.
    Accepts a method name and one of the two property names; returns NOT_FOUND if unknown.
    """
    if not isinstance(name, str) or not isinstance(property_name, str):
        return "NOT_FOUND: invalid arguments"
    key, prop = normalize_name(name), normalize_name(property_name)
    item = METHODS.get(key)
    if item is None or prop not in {"safe", "idempotent"}:
        return f"NOT_FOUND: {key}/{prop}"
    result = "так" if getattr(item, prop) else "ні (не гарантовано стандартом)"
    return f"{key.upper()} — {prop}: {result}. Джерело: RFC 9110 §9.2; {item.source}."
