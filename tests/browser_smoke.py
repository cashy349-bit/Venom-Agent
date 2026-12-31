"""Optional local UI check. Uses a temporary SQLite database and no external service."""

from pathlib import Path
import os, tempfile, subprocess, sys
from playwright.sync_api import sync_playwright

base = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp, sync_playwright() as playwright:
    env = dict(
        os.environ,
        VENOM_HOME=tmp,
        VAULT_KEYS="",
        MODEL_IDS="",
        OLLAMA_MODELS="",
        OPENROUTER_MODELS="",
        DISABLE_TOOLS="",
        BACKUP_DAYS="0",
        COMPANION_PORT="0",
        TELEGRAM_LISTEN="0",
        TRAY="0",
        GLOBAL_KEYS="0",
    )
    app = subprocess.Popen(
        [sys.executable, "run.py", "--no-browser", "--port", "0"],
        cwd=base,
        env=env,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        url = next(line.strip() for line in app.stdout if line.startswith("http://"))
        browser = playwright.chromium.launch(
            executable_path=os.getenv("QA_CHROMIUM") or None,
            timeout=20000,
            args=["--disable-gpu", "--disable-dev-shm-usage"],
        )
        q = browser.new_page(viewport={"width": 1280, "height": 800})
        q.set_default_timeout(12000)
        errors = []
        q.on("pageerror", lambda e: errors.append(str(e)))
        q.goto(url)

        def click(selector):
            q.locator(selector).first.click()

        def act(action, value=None):
            click(f'[data-act="{action}"]' + (f'[data-v="{value}"]' if value else ""))

        def wait(selector):
            q.locator(selector).first.wait_for()

        act("starter", "sample")
        wait(".tag.done")
        assert "Conversion" in q.inner_text(".result")
        act("go", "files")
        act("view")
        q.fill("#editor", "replacement")
        act("saveFile")
        act("versions")
        act("restore")
        wait(".pagehead")
        act("go", "memory")
        act("memory")
        q.fill("#body", "I prefer practical examples.")
        act("saveNote")
        wait(".result")
        act("graph")
        wait("#graphCanvas")
        act("close")
        act("go", "agents")
        act("clone", "Atlas")
        q.fill("#roleName", "Custom")
        act("saveRole")
        wait('[data-v="Custom"]')
        act("go", "automations")
        act("buildFlow")
        act("loadFlow")
        act("submit")
        wait(".tag.done")
        act("scheduleRun")
        act("saveSchedule")
        wait('[data-act="runNow"]')
        act("toggle")
        wait(".tag.off")
        act("go", "board")
        act("addTask")
        q.fill("#taskTitle", "Test app")
        act("saveTask")
        act("forwardTask")
        wait('[aria-label="Complete"]')
        act("forwardTask")
        wait('[aria-label="Return to queue"]')
        act("new")
        q.fill("#prompt", "/workflow prepare a project brief then save as HTML")
        act("submit")
        act("draftWorkflow")
        wait("#pipe")
        act("close")
        act("go", "tools")
        act("go", "coverage")
        wait("#find")
        q.fill("#find", "300. Persistent")
        wait("#items .tile:visible")
        act("new")
        q.fill("#prompt", "/telegram This request must remain unapproved")
        act("submit")
        wait(".tag.waiting")
        act("control", "cancel")
        wait(".tag.cancelled")
        q.set_viewport_size({"width": 360, "height": 760})
        click("#top [data-act=menu]")
        act("new")
        q.fill("#prompt", "/calc 15*17")
        act("submit")
        wait(".tag.done")
        assert "255" in q.inner_text(".result")
        click("#top [data-act=menu]")
        act("go", "settings")
        act("tab", "Usage")
        assert not errors, errors
        browser.close()
        print("Browser checks passed at desktop and phone widths.")
    finally:
        app.terminate()
        app.wait(timeout=10)
