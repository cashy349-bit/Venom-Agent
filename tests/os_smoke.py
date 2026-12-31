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

        def dock(k):
            click("#dock-" + k)
            wait("#win13-" + k)

        def pane(k):
            return "#win13-" + k + " .content13"

        def kill(k):
            act("os13Close", k)
            assert q.locator("#win13-" + k).count() == 0

        q.fill("#prompt", "Compare this spreadsheet with the latest figures")
        act("os13Review")
        wait("#modal .box13")
        assert "Attach the material" in q.inner_text("#modal")
        act("close")
        q.fill("#prompt", "/calc 7*8")
        act("submit")
        wait(".rungrid .done")
        act("os13Inspect")
        wait("#modal .box13")
        act("close")
        act("os13Replay")
        wait("#screen13")
        q.locator("#seek13").press("End")
        assert "End of recorded" in q.inner_text("#screen13")
        kill("movie")
        wait("#rings13 b")
        shot("desktop")
        assert q.locator(".dock13").evaluate("x=>x.scrollWidth<=x.clientWidth+1")
        act("os13Island")
        wait("#island13")
        assert "/calc" in q.inner_text("#island13")
        act("close")
        dock("mind")
        q.fill("#terms13", "QA = Quality assurance")
        act("os13Prefs")
        q.wait_for_function(
            "()=>document.querySelector('#toast').textContent.includes('Preferences saved')"
        )
        kill("mind")
        dock("mind")
        assert "Quality assurance" in q.input_value("#terms13")
        act("os13Min", "mind")
        assert not q.locator("#win13-mind").is_visible()
        dock("build")
        wait("#win13-build .box13")
        assert "Release readiness" in q.inner_text("#win13-build")
        act("os13Max", "build")
        act("os13Max", "build")
        kill("build")
        dock("mind")
        kill("mind")
        q.evaluate(
            """async()=>{await api('save',{name:'sample.html',text:'<h2>Initial</h2>'});await refresh()}"""
        )
        dock("preview")
        q.frame_locator("#frame13").get_by_text("Initial").wait_for()
        q.evaluate(
            """async()=>{await api('save',{name:'sample.html',text:'<h2>Revision</h2>'});await refresh();await OS13.tick()}"""
        )
        q.frame_locator("#frame13").get_by_text("Revision").wait_for()
        q.select_option("#device13", index=3)
        assert q.locator("#frame13").get_attribute("width") == "768"
        q.fill(
            "#markup13",
            '<h1>Phone</h1><script>top.hacked=1</script><img src="https://invalid.test/a"><a href="http://invalid.test">link</a>',
        )
        frame = q.frame_locator("#frame13")
        frame.locator("h1").wait_for()
        assert not frame.locator("script,[href],[src]").count()
        assert not q.evaluate("window.hacked")
        dock("monitor")
        assert q.locator("#win13-preview").is_visible()
        bar = q.locator("#win13-monitor header").bounding_box()
        q.mouse.move(bar["x"] + 50, bar["y"] + 14)
        q.mouse.down()
        q.mouse.move(bar["x"] + 120, bar["y"] + 35, steps=5)
        q.mouse.up()
        assert q.locator("#win13-monitor").bounding_box()["x"] > bar["x"] + 40
        q.evaluate(
            "()=>{const c=document.createElement('canvas'); window.share=c.captureStream(5); Object.defineProperty(navigator.mediaDevices,'getDisplayMedia',{value:async()=>share})}"
        )
        act("os13Watch")
        q.wait_for_function("()=>document.getElementById('watch13').srcObject")
        kill("monitor")
        assert q.evaluate("share.getTracks()[0].readyState") == "ended"
        kill("preview")
        assert "play() request" not in q.inner_text("#toast")
        dock("devices")
        act("os13QR")
        wait("#code13 canvas")
        assert q.locator("#code13 canvas").evaluate("c=>c.width") > 300
        kill("devices")
        dock("fleet")
        wait(".node13")
        q.locator("#space13").press("ArrowRight")
        q.locator(".node13").first.click()
        shot("agents")
        kill("fleet")
        dock("style")
        act("os13Preset", "1")
        assert q.evaluate("localStorage.getItem('va.accent')") == "#c4adff"
        with q.expect_download() as promise:
            act("os13Export")
        q.set_input_files("#import13", str(promise.value.path()))
        q.fill("#launchName13", "Welcome Venom")
        act("os13Intro")
        wait("#intro13")
        click("#intro13")
        q.check("#osOn13")
        act("os13Boot")
        q.reload()
        wait("#rings13 b")
        q.set_viewport_size({"width": 360, "height": 740})
        shot("phone")
        assert q.locator(".dock13").evaluate("x=>x.scrollWidth<=x.clientWidth+1")
        for k in [
            "mind",
            "build",
            "preview",
            "monitor",
            "fleet",
            "devices",
            "movie",
            "style",
        ]:
            dock(k)
            q.wait_for_timeout(120)
            assert q.locator(pane(k)).evaluate("x=>x.scrollWidth<=x.clientWidth+1"), k
            kill(k)
        assert not errors, errors
        print(
            "OS desktop, mobile, intelligence, replay, theme, QR, graph, simulated tab capture and isolated preview passed."
        )
        browser.close()
    except Exception:
        print(errors, q.inner_text("#toast")[:180])
        shot("err13")
        raise
    finally:
        app.terminate()
        app.wait(timeout=10)
