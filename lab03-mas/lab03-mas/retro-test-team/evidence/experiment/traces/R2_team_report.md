# Набір тест-кейсів Retro Garage

Об'єкт: Додавання до кошика

## Припущення
- Умовний навчальний API; використовувати тестові дані.

## Тест-кейси

### TC-01 — Мінімум (boundary)
Вхід: POST /cart/items {productId:42,quantity:1}; 42 існує
Кроки:
1. Надіслати зазначений HTTP-запит.
2. Перевірити відповідь API.
Очікуваний результат: HTTP 201; у кошику 1 одиниця товару 42.

### TC-02 — Максимум (boundary)
Вхід: POST /cart/items {productId:42,quantity:5}; 42 існує
Кроки:
1. Надіслати зазначений HTTP-запит.
2. Перевірити відповідь API.
Очікуваний результат: HTTP 201; у кошику 5 одиниць товару 42.

### TC-03 — Нуль (negative)
Вхід: POST /cart/items {productId:42,quantity:0}
Кроки:
1. Надіслати зазначений HTTP-запит.
2. Перевірити відповідь API.
Очікуваний результат: HTTP 400.

### TC-04 — Понад максимум (negative)
Вхід: POST /cart/items {productId:42,quantity:6}
Кроки:
1. Надіслати зазначений HTTP-запит.
2. Перевірити відповідь API.
Очікуваний результат: HTTP 400.

### TC-05 — Невідомий товар (negative)
Вхід: POST /cart/items {productId:999,quantity:1}; 999 відсутній
Кроки:
1. Надіслати зазначений HTTP-запит.
2. Перевірити відповідь API.
Очікуваний результат: HTTP 404.

## Рішення
Статус: approved; чернеток: 1.
coverage_review: {'score': 5, 'missing': [], 'case_ids': ['TC-01', 'TC-02']}
contract_review: {'score': 5, 'missing': [], 'case_ids': ['TC-01', 'TC-02']}
verdict: {'decision': 'APPROVE', 'comments': []}