---
tags:
- version
- cache
source: https://www.rfc-editor.org/rfc/rfc9111.html#section-4.3 ; https://www.rfc-editor.org/rfc/rfc9110.html#section-13.1.2
updated: '2026-12-19'
authorship: AI-generated study material; student review/rewrite required
draft: false
---
# Кешування та умовний GET

## Валідація кешу
Кеш може повторно перевіряти збережене представлення через умовний GET; If-None-Match із валідатором дає серверу можливість підтвердити, що представлення не змінилося. 304 не містить нового тіла представлення.

## Тестування актуальності
Після початкового GET запам’ятати ETag і повторити читання з If-None-Match. Потім змінити ресурс і перевірити, що за старого валідатора отримується актуальне представлення, якщо контракт передбачає таке кешування.

Пов’язана тема: [[Структура специфікації OpenAPI]].
