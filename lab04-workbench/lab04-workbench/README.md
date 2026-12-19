# Retro Garage — QA Workbench (ЛР №4)
Версія 1.0.0 · Тищенко Максим Владиславович · ПЗПІ-23-2.
Етап 5 — тестування, аналог варіанта 2 ЛР3. Навчальні API-вимоги, не
тестування розгорнутого інтернет-магазину.

## Запуск (Windows PowerShell / Linux)
Встановити Python 3.12 та uv. Після розпакування перейти в lab04-workbench:
```sh
uv sync --locked
uv run python -m pytest -q
```
Демо без ключа: `uv run streamlit run tests/demo_app.py`.
На Windows, якщо потрібен PYTHONPATH: `$env:PYTHONPATH="."`.
На Linux: `PYTHONPATH=. uv run streamlit run tests/demo_app.py`.
Відкрити http://127.0.0.1:8501. Демо використовує копію нотаток у runtime/demo-vault
та окремі індекс/журнал. Модель відтворює пять фіксованих навчальних вимог; довільні
питання доступні у лексичному пошуку. Не плутати із Gemini.
Реальний режим: скопіювати .env.example у .env, внести власний GEMINI_API_KEY
та за потреби OBSIDIAN_VAULT, CHROMA_PATH, GEMINI_MODEL, EMBED_MODEL.
Не надсилати ключ і не комітити .env. Обрати модель, доступну вашому проєкту Gemini.
```sh
uv run streamlit run streamlit_app.py
uv run python -m eval.run_cloud
```
Остання команда фактично звертається до API: 5 питань і 5 запусків команди;
можливі квоти/платні виклики. Перевірити тарифи і ліміти власного акаунта.
Журнал: вкладка історії або runs/journal_cloud.csv. Не вводити конфіденційних
даних; хмарний режим надсилає фрагменти нотаток до Gemini. Програма
орієнтована на локального одного користувача, а не загальнодоступний сервер.

## Сценарії
* UC1: База знань → питання → фрагменти з посиланнями Obsidian (URI також можна скопіювати).
* UC2: Команда агентів → R1 або власна вимога (власна тільки Gemini) → Запустити → події/результат.
* UC3: Фільтр пріоритету → Експорт CSV. У TestRail імпортувати CSV з кодуванням UTF-8,
  шаблон Test Case (Text), зіставити Title, Preconditions, Steps, Expected Result, Priority,
  Section; Type/References зіставити або пропустити за локальними налаштуваннями.
  Пріоритет евристичний: High (негативні/доступ), Medium (межі), Low (позитивні).
* UC4: перевірити повний склад набору → явно погодити → зберегти в Inbox.
  Запис повного набору не залежить від фільтра. Індекс оновлюється; файл не перезаписується.
* UC5: Історія і метрики → експорт CSV → оцінка корисності власного запуску.
Ліміт 15 запусків (чат+команда) на Streamlit-сесію; помилки виконання також у журналі.
Ліміт не є глобальним фінансовим контролем API.

## Архітектура
streamlit_app.py → workbench/service.py → Knowledge/ADK runner/Journal/Exporters.
kb/ та app/ перенесені з ЛР2 і ЛР3. Вузол retrieve_context до test_author,
дві незалежні рецензії (до 2 паралельних), review_lead, gate (до 3 чернеток).
Локальна SQLite; Chroma cosine із розділеними коллекціями. Тести AppTest без API.
`uv run python -m eval.run_demo` створює evidence/summary.json, journal_demo.csv,
run_traces.json, testrail_sample.csv, inbox_sample.md. Згенеровано 15 фактичних
локальних запусків, 0 хмарних; оцінки користувачів відсутні. 
`eval/USABILITY.md` та `eval/sus_template.csv` — незаповнений протокол;
`uv run python -m eval.sus eval/sus_template.csv` обчислює лише фактичні відповіді.
Демонстраційні нотатки попередньої роботи мають явну позначку AI-generated;
студент має самостійно перевірити/переписати їх перед поданням.

## Додатково
Dockerfile — локально не зібрано; збірка: docker build -t retro-workbench .
Запуск (Linux, власник томів UID 10001, демо):
docker run --rm -p 127.0.0.1:8501:8501 -e WORKBENCH_MODE=demo -v retro_runtime:/app/runtime retro-workbench
Для cloud передати локальний ключ через --env-file .env, задати OBSIDIAN_VAULT=/vault,
CHROMA_PATH=/index та підключити томи /vault і /index з правами користувача.
Playwright (скрипт eval/browser_check.py) потребує встановленого Chromium;
у середовищі створення браузерний бінарник відсутній, E2E не виконано.
AppTest виконано. Справжні скріншоти Gemini, 10 успішних Gemini-запусків
та 3 учасники SUS — потрібно виконати самостійно; не вигадувати дані.
Не публікувати власну базу без перевірки конфіденційності.
