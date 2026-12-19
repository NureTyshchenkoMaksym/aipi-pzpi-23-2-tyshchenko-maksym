"""Optional browser E2E; run after starting local Streamlit demo.
Requires Playwright and Chromium (CLI: playwright install chromium)."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

OUT=Path("evidence/screenshots")
def main():
    OUT.mkdir(exist_ok=True,parents=True)
    with sync_playwright() as p:
        executable=os.getenv("CHROMIUM_EXECUTABLE")
        args={"executable_path":executable} if executable else {}
        browser=p.chromium.launch(headless=True,args=["--no-sandbox"],**args)
        page=browser.new_page(viewport={"width":1440,"height":1050},device_scale_factor=1)
        page.goto(os.getenv("WORKBENCH_URL","http://127.0.0.1:8501"))
        expect(page.get_by_role("heading",name="Retro Garage · QA Workbench")).to_be_visible(timeout=40000)
        tab1=page.get_by_role("tab",name="База знань")
        expect(tab1).to_be_visible(timeout=30000)
        chat=page.get_by_placeholder("Наприклад: Параметри та пагінація каталогу")
        chat.fill("Помилки клієнта 400 401 403 404")
        chat.press("Enter")
        expect(page.get_by_text("Джерела Obsidian",exact=False).first).to_be_visible(timeout=30000)
        page.screenshot(path=str(OUT/"01_chat.png"))
        page.get_by_role("tab",name="Команда агентів").click()
        page.get_by_role("button",name="Запустити команду").click()
        expect(page.get_by_text("Статус: approved")).to_be_visible(timeout=30000)
        page.screenshot(path=str(OUT/"02_team.png"))
        save=page.get_by_role("button",name="Зберегти в Inbox")
        expect(save).to_be_disabled()
        save.scroll_into_view_if_needed()
        page.screenshot(path=str(OUT/"03_hitl_blocked.png"))
        page.get_by_role("checkbox").check()
        expect(save).to_be_enabled()
        with page.expect_download() as dl:
            page.get_by_role("button",name="Експорт CSV для TestRail").click()
        assert dl.value.suggested_filename=="retro-garage-testrail.csv"
        save.click()
        expect(page.get_by_text("Збережено: Inbox/",exact=False)).to_be_visible()
        page.screenshot(path=str(OUT/"04_hitl_saved.png"))
        page.get_by_role("tab",name="Історія і метрики").click()
        expect(page.get_by_role("heading",name="Журнал запусків")).to_be_visible()
        page.screenshot(path=str(OUT/"05_history.png"))
        browser.close()
    print("Browser E2E: PASS (chat, agent run, CSV download, HITL, history)")
if __name__=="__main__": main()
