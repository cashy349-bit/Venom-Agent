"""Loopback-only local control surface. JSON POSTs need the per-launch session key."""

import base64
import json
import mimetypes
import secrets
import shutil
import importlib.util
import time
import re
import io
import zipfile
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from . import store as db, config as c, engine, plusdata as pd, desk

BOOT = time.time()
KEY = secrets.token_urlsafe(32)
UI = c.ROOT / "ui"


def inventory():
    return {
        **{k: bool(shutil.which(k)) for k in ["ffmpeg", "tesseract", "docker"]},
        **{
            k: bool(importlib.util.find_spec(k))
            for k in [
                "PIL",
                "pypdf",
                "pdfplumber",
                "openpyxl",
                "docx",
                "pptx",
                "mcp",
                "faster_whisper",
                "psutil",
                "playwright",
            ]
        },
    }


def state(p):
    jobs = db.query(
        """SELECT id,substr(prompt,1,180) prompt,status,created,updated,model,mode,agent,priority,pinned,parent,schedule
       FROM jobs WHERE p=? ORDER BY pinned DESC, id DESC LIMIT 500""",
        p,
    )
    usage = db.query(
        """SELECT model,count(*) requests,sum(success) success,sum(tokensin+tokensout) tokens,avg(latency) seconds,
       sum(price) cost,count(price) priced FROM calls WHERE p=? GROUP BY model""",
        p,
    )
    schedules = db.query(
        "SELECT * FROM schedules WHERE p=? ORDER BY active DESC,due", p
    )
    for s in schedules:
        s["spec"] = json.loads(s["spec"])
    return dict(
        tasks=engine.projects.tasks(p),
        projects=db.query("SELECT * FROM projects"),
        p=p,
        jobs=jobs,
        files=db.assets(p),
        memories=pd.memories(p),
        schedules=schedules,
        roles=db.roles(p),
        usage=usage,
        workspaceId=pd.get(0, "workspaceId"),
        temporary=c.env("VENOM_TEMP") == "1",
        limits=pd.get(p, "limits", {}),
        wallpaper=pd.get(p, "wallpaper", "Aurora"),
        alerts=db.query(
            "SELECT * FROM messages WHERE p=? AND kind!='annotation' ORDER BY id DESC LIMIT 12",
            p,
        ),
        versions=db.query("SELECT id,name,ts FROM roles WHERE p=? ORDER BY id DESC", p),
        used=db.one("SELECT count(*) n FROM calls WHERE ts>=?", time.time() - 86400)[
            "n"
        ],
        seconds=int(time.time() - BOOT),
        storage=db.DB.stat().st_size,
        free=shutil.disk_usage(c.HOME).free,
        active=db.query(
            "SELECT id,p,status FROM jobs WHERE status IN ('queued','running','waiting','paused')"
        ),
    )


def api(payload):
    op = payload["action"]
    p = int(payload.get("p", 1))
    x = payload.get("data") or {}
    j = int(x.get("id", 0))
    if not db.one("SELECT id FROM projects WHERE id=?", p):
        raise ValueError("Select an existing project.")
    if op == "workspace13":
        from . import workspace13

        return workspace13.api(p, x)
    if op == "studio":
        try:
            return desk.api(p, x)
        except (ImportError, OSError, IndexError, ArithmeticError, SyntaxError) as e:
            raise ValueError(str(e)) from e
    if op == "task":
        return engine.projects.save_task(p, x)
    if op == "move":
        return engine.projects.move(p, j, x["state"])
    if op == "discover":
        return engine.desktop.discover()
    if op == "state":
        return state(p)
    if op == "config":
        return dict(
            models=list(c.MODELS),
            workers=c.WORKERS,
            limit=c.MAX_CALLS,
            daily=c.DAILY,
            context=c.MAX_INPUT,
            output=c.MAX_OUTPUT,
            inventory=inventory(),
            domains=sorted(c.DOMAINS),
            tools=[
                {k: v for k, v in t.items() if k != "fn"} for t in engine.TOOLS.values()
            ],
            base=list(c.ROLE),
            memory=c.env("USE_MEMORY", "1") == "1",
            connections=[
                k for k, (key, _) in engine.connections.SERVICES.items() if c.env(key)
            ]
            + [
                k
                for k, key in [
                    ("Telegram", "TELEGRAM_TOKEN"),
                    ("Discord", "DISCORD_WEBHOOK"),
                    ("GitHub", "GITHUB_TOKEN"),
                    ("MCP", "MCP_URL"),
                ]
                if c.env(key)
            ],
        )
    if op == "project":
        name = x["name"].strip()[:60]
        if not name:
            raise ValueError("Choose a project name.")
        return db.write(
            "INSERT INTO projects(name,created) VALUES(?,?)", name, time.time()
        )
    if op == "run":
        return db.enqueue(p, x)
    if op == "job":
        row = db.job(p, j)
        row["files"] = json.loads(row["files"])
        saved = json.loads(row.pop("checkpoint"))
        row["draft"] = saved.get("draft")
        row["issues"] = saved.get("issues", [])
        row["policy"] = db.one(
            "SELECT deadline,seconds,requires FROM policies WHERE j=?", j
        )
        row["verified"] = bool(saved.get("numbers"))
        row["events"] = db.query("SELECT * FROM events WHERE j=? ORDER BY id", j)
        row["rating"] = db.one("SELECT * FROM ratings WHERE p=? AND j=?", p, j)
        row["artifacts"] = db.query(
            "SELECT id,name,mime FROM assets WHERE p=? AND job=?", p, j
        )
        return row
    if op == "control":
        engine.control(p, j, x["cmd"])
        return True
    if op == "stop":
        with db.gate:
            for r in db.query(
                "SELECT * FROM jobs WHERE status IN ('queued','running','paused','waiting')"
            ):
                engine.control(r["p"], r["id"], "cancel")
            db.write("UPDATE schedules SET active=0")
        return True
    if op == "pin":
        db.write("UPDATE jobs SET pinned=1-pinned WHERE p=? AND id=?", p, j)
    elif op == "rate":
        db.job(p, j)
        db.write(
            "INSERT OR REPLACE INTO ratings VALUES(?,?,?,?)",
            j,
            p,
            int(x["rating"]),
            x.get("feedback", "")[:1000],
        )
    elif op == "schedule":
        spec = x["spec"]
        if not spec["prompt"].strip() or len(spec["prompt"]) > 20000:
            raise ValueError("Enter an instruction.")
        period = int(x["period"])
        if not 0 <= period <= 366 * 86400 or 0 < period < 60:
            raise ValueError("Minimum repeat period is 60 seconds.")
        due = float(x["due"])
        if not time.time() - 60 < due < time.time() + 86400 * 366 * 10:
            raise ValueError("Choose a valid upcoming time within ten years.")
        db.write(
            "INSERT INTO schedules(p,spec,period,due,active) VALUES(?,?,?,?,1)",
            p,
            json.dumps(spec),
            period,
            due,
        )
    elif op == "toggle":
        db.write("UPDATE schedules SET active=1-active WHERE p=? AND id=?", p, j)
    elif op == "forgetSchedule":
        db.write("DELETE FROM schedules WHERE p=? AND id=?", p, j)
    elif op == "role":
        name = x["name"].strip()[:48]
        body = x["body"].strip()[:4000]
        if (
            not name
            or name in c.ROLE
            or not body
            or name in ("__proto__", "constructor", "prototype")
        ):
            raise ValueError("Choose a custom agent name and instructions.")
        db.write(
            "INSERT INTO roles(p,name,body,ts) VALUES(?,?,?,?)",
            p,
            name,
            body,
            time.time(),
        )
    elif op == "roleRevision":
        return db.one("SELECT * FROM roles WHERE p=? AND id=?", p, j)
    elif op == "remember":
        db.memory(
            p,
            x["body"],
            x.get("tag", "fact"),
            x.get("rank", 2),
            x.get("days", 0),
            j,
            x.get("source"),
            x.get("agents"),
        )
    elif op == "forget":
        db.write("DELETE FROM memories WHERE p=? AND id=?", p, j)
        db.write("DELETE FROM revisions WHERE p=? AND mid=?", p, j)
    elif op == "save":
        with db.gate:
            if j:
                current = db.one(
                    "SELECT id FROM assets WHERE p=? AND name=? ORDER BY id DESC LIMIT 1",
                    p,
                    x["name"],
                )
                if not current or j != current["id"]:
                    raise ValueError(
                        "File changed. Open the latest version before editing."
                    )
            return db.put(
                p,
                x["name"],
                base64.b64decode(x["b64"], validate=True) if "b64" in x else x["text"],
            )
    elif op == "file":
        r = db.file(p, j)
        r["b64"] = base64.b64encode(r.pop("data")).decode()
        return r
    elif op == "history":
        return db.query(
            "SELECT id,name,ts,job,deleted,length(data) AS bytes FROM assets WHERE p=? AND name=? ORDER BY id DESC",
            p,
            x["name"],
        )
    elif op == "trash":
        r = db.file(p, j)
        db.put(p, r["name"], b"", deleted=1)
    elif op == "deleted":
        return db.query(
            "SELECT name,id,ts FROM assets WHERE id IN (SELECT max(id) FROM assets WHERE p=? GROUP BY name) AND deleted=1",
            p,
        )
    elif op == "restore":
        r = db.file(p, j)
        db.put(p, r["name"], r["data"])
    elif op == "archive":
        stream = io.BytesIO()
        rows = db.assets(p)
        if sum(r["bytes"] for r in rows) > 64000000:
            raise ValueError("Export individual files for projects larger than 64 MB.")
        with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as z:
            for r in rows:
                z.writestr(r["name"], db.file(p, r["id"])["data"])
        return base64.b64encode(stream.getvalue()).decode()
    else:
        raise ValueError("Unknown action.")
    return True


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, code, data, mime="application/json"):
        raw = (
            data
            if isinstance(data, bytes)
            else json.dumps(data, ensure_ascii=False).encode()
        )
        self.send_response(code)
        for k, v in {
            "Content-Length": str(len(raw)),
            "Content-Type": mime,
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
            "Cross-Origin-Resource-Policy": "same-origin",
            "X-Frame-Options": "DENY",
            "Content-Security-Policy": "default-src 'self'; connect-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; frame-src 'self' blob:; img-src 'self' data: blob:; media-src blob: 'self'; base-uri 'none'; object-src 'none'; frame-ancestors 'none'; form-action 'none'",
        }.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def local(self):
        host = self.headers.get("Host", "")
        return (
            host
            in (
                "127.0.0.1:" + str(self.server.server_port),
                "localhost:" + str(self.server.server_port),
            )
            and self.headers.get("Origin", "http://" + host) == "http://" + host
        )

    def mock(self):
        if not self.local() or not self.path.startswith("/mock/"):
            return False
        result = desk.mock(self.path)
        if result:
            self.send(result["code"], result["body"].encode())
        else:
            self.send(404, {"error": "Unknown endpoint."})
        return True

    def do_GET(self):
        if self.mock():
            return
        name = self.path.split("?")[0][1:] or "index.html"
        if (
            not self.local()
            or not re.fullmatch(r"[\w.-]+\.(html|css|js|ttf|svg|json|txt)", name)
            or not (UI / name).is_file()
        ):
            return self.send(404, {"error": "Not found"})
        mime = {"js": "text/javascript", "ttf": "font/ttf"}.get(
            name.split(".")[-1], mimetypes.guess_type(name)[0]
        )
        self.send(200, (UI / name).read_bytes(), mime)

    def do_POST(self):
        if self.mock():
            return
        if (
            self.path != "/api"
            or not self.local()
            or not secrets.compare_digest(
                self.headers.get("X-Venom", "").encode(), KEY.encode()
            )
        ):
            return self.send(
                403, {"error": "Open the current private launch link in your terminal."}
            )
        try:
            self.connection.settimeout(30)
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length < 12582912:
                raise ValueError("Upload one file under 8 MiB.")
            payload = json.loads(self.rfile.read(length))
            result = api(payload)
        except sqlite3.IntegrityError:
            return self.send(409, {"error": "That name or entry already exists."})
        except (
            ValueError,
            TypeError,
            KeyError,
            AttributeError,
            OverflowError,
            sqlite3.Error,
            IndexError,
        ) as exc:
            return self.send(400, {"error": str(exc)[:400]})
        self.send(200, result)


def bind(port):
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)
