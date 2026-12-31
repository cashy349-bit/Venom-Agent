"""Exercise the shipped content scripts on an isolated fixture. The toolbar API is mocked."""

import os
from pathlib import Path
from playwright.sync_api import sync_playwright

path = Path(__file__).resolve().parents[1] / "VenomDive-Extension"
with sync_playwright() as pw:
    browser = pw.chromium.launch(
        timeout=20000,
        args=["--disable-gpu", "--disable-dev-shm-usage"],
        executable_path=os.getenv("QA_CHROMIUM") or None,
    )
    try:
        web = browser.new_page()
        errors = []
        web.set_default_timeout(4500)
        web.on("pageerror", lambda error: errors.append(str(error)))
        web.set_content("""<!doctype html>
        <style>body{padding:15px;min-height:2000px}</style>
        <h1>Product tour</h1><p>Some text</p>
        <label for="subject">Message title</label><input id="subject">
        <label for="pass">Password</label><input id="pass" type="password">
        <label for="pin">Verification code</label><input id="pin">
        <button id="go" onclick="window.clicked++">Preview</button>
        <button>Duplicate</button><button>Duplicate</button>
        """)
        web.evaluate("""()=>{
         const orig=Element.prototype.attachShadow
         Element.prototype.attachShadow=function(args){return window.root=orig.call(this,args)}
         window.clicked=0
         window.packets=[]
         window.chrome={
          runtime:{id:"fixture",getURL:s=>"chrome-extension://fixture/"+s,onMessage:{addListener:f=>window.receive=f}},
          action:{onClicked:{addListener:fn=>window.activate=fn}, setBadgeText:x=>window.badge=x.text,setTitle:x=>{}},
          scripting:{executeScript:async x=>{if(x.target.tabId!==22)throw Error();window.packets.push(x.files)}}
         }
         }""")
        web.add_script_tag(path=str(path / "launch.js"))
        web.evaluate("activate({id:99})")
        assert web.evaluate("window.badge") == "!"

        def activate():
            web.evaluate("activate({id:22})")
            names = web.evaluate("packets.pop()")
            assert names == ["dive.js", "activate.js"]
            for file in names:
                web.add_script_tag(path=str(path / file))

        def el(sel):
            return web.evaluate_handle("q=>root.querySelector(q)", sel).as_element()

        def send(value):
            x = el("input")
            x.fill(value)
            x.press("Enter")

        def message(value):
            web.wait_for_function(
                "v=>root.querySelector('.msg').textContent.includes(v)", arg=value
            )

        activate()
        assert web.evaluate("window.badge") == ""
        assert web.evaluate("root.querySelector('.guide').hidden")
        send("Targets")
        assert "Message title" in el(".panel").inner_text()
        assert "Password" not in el(".panel").inner_text()
        assert "Verification code" not in el(".panel").inner_text()
        send("Type Draft into Message title")
        assert web.input_value("#subject") == ""
        el(".yes").click()
        assert web.input_value("#subject") == "Draft"
        send("Click Duplicate")
        message("Multiple matches")
        send("Click Preview")
        web.evaluate("document.querySelector('#go').textContent='Changed'")
        el(".yes").click()
        message("page changed")
        assert web.evaluate("clicked") == 0
        send("Click Changed")
        web.keyboard.press("Escape")
        assert web.evaluate("root.querySelector('.action').hidden")
        send("Click Changed")
        el(".yes").click()
        assert web.evaluate("clicked") == 1
        send("Find Product tour")
        message("Found")
        send("Record")
        send("Click Changed")
        el(".yes").click()
        send("End record")
        message("1 commands ready")
        send("Replay")
        el(".yes").click()
        el(".yes").click()
        assert web.evaluate("clicked") == 3
        send('Fill {"Message title":"New subject"}')
        el(".yes").click()
        assert web.input_value("#subject") == "Draft"
        el(".yes").click()
        assert web.input_value("#subject") == "New subject"
        web.evaluate(
            """()=>{const b=document.createElement("button");b.textContent="Save";b.id="localSave";document.body.prepend(b)}"""
        )
        send("Translate es")
        message("translations")
        assert web.inner_text("#localSave").casefold() == "guardar"
        send("Original")
        assert web.inner_text("#localSave") == "Save"
        web.evaluate(
            """()=>{window.delivered=null;window.receive({op:"venomStep",address:location.href,cmd:"Show Message title"},{id:"fixture",url:chrome.runtime.getURL("tabs.html")},x=>window.delivered=x)}"""
        )
        message("Cross-tab step")
        assert web.evaluate("window.delivered") is None
        el(".yes").click()
        web.wait_for_function("()=>window.delivered===true")
        web.evaluate(
            """()=>{window.receive({op:"venomStep",address:location.href,cmd:"Click Changed"},{id:"fixture",url:chrome.runtime.getURL("tabs.html")},x=>window.delivered=x)}"""
        )
        message("Cross-tab step")
        web.keyboard.press("Escape")
        assert web.evaluate("window.delivered") is False
        assert web.evaluate("clicked") == 3
        send("Ghost Message title then Changed")
        message("Preview only")
        assert web.evaluate("clicked") == 3
        web.keyboard.press("Escape")
        send("Wait for Changed")
        message("Ready · Changed")
        send("Teach Launch")
        web.click("#go")
        el(".yes").click()
        message("Learned Launch")
        assert web.evaluate("clicked") == 3
        web.evaluate("document.querySelector('#go').textContent='Publish'")
        send("Click Launch")
        message("Choose a replacement")
        el(".panel button").click()
        assert web.evaluate("clicked") == 3
        el(".yes").click()
        assert web.evaluate("clicked") == 4
        send("Landmarks")
        assert "Product tour" in el(".panel").inner_text()
        el(".panel button").click()
        send("Next heading")
        message("h1 · Product tour")
        web.evaluate(
            """()=>{let t=document.createElement('table');t.innerHTML='<tr><th>Name</th></tr><tr><td>=1+1</td></tr>';document.body.prepend(t)}"""
        )
        send("Export table 1")
        with web.expect_download() as downloaded:
            el(".yes").click()
        import zipfile

        with zipfile.ZipFile(downloaded.value.path()) as wb:
            sheet = wb.read("xl/worksheets/sheet1.xml")
            assert b"=1+1" in sheet and b"<f>" not in sheet
        try:
            import openpyxl
        except ImportError:
            pass
        else:
            with open(downloaded.value.path(), "rb") as f:
                first = openpyxl.load_workbook(f).active
                assert first["A2"].value == "=1+1" and first["A2"].data_type == "s"
        send("Scroll bottom")
        web.wait_for_function("()=>window.scrollY>100")
        activate()
        assert not web.locator("[data-venom-dive]").count()
        web.goto((path / "tabs.html").resolve().as_uri())
        web.evaluate("""()=>{
          window.calls=[]; window.chrome={
           permissions:{request:async ()=>true},
           tabs:{query:async()=>[{url:'https://one.example/a',id:1},{url:'https://one.example/b',id:2},{url:'https://private.example/',id:3,incognito:true}],
             create:async ({url})=>calls.push(url),group:async ({tabIds})=>{calls.push(tabIds);return 1}},
           tabGroups:{update:async(i,obj)=>calls.push(obj.title)}
          }
        }""")
        web.click("#group")
        assert web.evaluate("calls") == [[1, 2], "one.example"]
        web.click("#save")
        web.get_by_text("Restore", exact=True).click()
        assert web.evaluate("calls.slice(2)") == [
            "https://one.example/a",
            "https://one.example/b",
        ]
        web.get_by_text("Delete", exact=True).click()
        assert not web.locator("#sessions article").count()
        web.evaluate("""()=>{window.actions=[];Object.assign(chrome.tabs,{
         getCurrent:async()=>({id:5,windowId:1}),get:async id=>({windowId:1,url:'https://one.example/'+(id===1?'a':'b')}),
         update:async()=>true,sendMessage:async(id,msg)=>{actions.push([id,msg.cmd]);return true}
        })}""")
        web.click("#load")
        for i, cmd in enumerate(["Show Title", "Wait ready"]):
            web.select_option("#sites", index=i)
            web.fill("#command", cmd)
            web.click("#append")
        web.select_option("#profile", "Research")
        assert web.locator("#flow li").count() == 0
        web.select_option("#profile", "Personal")
        assert web.locator("#flow li").count() == 2
        web.click("#runFlow")
        web.wait_for_function(
            "()=>document.querySelector('#progress').textContent.includes('All 2 steps')"
        )
        assert web.evaluate("actions") == [[1, "Show Title"], [2, "Wait ready"]]
        web.evaluate(
            "chrome.tabs.get=async()=>({url:'https://changed.example',windowId:1})"
        )
        web.click("#runFlow")
        web.wait_for_function(
            "()=>document.querySelector('#progress').textContent.includes('changed')"
        )
        assert len(web.evaluate("actions")) == 2
        assert not errors, errors
        print(
            "Extension content scripts passed. Toolbar and scripting APIs were simulated."
        )
    finally:
        browser.close()
