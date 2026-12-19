# Набір тест-кейсів Retro Garage

Об'єкт: Пошук у каталозі

## Припущення
- Умовний навчальний API; використовувати тестові дані.

## Тест-кейси

### TC-01 — Мінімум (boundary)
Вхід: GET /products?q=ab
Кроки:
1. Надіслати зазначений HTTP-запит.
2. Перевірити відповідь API.
Очікуваний результат: HTTP 200.

### TC-02 — Максимум (boundary)
Вхід: GET /products?q=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
Кроки:
1. Надіслати зазначений HTTP-запит.
2. Перевірити відповідь API.
Очікуваний результат: HTTP 200.

### TC-03 — Порожній запит (negative)
Вхід: GET /products?q=
Кроки:
1. Надіслати зазначений HTTP-запит.
2. Перевірити відповідь API.
Очікуваний результат: HTTP 400.

### TC-04 — Один символ (negative)
Вхід: GET /products?q=a
Кроки:
1. Надіслати зазначений HTTP-запит.
2. Перевірити відповідь API.
Очікуваний результат: HTTP 400.

### TC-05 — Понад максимум (negative)
Вхід: GET /products?q=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
Кроки:
1. Надіслати зазначений HTTP-запит.
2. Перевірити відповідь API.
Очікуваний результат: HTTP 400.

### TC-06 — Немає збігів (positive)
Вхід: GET /products?q=nomatch; відсутність відповідного товару підтверджено
Кроки:
1. Надіслати зазначений HTTP-запит.
2. Перевірити відповідь API.
Очікуваний результат: HTTP 200; порожній список.

## Рішення
Статус: approved; чернеток: 1.
coverage_review: {'score': 5, 'missing': [], 'case_ids': ['TC-01', 'TC-02']}
contract_review: {'score': 5, 'missing': [], 'case_ids': ['TC-01', 'TC-02']}
verdict: {'decision': 'APPROVE', 'comments': []}