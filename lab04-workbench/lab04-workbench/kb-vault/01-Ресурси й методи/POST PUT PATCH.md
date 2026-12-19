---
tags:
- http
- write
source: https://www.rfc-editor.org/rfc/rfc9110.html#section-9.3 ; https://www.rfc-editor.org/rfc/rfc5789.html#section-2
updated: '2026-12-19'
authorship: AI-generated study material; student review/rewrite required
draft: false
---
# POST PUT PATCH

## Семантика зміни ресурсу
POST передає вміст для обробки відповідно до правил ресурсу. PUT створює або замінює стан за цільовим URI та є ідемпотентним. PATCH передає інструкції часткової зміни і не гарантує ідемпотентності загалом.

## Тестування повторів
Окремо перевіряють створення і заміну, часткову зміну одного поля без втрати інших, а також наслідки повторного запиту. POST не слід автоматично повторювати після невизначеного результату без гарантій конкретного API.

Пов’язана тема: [[DELETE та OPTIONS]].
