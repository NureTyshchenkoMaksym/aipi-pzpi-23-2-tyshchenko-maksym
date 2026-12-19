"""Controlled, authored fixtures for five teaching contracts; not Gemini output."""
from copy import deepcopy

from tests.fixtures import GOOD, case


def suite(name, cases):
    return {"feature": name, "assumptions": ["Умовний навчальний API; використовувати тестові дані."],
            "cases": cases}


FIXTURES = {
    "R1": deepcopy(GOOD),
    "R2": suite("Додавання до кошика", [
        case(1, "Мінімум", "boundary", "POST /cart/items {productId:42,quantity:1}; 42 існує",
             "HTTP 201; у кошику 1 одиниця товару 42."),
        case(2, "Максимум", "boundary", "POST /cart/items {productId:42,quantity:5}; 42 існує",
             "HTTP 201; у кошику 5 одиниць товару 42."),
        case(3, "Нуль", "negative", "POST /cart/items {productId:42,quantity:0}", "HTTP 400."),
        case(4, "Понад максимум", "negative",
             "POST /cart/items {productId:42,quantity:6}", "HTTP 400."),
        case(5, "Невідомий товар", "negative",
             "POST /cart/items {productId:999,quantity:1}; 999 відсутній", "HTTP 404."),
    ]),
    "R3": suite("Оновлення товару з ETag", [
        case(1, "Актуальний ETag", "positive",
             'PUT /products/42; If-Match: "v2"; name=Vintage wheel; авторизований; поточний "v2"',
             "HTTP 200 і назву змінено на Vintage wheel."),
        case(2, "Застарілий ETag", "negative",
             'PUT /products/42; If-Match: "v1"; поточний "v2"; name=Vintage wheel; авторизований',
             "HTTP 412; назву не змінено."),
        case(3, "Без передумови", "negative",
             "PUT /products/42; без If-Match; name=Vintage wheel; авторизований", "HTTP 428."),
        case(4, "Без автентифікації", "permission",
             'PUT /products/42; If-Match: "v2"; name=Vintage wheel; без автентифікації',
             "HTTP 401."),
    ]),
    "R4": suite("Доступ до замовлення", [
        case(1, "Власник", "positive", "GET /orders/42; покупець-власник 42", "HTTP 200."),
        case(2, "Інший покупець", "permission", "GET /orders/42; інший автентифікований покупець",
             "HTTP 403."),
        case(3, "Невідомий ID", "negative", "GET /orders/999; 999 відсутній; власник авторизований",
             "HTTP 404."),
        case(4, "Без автентифікації", "permission", "GET /orders/42; без автентифікації",
             "HTTP 401."),
    ]),
    "R5": suite("Пошук у каталозі", [
        case(1, "Мінімум", "boundary", "GET /products?q=ab", "HTTP 200."),
        case(2, "Максимум", "boundary", "GET /products?q=" + "a" * 50, "HTTP 200."),
        case(3, "Порожній запит", "negative", "GET /products?q=", "HTTP 400."),
        case(4, "Один символ", "negative", "GET /products?q=a", "HTTP 400."),
        case(5, "Понад максимум", "negative", "GET /products?q=" + "a" * 51, "HTTP 400."),
        case(6, "Немає збігів", "positive",
             "GET /products?q=nomatch; відсутність відповідного товару підтверджено",
             "HTTP 200; порожній список."),
    ]),
}
