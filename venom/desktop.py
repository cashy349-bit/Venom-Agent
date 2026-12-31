"""Explicit local extensions, separated from the language model action set."""

import json
import os
import time
import re
import subprocess
from pathlib import Path
from . import config as c, store as db
from .tools import tool
from .connections import service


def discover():
    if c.env("OLLAMA_URL", "http://127.0.0.1:11434/v1") != "http://127.0.0.1:11434/v1":
        raise ValueError(
            "Discovery only supports the default local Ollama endpoint. Configure OLLAMA_MODELS instead."
        )
    names = []
    result = service("http://127.0.0.1:11434/api/tags", timeout=5)
    for row in result.get("models", [])[:100]:
        model = row.get("name", "")
        if re.fullmatch(r"[\w:./-]{1,150}", model):
            alias = "Ollama / " + model
            c.MODELS[alias] = ("http://127.0.0.1:11434/v1", model, "")
            names.append(alias)
    return names


@tool(
    "pull",
    "Download an Ollama model on this device by ID. May use several GB.",
    True,
    False,
)
def pull(ctx, a):
    if (
        not re.fullmatch(r"[\w][\w:./-]{0,140}", a)
        or ".." in a
        or a.endswith(("-cloud", ":cloud"))
    ):
        raise ValueError("Enter an Ollama model ID.")
    body = service(
        "http://127.0.0.1:11434/api/pull", {"model": a, "stream": False}, timeout=1800
    )
    if body.get("status") != "success":
        raise ValueError("Ollama did not confirm the download.")
    names = discover()
    return (
        "Model installed locally. Click Discover Ollama in Settings to refresh the selector.\n"
        + "\n".join(names)
    )


@tool(
    "open",
    "Launch a named application from your APPS_JSON list. No arguments accepted.",
    True,
    False,
)
def launch(ctx, a):
    apps = json.loads(c.env("APPS_JSON", "{}"))
    if not a or a not in apps:
        raise ValueError("Choose an app name from the trusted APPS_JSON list.")
    binary = Path(apps[a])
    if (
        not binary.is_absolute()
        or not binary.is_file()
        or binary.suffix.lower() in (".bat", ".cmd", ".ps1", ".sh")
    ):
        raise ValueError(
            "Use an absolute path to an executable, without arguments or shell scripts."
        )
    keep = (
        "PATH",
        "HOME",
        "DISPLAY",
        "WAYLAND_DISPLAY",
        "XDG_RUNTIME_DIR",
        "USERPROFILE",
        "SystemRoot",
        "TEMP",
        "TMP",
        "APPDATA",
        "LOCALAPPDATA",
        "LANG",
    )
    proc = subprocess.Popen(
        [str(binary)],
        env={k: os.environ[k] for k in keep if k in os.environ},
        cwd=str(Path.home()),
        shell=False,
    )
    return f"Launched {a} · process {proc.pid}."


@tool(
    "telemetry",
    "Read CPU, RAM, disk and system uptime with optional psutil",
    False,
    False,
)
def telemetry(ctx, a):
    import psutil

    return f"CPU {psutil.cpu_percent(.3)}% · {psutil.cpu_count()} threads\nMemory {psutil.virtual_memory().percent}%\nWorkspace disk {psutil.disk_usage(c.HOME).percent}%\nUptime {(time.time()-psutil.boot_time())/3600:.1f} hours"


@tool(
    "browser",
    "Test attached HTML in isolated Chromium. JSON steps support fill, click, press, assert, screenshot and wait.",
    True,
    False,
)
def browser(ctx, a):
    from playwright.sync_api import sync_playwright

    f = ctx.first()
    if not f["name"].lower().endswith((".htm", ".html")):
        raise ValueError("Attach one self-contained HTML file.")
    steps = json.loads(a or '[["screenshot"]]')
    if not isinstance(steps, list) or len(steps) > 20:
        raise ValueError("Use up to 20 JSON steps.")
    reports = []
    with sync_playwright() as pw:
        kwargs = {"chromium_sandbox": True, "headless": True}
        if c.env("BROWSER_PATH"):
            kwargs["executable_path"] = c.env("BROWSER_PATH")
        driver = pw.chromium.launch(**kwargs)
        try:
            page = driver.new_page(
                viewport={"width": 1280, "height": 768},
                offline=True,
                service_workers="block",
                accept_downloads=False,
            )
            page.context.route("**/*", lambda r: r.abort())
            page.set_default_timeout(4000)
            page.set_content(f["data"].decode("utf-8"), wait_until="domcontentloaded")
            for i, vals in enumerate(steps):
                if db.job(ctx.p, ctx.id)["status"] != "running":
                    raise ValueError("Browser paused or stopped.")
                op, *args = vals
                if op == "fill":
                    page.locator(args[0]).fill(args[1])
                elif op == "click":
                    page.locator(args[0]).click()
                elif op == "press":
                    page.keyboard.press(args[0])
                elif op == "assert":
                    page.get_by_text(args[0]).first.wait_for(state="visible")
                elif op == "wait":
                    page.wait_for_timeout(min(1500, max(1, int(args[0]))))
                elif op == "screenshot":
                    ctx.output(f"browser-{i+1}.png", page.screenshot())
                else:
                    raise ValueError("Unsupported browser step.")
                ctx.log("Browser", f"{i+1} · {op} succeeded")
                reports.append(f"{i+1} · {op} passed")
            return (
                "\n".join(reports) + "\n\n" + page.locator("body").inner_text()[:5000]
            )
        finally:
            driver.close()


@tool(
    "calendar",
    "Check an attached CSV calendar for conflicts. Use title,start,end and ISO local dates.",
)
def calendar(ctx, a):
    import datetime, csv, io
    from .tools import extract

    rows = list(csv.DictReader(io.StringIO(extract(ctx.first()))))
    events = []
    for r in rows[:2000]:
        st = datetime.datetime.fromisoformat(r["start"])
        end = datetime.datetime.fromisoformat(r["end"])
        if end <= st:
            raise ValueError("Every event must end after it starts.")
        events.append((st, end, r["title"]))
    lines = []
    prev = None
    for it in sorted(events):
        if prev and prev[1] > it[0]:
            lines.append(
                f"{it[2]} overlaps {prev[2]}. First later opening after that meeting: {prev[1].isoformat()}"
            )
        if not prev or it[1] > prev[1]:
            prev = it
    return "\n".join(lines) or f"No overlap detected among {len(events)} events."


@tool(
    "validate", "Test the last workflow output against required comma-separated phrases"
)
def validate(ctx, a):
    if not ctx.previous or not a:
        raise ValueError(
            "Use /validate after a workflow step and specify required phrases."
        )
    missing = [
        v.strip() for v in a.split(",") if v.strip().lower() not in ctx.previous.lower()
    ]
    if missing:
        raise ValueError("Missing from previous result: " + ", ".join(missing))
    return ctx.previous


@tool(
    "organize",
    "Copy attached files to extension folders and preserve originals",
    True,
    False,
)
def organize(ctx, a):
    ctx.first()
    return "\n".join(
        ctx.save(
            "Organized/"
            + (Path(f["name"]).suffix[1:].lower() or "other")
            + "/"
            + f["name"],
            f["data"],
        )
        for f in ctx.files
    )


@tool("releases", "Create release notes from commit messages, one per line")
def releases(ctx, a):
    groups = {}
    for msg in ctx.text(a).splitlines():
        if not msg.strip():
            continue
        cat = msg.split(":")[0].split("(")[0].strip().lower()
        head = {
            "fix": "Fixes",
            "feat": "Features",
            "docs": "Documentation",
            "perf": "Performance",
            "test": "Tests",
        }.get(cat, "Other")
        groups.setdefault(head, []).append(
            msg.split(":", 1)[-1].strip() if head != "Other" else msg
        )
    return "\n\n".join(
        "## " + k + "\n" + "\n".join("- " + x for x in v) for k, v in groups.items()
    )
