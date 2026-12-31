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
        q.add_init_script("""
        const original = Element.prototype.attachShadow
        Element.prototype.attachShadow=function(init){
          const root=original.call(this,init)
          if(this.hasAttribute('data-venom-dive')) window.testDive=root
          return root
        }
        """)
        q.goto(url)

        def click(selector):
            q.locator(selector).first.click()

        def act(action, value=None):
            click(f'[data-act="{action}"]' + (f'[data-v="{value}"]' if value else ""))

        def wait(selector):
            q.locator(selector).first.wait_for()

        def inside(selector):
            q.wait_for_function(
                "s=>!!window.testDive?.querySelector(s)?.getClientRects().length",
                arg=selector,
            )
            return q.evaluate_handle(
                "s=>window.testDive.querySelector(s)", selector
            ).as_element()

        def command(line):
            field = inside("input")
            field.fill(line)
            field.press("Enter")
            q.wait_for_timeout(80)

        def message(text):
            q.wait_for_function(
                "s=>window.testDive.querySelector('.msg').textContent.includes(s)",
                arg=text,
                timeout=3000,
            )

        def hidden(selector):
            return q.evaluate(
                "s=>window.testDive.querySelector(s).getClientRects().length===0",
                selector,
            )

        def snap(name):
            if os.getenv("VENOM_SHOTS"):
                q.screenshot(
                    path=str(Path(os.environ["VENOM_SHOTS"]) / (name + ".png"))
                )

        act("go", "dive")
        wait("#diveTitle")
        q.evaluate("document.fonts.ready")
        snap("studio")
        act("diveToggle")
        command("Show Title")
        message("Highlighted Title")
        snap("point")
        command("Type Launch plan into Title")
        message("Replace the text")
        assert q.input_value("#diveTitle") == ""
        inside(".yes").evaluate("(b)=>b.click()")
        assert q.input_value("#diveTitle") == ""
        q.fill("#diveTitle", "New manual change")
        inside(".yes").click()
        message("page changed")
        assert q.input_value("#diveTitle") == "New manual change"
        command("Type Launch plan into Title")
        inside(".yes").click()
        message("Updated Title")
        assert q.input_value("#diveTitle") == "Launch plan"
        inside(".undo").click()
        inside(".yes").click()
        assert q.input_value("#diveTitle") == "New manual change"
        command("Type Launch plan into Title then Click Save note")
        inside(".yes").click()
        message("Click “Save note”")
        assert "Saved" not in q.inner_text("#diveSaved")
        inside(".yes").click()
        q.wait_for_function(
            "()=>document.querySelector('#diveSaved').textContent==='Saved to Files'"
        )
        command("Click Save note")
        inside(".pause").click()
        assert hidden(".yes")
        inside(".pause").click()
        command("Find my settings")
        message("Highlighted Settings")
        command("Where are my files?")
        message("Highlighted Files")
        command("Write a note")
        message("Highlighted Note")
        command("Show Files")
        message("Highlighted Files")
        inside(".mini").click()
        assert hidden("input")
        inside(".mini").click()
        command("Run /calc 6 * 7")
        inside(".yes").click()
        wait(".tag.done")
        assert "42" in q.inner_text(".result")
        q.keyboard.press("Escape")
        q.keyboard.press("Escape")
        assert not q.locator("[data-venom-dive]").count()
        act("go", "files")
        assert "Launch plan.md" in q.inner_text("#main")
        act("go", "dive")
        q.evaluate("""
        () => {
         const c=document.createElement('canvas'); c.width=600; c.height=260
         const x=c.getContext('2d'); x.fillStyle='#416374'; x.fillRect(0,0,600,260)
         Object.defineProperty(navigator.mediaDevices,'getDisplayMedia',{value:async()=>{
          window.testStream=c.captureStream(10)
          setTimeout(()=>x.fillRect(0,0,600,260),100)
          return window.testStream
         }})
        }""")
        act("diveShare")
        q.wait_for_function("()=>document.querySelector('#diveVideo').videoWidth===600")
        act("diveFreeze")
        assert q.evaluate("testStream.getTracks().every(t=>t.readyState==='ended')")
        click("#diveCanvas")
        assert q.evaluate("diveMarks.length===1")
        act("diveClear")
        assert q.evaluate("diveMarks.length===0")
        act("diveMask")
        q.locator("#diveCanvas").click(position={"x": 10, "y": 10})
        q.locator("#diveCanvas").click(position={"x": 100, "y": 65})
        act("diveClear")
        assert (
            q.evaluate("diveShot.getContext('2d').getImageData(22,22,1,1).data[0]") == 5
        )
        act("diveVision")
        wait("dialog[open]")
        act("close")
        wait('.att [data-act="remove"]')
        assert "frame-" in q.inner_text(".att")
        act("new")
        act("mode")
        act("useMode", "Independent")
        q.fill("#prompt", "/calc 12*3\n/unknown\n/calc 5*6")
        act("submit")
        wait(".tag.partial")
        act("fixSteps")
        assert q.input_value("#prompt") == "/unknown"
        act("go", "dive")
        q.set_viewport_size({"width": 360, "height": 760})
        q.wait_for_function(
            "()=>getComputedStyle(document.querySelector('#toast')).opacity==='0'"
        )
        snap("mobile")
        assert q.evaluate("document.querySelector('#main').scrollWidth <= 360")
        q.keyboard.press("Alt+v")
        command("Type review into Title")
        snap("phonecontroller")
        inside(".yes").click()
        message("Updated Title")
        assert q.input_value("#diveTitle") == "review"
        inside(".stop").click()
        assert not errors, errors
        browser.close()
        print(
            "VenomDive desktop, mobile layout, command, consent, recovery and mock screen checks passed."
        )
    except Exception:
        print("Page errors", errors)
        print(q.evaluate("window.testDive?.querySelector('.msg')?.textContent"))
        print(q.inner_text("#toast"))
        snap("error")
        raise
    finally:
        app.terminate()
        app.wait(timeout=10)
