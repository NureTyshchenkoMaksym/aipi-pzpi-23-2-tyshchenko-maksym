# Lab 02 — Retro Garage REST API knowledge base
Тищенко Максим Владиславович, ПЗПІ-23-2. ЛР №2 з дисципліни «Штучний інтелект у програмній інженерії».

## Статус і важлива вимога
У сусідньому архіві kb-vault.zip міститься 16 навчальних матеріалів, прямо позначених як створені ШІ. Це не самостійно написані студентські нотатки. Завдання забороняє генерувати їх моделлю: перед здачею прочитайте відповідні RFC та специфікації, перепишіть нотатки власними словами, підтвердьте приклади, оновіть authorship і updated, після чого повторіть індексацію та оцінювання. Приклади маршрутів і RG-QA-01 — лише запропонований демонстраційний контракт, не фактичні маршрути магазину. 
Фактичні локальні результати: Chroma 1.5.9, 16 нотаток, 32 фрагменти; 21 тест; 12 позитивних і 2 позатематичні запити; hit@4=1.0, MRR=0.902778; локальний поріг 0.7619047164916992, 1 хибне прийняття; 10 контрольних запусків. HashEmbedder — лексичний тестовий компонент, а scripted policy — тестова заглушка, не Gemini. 
Хмарний ключ і доступ GitHub відсутні: повне порівняння Gemini, семантичне калібрування, Obsidian GUI/Graph view та GitHub push ще потрібно виконати. Граф у evidence побудовано програмно з фактичних вікі-посилань. Chroma browse відкрив TUI, але не завантажив записи; склад колекції перевірено Python API.

## Розгортання
Розпакувати lab02-knowledge.zip і kb-vault.zip у той самий каталог:
```
lab02-knowledge/
  kb-agent/
kb-vault/
```
На Windows установити Obsidian 1.12+ із https://obsidian.md/download, відкрити папку kb-vault як vault. У Settings → Files and links перевірити Use [[Wikilinks]], а у Core plugins → Templates вибрати _templates. Відкрити Graph view. На WSL встановити KB_VAULT на шлях /mnt/c/.../kb-vault.

```bash
cd lab02-knowledge/kb-agent
uv sync --locked
uv run pytest -q
uv run ruff check .
# Перевірка структури і повторення локального експерименту
KB_VAULT=../../kb-vault uv run python -m kb.indexer --check
uv run python -m eval.run_local --vault ../../kb-vault --out evidence
uv run python -m eval.citations --vault ../../kb-vault evidence/A_agent.json evidence/B_agent.json evidence/C_agent.json
```
Локальний режим створює Chroma в chroma_data/local-study; ''retro_study_hash'' є окремою колекцією. Результати вже збережено в evidence. Не плутати з Gemini-колекцією.

## Хмарний режим
Скопіювати .env.example в .env і встановити GEMINI_API_KEY у локальному редакторі, не передаючи ключ у чат або Git. Вказати актуальну доступну модель GEMINI_MODEL (у МВ вказано gemini-3.8-flash, її доступність не перевірено), KB_VAULT, EMBED_MODEL=gemini-embedding-001. 
```bash
uv run python -m kb.indexer
uv run python -m kb.indexer
uv run python -m kb.search "ETag та If-Match" --tag concurrency
uv run python -m eval.eval_retrieval
# За фактичними відстанями встановити KB_MAX_DISTANCE в .env.
uv run python main.py "Чим GET відрізняється від HEAD?" --mode agent
uv run python main.py "Чим GET відрізняється від HEAD?" --mode oneshot
uv run python main.py "Чим GET відрізняється від HEAD?" --mode rag
uv run python -m eval.run_cloud
```
Повторити після редагування/видалення нотатки на копії (щоб зберегти оригінал), перевірити chroma browse локально. Виконати оцінку фактичних 15 відповідей за шкалою 0–2, перевірити галюцинації, валідність посилань. Час та лічильники в traces/cloud/results.json. Не використовувати локальний поріг як перевірений поріг Gemini. Для іншої моделі/розмірності/chunk_chars створити нову колекцію, інакше EmbedderMismatch.
Просунутий режим: CHROMA_HOST і CHROMA_PORT дозволяють HttpClient, але перевірити доступність сервера локально. 

## Публікація
Репозиторій містить локальний коміт; у ZIP додається git bundle для відновлення історії (git clone lab02-knowledge.bundle lab02-knowledge-git). Оновити звіт, паспорт, скриншоти та власні нотатки після хмарного експерименту; git check-ignore -v kb-agent/.env kb-agent/chroma_data kb-agent/traces; git status; commit; створити GitHub-репозиторій та push зі свого акаунта.
