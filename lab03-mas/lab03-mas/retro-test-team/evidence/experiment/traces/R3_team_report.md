# Набір тест-кейсів Retro Garage

Об'єкт: Оновлення товару з ETag

## Припущення
- Умовний навчальний API; використовувати тестові дані.

## Тест-кейси

### TC-01 — Актуальний ETag (positive)
Вхід: PUT /products/42; If-Match: "v2"; name=Vintage wheel; авторизований; поточний "v2"
Кроки:
1. Надіслати зазначений HTTP-запит.
2. Перевірити відповідь API.
Очікуваний результат: HTTP 200 і назву змінено на Vintage wheel.

### TC-02 — Застарілий ETag (negative)
Вхід: PUT /products/42; If-Match: "v1"; поточний "v2"; name=Vintage wheel; авторизований
Кроки:
1. Надіслати зазначений HTTP-запит.
2. Перевірити відповідь API.
Очікуваний результат: HTTP 412; назву не змінено.

### TC-03 — Без передумови (negative)
Вхід: PUT /products/42; без If-Match; name=Vintage wheel; авторизований
Кроки:
1. Надіслати зазначений HTTP-запит.
2. Перевірити відповідь API.
Очікуваний результат: HTTP 428.

### TC-04 — Без автентифікації (permission)
Вхід: PUT /products/42; If-Match: "v2"; name=Vintage wheel; без автентифікації
Кроки:
1. Надіслати зазначений HTTP-запит.
2. Перевірити відповідь API.
Очікуваний результат: HTTP 401.

## Рішення
Статус: approved; чернеток: 1.
coverage_review: {'score': 5, 'missing': [], 'case_ids': ['TC-01', 'TC-02']}
contract_review: {'score': 5, 'missing': [], 'case_ids': ['TC-01', 'TC-02']}
verdict: {'decision': 'APPROVE', 'comments': []}