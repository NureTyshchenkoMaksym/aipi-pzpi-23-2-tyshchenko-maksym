---
tags:
- status
- problem-details
source: https://www.rfc-editor.org/rfc/rfc9457.html ; https://www.rfc-editor.org/rfc/rfc9110.html#section-15.6
  ; https://www.rfc-editor.org/rfc/rfc6585.html#section-4
updated: '2026-12-19'
authorship: AI-generated study material; student review/rewrite required
draft: false
---
# Problem Details і помилки сервера

## Машиночитана помилка
RFC 9457 описує формат problem details, зокрема application/problem+json. Тип проблеми type і короткий title допомагають інтерпретувати помилку; status, detail та instance використовуються залежно від ситуації. HTTP-код відповіді залишається визначальним.

## Відмови та обмеження
500 указує на неочікувану серверну помилку; 503 — тимчасову недоступність сервісу. 429 означає надмірну кількість запитів і може містити Retry-After. Тест перевіряє статус, формат проблеми, відсутність секретів у повідомленнях і поведінку клієнта.

Пов’язана тема: [[ETag та If-Match]].
