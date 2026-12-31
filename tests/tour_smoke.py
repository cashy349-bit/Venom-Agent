"""Run the guided exercises on the real local server with Playwright."""

from pathlib import Path
import os, signal, subprocess, sys
from playwright.sync_api import sync_playwright

width = int(os.getenv("VIEW", 1280))
height = 740 if width == 360 else 800


def exercise(browser, link):
    errors = []
    ctx = browser.new_context(viewport=dict(width=width, height=height))
    ctx.grant_permissions(["clipboard-read", "clipboard-write"])
    ctx.route("https://**/*", lambda route: route.abort())
    ctx.add_init_script(
        "\n const original = Element.prototype.attachShadow;\n Element.prototype.attachShadow=function(init){\n  const root=original.call(this,init);\n  if(this.hasAttribute('data-venom-dive')) window.testDive=root\n  return root\n }\n "
    )
    q = ctx.new_page()
    q.on("pageerror", lambda e: errors.append(str(e)))
    q.set_default_timeout(12000)

    def wait(s):
        q.locator(s).first.wait_for()

    def click(s):
        target = q.locator(s).first if isinstance(s, str) else s
        target.click()

    def step(i):
        wait('#vCoach[data-step="' + str(i - 1) + '"]')
        print("Step", i, flush=True)
        assert q.evaluate("document.documentElement.scrollWidth<=innerWidth+1")

    def settle():
        q.wait_for_timeout(130)

    def nextstep(i):
        click("#vNext")
        step(i)

    def inside(selector):
        q.wait_for_function(
            "s=>!!window.testDive?.querySelector(s)?.getClientRects().length",
            arg=selector,
        )
        return q.evaluate_handle("s=>testDive.querySelector(s)", selector).as_element()

    try:
        q.goto(link)
        step(1)
        q.reload()
        step(1)
        q.evaluate("document.fonts.ready")
        settle()
        click("#vTry")
        settle()
        click("[data-act=submit]")
        wait("#vState.good")
        assert "84" in q.inner_text(".result")
        settle()
        nextstep(2)
        settle()
        click("[data-act=os13Replay]")
        wait("#screen13")
        settle()
        click("#seek13")
        q.locator("#seek13").press("End")
        settle()
        nextstep(3)
        settle()
        click("#vTry")
        settle()
        click("[data-act=submit]")
        wait("#vState.good")
        settle()
        nextstep(4)
        wait("#vState.good")
        settle()
        nextstep(5)
        q.frame_locator("#frame13").locator("h1").wait_for()
        settle()
        q.select_option("#device13", index=3)
        wait("#vState.good")
        assert q.locator("#frame13").get_attribute("width") == "768"
        settle()
        nextstep(6)
        wait("#rings13 b")
        settle()
        click("#dock-fleet")
        wait("#space13")
        settle()
        box = q.locator("#space13")
        box.scroll_into_view_if_needed()
        rect = box.bounding_box()
        q.mouse.move(rect["x"] + 10, rect["y"] + 15)
        q.mouse.down()
        q.mouse.move(rect["x"] + 126, rect["y"] + 58, steps=14)
        q.mouse.up()
        settle()
        nextstep(7)
        wait("#flow12")
        settle()
        click("[data-act=hubDry]")
        wait("dialog[open]")
        q.wait_for_function(
            '()=>document.querySelector("#modal")?.textContent.includes("No commands")'
        )
        settle()
        click("[data-act=close]")
        settle()
        click("[data-act=hubExecute]")
        step(8)
        wait(".alert")
        assert "Reports/review.txt" in q.inner_text(".alert"), q.inner_text(".alert")[
            :200
        ]
        assert "294" in q.inner_text(".alert")
        settle()
        click("[data-act=control][data-v=approve]")
        wait("#vState.good")
        settle()
        click("#vTry")
        wait("dialog[open]")
        q.wait_for_function(
            '()=>document.querySelector("#modal")?.innerText.includes("294")||document.querySelector("#modal textarea")?.value.includes("294")'
        )
        settle()
        click("[data-act=close]")
        settle()
        nextstep(9)
        wait("#diveTitle")
        settle()
        click("#vTry")
        field = inside("input")
        settle()
        field.press("Enter")
        first = inside(".yes")
        settle()
        click(first)
        q.wait_for_function(
            "()=>testDive.querySelector('.yes')?.textContent.includes('Click once')"
        )
        settle()
        click(inside(".yes"))
        wait("#vState.good")
        settle()
        nextstep(10)
        wait("[data-act=hubIssue]")
        settle()
        click("[data-act=hubIssue]")
        wait("#secret12")
        assert (
            q.locator("#secret12").evaluate("n=>getComputedStyle(n).webkitTextSecurity")
            == "disc"
        )
        settle()
        click("[data-act=hubCopyKey]")
        key = q.input_value("#secret12")
        assert len(key) > 25
        settle()
        click("[data-act=close]")
        settle()
        nextstep(11)
        wait("#near13")
        settle()
        with ctx.expect_page() as popup:
            click("#vTry")
        companion = popup.value
        companion.on("pageerror", lambda e: errors.append(str(e)))
        companion.wait_for_selector("#token")
        companion.bring_to_front()
        companion.wait_for_timeout(100)
        companion.fill("#token", key)
        companion.click("#connect")
        companion.wait_for_function(
            "()=>document.querySelector('#status').innerText.includes('Connected')"
        )
        companion.wait_for_timeout(100)
        companion.locator("#prompt").press_sequentially("/calc 9*9", delay=2)
        companion.click("#send")
        companion.wait_for_timeout(650)
        companion.click("#refresh")
        companion.wait_for_function(
            "async()=>{await refresh();return document.querySelector('#jobs button')?.innerText.includes('DONE')}",
            polling=600,
        )
        companion.locator("#jobs button").first.click()
        companion.wait_for_selector("#result")
        assert "81" in companion.inner_text("#result")
        companion.wait_for_selector('#lesson[data-step="2"]')
        companion.close()
        q.bring_to_front()
        wait("#vState.good")
        settle()
        nextstep(12)
        settle()
        nextstep(13)
        settle()
        click("#vNext")
        wait("body.vFolded")
        click("#vHide")
        click("#vTry")
        step(1)
        assert not errors, errors
        print("Finished tour", width, errors, flush=True)
    except Exception:
        print(
            "Error on",
            (
                q.locator("#vCoach").get_attribute("data-step")
                if q.locator("#vCoach").count()
                else "load"
            ),
            errors,
            flush=True,
        )
        print(
            (
                q.inner_text("#vState")[:130]
                if q.locator("#vState").count()
                else "No guide"
            ),
            q.inner_text("#toast")[:120],
            flush=True,
        )
        raise
    finally:
        ctx.close()


if __name__ == "__main__":
    app = subprocess.Popen(
        [sys.executable, "-S", "start.py"],
        cwd=Path(__file__).resolve().parents[1],
        stdout=subprocess.PIPE,
        text=True,
        env=dict(
            os.environ,
            VENOM_HOME="/nonexistent/practice/ignore",
            OPENROUTER_MODELS="ignore-this",
        ),
    )
    try:
        link = next(line.strip() for line in app.stdout if line.startswith("http://"))
        assert "/?tour#" in link
        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                executable_path=os.getenv("QA_CHROMIUM") or None,
                args=["--disable-gpu", "--disable-dev-shm-usage"],
            )
            try:
                exercise(browser, link)
            finally:
                browser.close()
    finally:
        if app.poll() is None:
            if os.name == "nt":
                app.terminate()
            else:
                app.send_signal(signal.SIGINT)
        app.wait(10)
