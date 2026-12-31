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

        def hub(section=None):
            if section:
                act("hubTab", section)
            else:
                act("go", "hub")
            wait(".hubGrid")

        def shot(name):
            if os.getenv("VENOM_SHOTS"):
                q.screenshot(
                    path=os.path.join(os.environ["VENOM_SHOTS"], name + ".png")
                )

        hub()
        shot("overview")
        act("hubWheel")
        wait(".wheel12")
        click(".wheel12 [data-v=Master]")
        wait("#flow12")
        act("hubDry")
        wait("dialog[open]")
        assert "No commands" in q.inner_text("#modal")
        act("close")
        act("hubExecute")
        wait(".tag.waiting")
        act("control", "approve")
        wait(".tag.done")
        assert "294" in q.inner_text(".result")
        hub()
        hub("Code")
        act("hubSaveSource")
        q.wait_for_function("()=>window.hubSource.id>0")
        act("hubRefactor")
        q.fill("#old12", "add")
        q.fill("#new12", "combine")
        act("hubPreview")
        wait("[data-act=hubApply]")
        act("hubApply")
        wait("#edit12")
        q.wait_for_function(
            "()=>document.querySelector('#source12')?.textContent.includes('app.py')"
        )
        act("hubMock")
        wait(".code12")
        mockurl = q.inner_text(".code12")
        assert q.request.get(mockurl).json()["ready"]
        act("close")
        hub("Quality")
        act("hubCart")
        wait("dialog[open]")
        assert "WELCOME" in q.inner_text("#modal")
        act("close")
        hub("Knowledge")
        act("memory")
        q.fill("#body", "Region = South")
        q.fill("#memorySource12", "Team")
        act("saveNote")
        wait(".note12")
        act("hubRevs")
        wait("dialog[open]")
        assert "Team" in q.inner_text("#modal")
        act("close")
        hub("Devices")
        act("hubIssue")
        wait("#secret12")
        assert len(q.input_value("#secret12")) > 25
        act("close")
        hub("Canvas")
        wait("#room12")
        q.once("dialog", lambda d: d.accept("document notes"))
        click("#room12")
        wait(".pin12")
        hub("Workspace")
        act("hubSnapshot")
        wait("[data-act=hubRestore]")
        hub("Media")
        act("hubCommand", "storyboard")
        act("submit")
        wait(".tag.done")
        wait("[data-act=view]")
        hub()
        hub("Privacy")
        wait("#budget12")
        hub("Overview")
        q.wait_for_timeout(300)
        shot("studio12")
        q.set_viewport_size({"width": 360, "height": 760})
        for k in [
            "Overview",
            "Master",
            "Quality",
            "Code",
            "Media",
            "Knowledge",
            "Devices",
            "Canvas",
            "Workspace",
            "Privacy",
        ]:
            act("hubTab", k)
            q.wait_for_function(
                "k=>document.querySelector('.hubNav .on')?.dataset.v===k", arg=k
            )
            if k == "Master":
                shot("mobile12")
            assert q.evaluate("document.querySelector('#main').scrollWidth<=360"), k
        q.set_viewport_size({"width": 1280, "height": 800})
        act("hubTab", "Privacy")
        wait("[data-act=hubLock]")
        act("hubLock")
        wait("#key")
        assert q.evaluate("!sessionStorage.getItem('venom')")
        q.goto(url.replace("/#", "/?dive=1#"))
        wait("#diveTitle")
        wait("[data-venom-dive]")
        assert not errors, errors
        print(
            "Studio workflow, preview, file edit, memory, companion, creative tools and 10 mobile panels passed."
        )
        browser.close()
    except Exception:
        print("Page errors", errors)
        print(q.inner_text("#toast"), q.inner_text("#modal")[:400])
        if os.getenv("VENOM_SHOTS"):
            q.screenshot(path=os.path.join(os.environ["VENOM_SHOTS"], "err12.png"))
        raise
    finally:
        app.terminate()
        app.wait(timeout=10)
