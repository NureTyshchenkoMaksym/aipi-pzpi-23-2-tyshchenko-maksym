from pathlib import Path
from streamlit.testing.v1 import AppTest
import pytest

ROOT=Path(__file__).resolve().parents[1]

@pytest.fixture
def ui(tmp_path,monkeypatch):
    monkeypatch.setenv("WORKBENCH_MODE","demo")
    monkeypatch.setenv("WORKBENCH_RUNTIME",str(tmp_path))
    at=AppTest.from_file(str(ROOT/"streamlit_app.py"),default_timeout=40).run()
    assert not at.exception
    return at

def test_tabs(ui):
    assert [t.label for t in ui.tabs]==["База знань","Команда агентів","Історія і метрики"]

def test_ui_chat(ui):
    ui.chat_input[0].set_value("Помилки клієнта 400 401 403 404").run()
    assert not ui.exception and len(ui.chat_message)==2
    assert any("Джерела Obsidian" in e.label for e in ui.expander)

def test_ui_team_and_hitl(ui):
    next(b for b in ui.button if b.label=="Запустити команду").click().run()
    assert not ui.exception
    save=next(b for b in ui.button if b.label=="Зберегти в Inbox")
    assert save.disabled
    ui.checkbox[0].check().run()
    assert not next(b for b in ui.button if b.label=="Зберегти в Inbox").disabled
    next(b for b in ui.button if b.label=="Зберегти в Inbox").click().run()
    assert any("Збережено: Inbox/" in s.value for s in ui.success)
    assert not ui.exception

def test_ui_missing_key(monkeypatch,tmp_path):
    monkeypatch.setenv("WORKBENCH_MODE","cloud")
    monkeypatch.setenv("WORKBENCH_RUNTIME",str(tmp_path))
    monkeypatch.delenv("GEMINI_API_KEY",raising=False)
    at=AppTest.from_file(str(ROOT/"streamlit_app.py")).run()
    assert not at.exception and any("GEMINI_API_KEY" in w.value for w in at.warning)
