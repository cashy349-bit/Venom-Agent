"""Run two isolated mobile clients against the real local companion and mission worker."""

import os, sys, tempfile, threading
from pathlib import Path
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
with tempfile.TemporaryDirectory() as home, sync_playwright() as pw:
    os.environ.update(
        VENOM_HOME=home,
        COMPANION_PORT="0",
        TELEGRAM_TOKEN="",
        TELEGRAM_LISTEN="0",
        TELEGRAM_OWNER="",
        VAULT_KEYS="",
        BACKUP_DAYS="0",
        DISABLE_TOOLS="",
        OPENROUTER_MODELS="",
        OLLAMA_MODELS="",
        MODEL_IDS="",
    )
    from venom import store as db, bridge, engine

    db.init()
    with ThreadingHTTPServer(("127.0.0.1", 0), bridge.Handler) as http:
        work = None
        threading.Thread(target=http.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(
            timeout=20000,
            executable_path=os.getenv("QA_CHROMIUM") or None,
            args=["--disable-gpu", "--disable-dev-shm-usage"],
        )
        errors = []
        try:
            url = "http://127.0.0.1:" + str(http.server_port)

            def mobile(name):
                page = browser.new_page(viewport={"width": 360, "height": 740})
                page.set_default_timeout(10000)
                page.on("pageerror", lambda ex: errors.append(str(ex)))
                page.route("https://**/*", lambda route: route.abort())
                page.goto(url)
                assert page.locator("#result").is_hidden()
                page.fill("#token", bridge.issue(1, name, sorted(bridge.ALLOWED)))
                page.click("#connect")
                page.wait_for_function(
                    "()=>document.querySelector('#status').textContent.includes('Connected')"
                )
                return page

            a = mobile("Phone")
            b = mobile("Tablet")
            a.fill("#prompt", "/calc 6*7")
            a.click("#send")
            a.wait_for_selector("#jobs button")
            b.click("#refresh")
            b.wait_for_selector("#jobs button")
            b.click("#jobs button")
            b.wait_for_selector("#result")
            assert b.inner_text("#result").strip() == "queued"
            work = engine.start()
            b.wait_for_function(
                "()=>document.querySelector('#result').textContent.trim()==='6*7 = 42'"
            )
            b.wait_for_function(
                "()=>document.querySelector('#jobs button')?.innerText.includes('DONE')"
            )
            a.fill("#prompt", "Review the output")
            a.click("#hand")
            a.wait_for_selector("#feed article")
            b.click("#refresh")
            b.wait_for_selector("#feed article")
            assert "Review the output" in b.inner_text("#feed")
            for page in (a, b):
                page.locator("details summary").first.click()
            a.fill("#prompt", "Shared text")
            a.click("#clip")
            a.wait_for_function("()=>document.querySelector('#prompt').value===''")
            b.click("#paste")
            b.wait_for_function(
                "()=>document.querySelector('#prompt').value==='Shared text'"
            )
            for page in (a, b):
                page.click("#collab summary")
            a.once("dialog", lambda d: d.accept("Attach a cost report"))
            a.click("#canvas")
            b.wait_for_function(
                "()=>document.querySelector('#canvas').innerText.includes('Attach a cost report')"
            )
            assert not errors, errors
            print(
                "Two mobile web clients passed mission submission, result, handoff, clipboard and shared canvas checks."
            )
        finally:
            browser.close()
            if work is not None:
                work.set()
            http.shutdown()
