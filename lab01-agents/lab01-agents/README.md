# Lab 01 — Retro Garage HTTP agent

Тищенко Максим Владиславович, ПЗПІ-23-2, ХНУРЕ. Варіант 8 (методи HTTP), зв'язок з тестуванням інтернет-магазину Retro Garage. Приклади API гіпотетичні.

## Проєкти
- `manual-agent` — власний Observe–Reason–Act–Evaluate, Gemini API, one-shot, валідатор, диспетчер, JSON-трасування, контрольні сценарії.
- `adk-agent` — Google ADK, Agent/App, ті самі детерміновані інструменти, InMemoryRunner.
- `evidence` — фактичні локальні журнали, 10 трас і результати, сценарії відмов. Контрольна модель ScriptedLlm є тестовою заглушкою, не LLM; offline не є порівнянням якості Gemini.
- `experiments.json`, `run_experiment.py` — 5 однакових запитів і запуск 15 комбінацій.
- `AGENT-CARD.md` — паспорт агента.

## Середовище та локальні перевірки
Python 3.12, uv, Git. На Windows використовуйте WSL2 Ubuntu та VS Code WSL; у середовищі виконання використано Linux.

```bash
cd manual-agent
uv sync --locked
uv run pytest
uv run ruff check .
uv run python main.py "Порівняй GET і POST" --mode offline --methods get post
cd ../adk-agent
uv sync --locked
uv run pytest
uv run ruff check .
uv run python run_agent.py "Порівняй GET і POST" --offline --methods get post
cd ..
uv run --no-project python run_experiment.py
```

Перевірка CLI (локальна): `uv tool install google-agents-cli`; у adk-agent:
`agents-cli lint --skip-codespell --skip-ty` (Ruff + форматування).

## Завершення хмарного експерименту
1. У кожному каталозі проєкту скопіюйте `.env.example` в `.env`, у локальному редакторі впишіть ключ Google AI Studio. НЕ передавайте його в чат і не зберігайте в Git. У змінній GEMINI_MODEL вкажіть модель Gemini, доступну вашому акаунту; методичка вказує gemini-3.8-flash (доступність не перевірена).
2. Перевірте `git check-ignore -v manual-agent/.env adk-agent/.env`.
3. У manual-agent: `uv run python main.py "Порівняй GET і POST" --mode agent`; `uv run python main.py "Порівняй GET і POST" --mode oneshot`.
4. В adk-agent: `uv run python run_agent.py "Порівняй GET і POST"`; для необхідних скриншотів методички: `agents-cli playground` та `agents-cli run "Порівняй GET і POST"`. Якщо CLI потребує додаткових параметрів авторизації, налаштуйте їх у своєму середовищі згідно з офіційною документацією. Повторіть загальний запит, один метод, порівняння і невідомий метод.
5. У корені: `uv run --no-project python run_experiment.py --cloud`. Правильність (0–2), обґрунтованість, галюцинації оцініть за фактичними відповідями і RFC; результати записуються у evidence/cloud/results.json. Помилки мають статус ERROR.
6. Оновіть звіт і додайте власні скриншоти, виконайте git status, commit, створіть GitHub-репозиторій lab01-agents і push зі свого авторизованого акаунта. ZIP не містить .git, тому після розпакування ініціалізуйте Git повторно або використовуйте Git bundle з архіву.
 
Локальний каркас створено вручну, оскільки CLI create вимагав хмарну авторизацію. Gemini, Playground, agents-cli run і публікація GitHub не здійснювалися. Секретів у пакеті немає. Не видавайте контрольні дії за виклики LLM.

## Джерела
- RFC 9110, §§9.2–9.3: https://www.rfc-editor.org/rfc/rfc9110.html#section-9
- RFC 5789, §2: https://www.rfc-editor.org/rfc/rfc5789.html#section-2
- Google ADK: https://google.github.io/adk-docs/
- Agents CLI: https://docs.cloud.google.com/agents/agents-cli
