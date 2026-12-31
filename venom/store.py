"""One local SQLite database. Project boundaries apply to every content query."""

import time
import json
import sqlite3
import secrets
import threading
import re
import hashlib
import mimetypes
from contextlib import contextmanager
from pathlib import PurePosixPath
from . import config as c

gate = threading.RLock()
DB = c.HOME / "workspace.sqlite"
now = time.time
_local = threading.local()


@contextmanager
def transaction():
    with gate:
        outer = getattr(_local, "connection", None)
        if outer is not None:
            yield outer
            return
        con = sqlite3.connect(DB, timeout=10)
        con.row_factory = sqlite3.Row
        try:
            _local.connection = con
            with con:
                yield con
        finally:
            _local.connection = None
            con.close()


def query(sql, *vals):
    with transaction() as con:
        return [dict(r) for r in con.execute(sql, vals)]


def one(sql, *vals):
    return next(iter(query(sql, *vals)), None)


def write(sql, *vals):
    with transaction() as con:
        return con.execute(sql, vals).lastrowid


def init():
    with transaction() as db:
        db.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY,p INTEGER,title TEXT,owner TEXT,due TEXT,priority INTEGER,prior INTEGER,state TEXT);
        CREATE TABLE IF NOT EXISTS projects(id INTEGER PRIMARY KEY, name TEXT UNIQUE,created REAL);
        INSERT OR IGNORE INTO projects VALUES(1,'Personal',strftime('%s','now'));
        CREATE TABLE IF NOT EXISTS assets(id INTEGER PRIMARY KEY, p INTEGER,name TEXT, mime TEXT, data BLOB,
            digest TEXT,ts REAL,job INTEGER,deleted INTEGER DEFAULT 0);
        CREATE INDEX IF NOT EXISTS names ON assets(p,name,id);
        CREATE TABLE IF NOT EXISTS memories(id INTEGER PRIMARY KEY,p INTEGER,body TEXT,tag TEXT,rank INTEGER,
            ts REAL,expires REAL,UNIQUE(p,body));
        CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY,p INTEGER,prompt TEXT,mode TEXT,agent TEXT,
            model TEXT,files TEXT,parent INTEGER,status TEXT,priority INTEGER,created REAL,updated REAL,
            answer TEXT DEFAULT '',checkpoint TEXT DEFAULT '{}',approval TEXT DEFAULT '',schedule INTEGER, pinned INTEGER DEFAULT 0);
        CREATE INDEX IF NOT EXISTS queue ON jobs(status,priority,id);
        CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,j INTEGER,ts REAL,stage TEXT,detail TEXT);
        CREATE INDEX IF NOT EXISTS byjob ON events(j,id);
        CREATE TABLE IF NOT EXISTS schedules(id INTEGER PRIMARY KEY,p INTEGER, spec TEXT,period INTEGER,due REAL,active INTEGER);
        CREATE TABLE IF NOT EXISTS roles(id INTEGER PRIMARY KEY,p INTEGER,name TEXT,body TEXT,ts REAL);
        CREATE TABLE IF NOT EXISTS calls(id INTEGER PRIMARY KEY,j INTEGER,p INTEGER,ts REAL,model TEXT,
           tokensin INTEGER DEFAULT 0,tokensout INTEGER DEFAULT 0,latency REAL,price REAL,success INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS watches(p INTEGER, url TEXT, body TEXT, ts REAL,PRIMARY KEY(p,url));
        CREATE TABLE IF NOT EXISTS ratings(j INTEGER PRIMARY KEY,p INTEGER,rating INTEGER,feedback TEXT);
        """)
        from .plusdata import SCHEMA

        db.executescript(SCHEMA)
        db.execute(
            "INSERT OR IGNORE INTO meta(p,k,val) VALUES(0,'workspaceId',?)",
            (json.dumps(secrets.token_hex(16)),),
        )
        db.execute(
            "UPDATE jobs SET status='paused',updated=? WHERE status='running'", (now(),)
        )
        db.execute(
            "UPDATE jobs SET approval='' WHERE status='paused' AND approval='yes'"
        )
        db.execute("DELETE FROM memories WHERE expires>0 AND expires<=?", (now(),))


def audit(j, stage, detail):
    write(
        "INSERT INTO events(j,ts,stage,detail) VALUES(?,?,?,?)",
        j,
        now(),
        stage,
        str(detail)[:6000],
    )


def path(name):
    name = str(name).strip()
    if (
        not name
        or len(name) > 160
        or re.search(r'[\\:\x00-\x1f<>"|?*]', name)
        or any(
            x in ("", ".", "..", ".git")
            or x.startswith(".env")
            or x.endswith((".", " "))
            for x in name.split("/")
        )
    ):
        raise ValueError(
            "Use a relative workspace name such as notes/plan.md. Keep credentials outside the workspace."
        )
    return str(PurePosixPath(name))


def put(p, name, data, job=None, mime=None, deleted=0):
    name = path(name)
    if isinstance(data, str):
        data = data.encode()
    if len(data) > c.LIMIT:
        raise ValueError("File exceeds 8 MiB.")
    mime = mime or mimetypes.guess_type(name)[0] or "application/octet-stream"
    digest = hashlib.sha256(data).hexdigest()
    with transaction() as db:
        last = db.execute(
            "SELECT id,digest,deleted FROM assets WHERE p=? AND name=? ORDER BY id DESC LIMIT 1",
            (p, name),
        ).fetchone()
        if last and last["digest"] == digest and last["deleted"] == deleted:
            return last["id"]
        return db.execute(
            "INSERT INTO assets(p,name,mime,data,digest,ts,job,deleted) VALUES(?,?,?,?,?,?,?,?)",
            (p, name, mime, data, digest, now(), job, deleted),
        ).lastrowid


def assets(p):
    return query(
        """SELECT id,name,mime,length(data) AS bytes,ts,job,digest FROM assets
        WHERE id IN (SELECT max(id) FROM assets WHERE p=? GROUP BY name) AND deleted=0 ORDER BY id DESC""",
        p,
    )


def file(p, value):
    if isinstance(value, int):
        r = one("SELECT * FROM assets WHERE p=? AND id=?", p, value)
    else:
        r = one(
            "SELECT * FROM assets WHERE p=? AND name=? ORDER BY id DESC LIMIT 1",
            p,
            str(value),
        )
    if not r or r["deleted"]:
        raise ValueError("No such file in this project.")
    return r


def memory(p, body, tag="fact", rank=2, days=0, mid=None, source=None, agents=None):
    from .plusdata import revise

    with transaction():
        _memory(p, body, tag, rank, days, mid)
        mid = (
            mid
            or one("SELECT id FROM memories WHERE p=? AND body=?", p, body.strip())[
                "id"
            ]
        )
        revise(p, mid, source, agents)
        return mid


def _memory(p, body, tag="fact", rank=2, days=0, mid=None):
    body = body.strip()
    if not body or len(body) > 4000:
        raise ValueError("Memory must have 1–4,000 characters.")
    t = now()
    values = (
        body,
        str(tag)[:36],
        max(1, min(int(rank), 5)),
        t,
        t + int(days) * 86400 if int(days) > 0 else 0,
        p,
    )
    if mid:
        write(
            "UPDATE memories SET body=?,tag=?,rank=?,ts=?,expires=? WHERE p=? AND id=?",
            *values,
            int(mid),
        )
    else:
        write(
            """INSERT INTO memories(body,tag,rank,ts,expires,p) VALUES(?,?,?,?,?,?)
        ON CONFLICT(p,body) DO UPDATE SET tag=excluded.tag, rank=excluded.rank, expires=excluded.expires,ts=excluded.ts""",
            *values,
        )


def recall(p, q=""):
    rows = query(
        "SELECT * FROM memories WHERE p=? AND (expires=0 OR expires>?) ORDER BY rank DESC,ts DESC",
        p,
        now(),
    )
    if not q:
        return rows
    words = set(re.findall(r"[\w-]{3,}", q.lower()))

    def score(r):
        terms = set(re.findall(r"[\w-]+", (r["body"] + " " + r["tag"]).lower()))
        return len(words & terms) * 3 + r["rank"]

    return sorted(rows, key=score, reverse=True)


def roles(p):
    out = dict(c.ROLE)
    for row in query("SELECT * FROM roles WHERE p=? ORDER BY id", p):
        out[row["name"]] = row["body"]
    return out


def job(p, j):
    r = one("SELECT * FROM jobs WHERE id=? AND p=?", j, p)
    if not r:
        raise ValueError("Run not found.")
    return r


def enqueue(p, spec, schedule=None):
    prompt = str(spec.get("prompt", "")).strip()
    if not 1 <= len(prompt) <= 20000:
        raise ValueError("Use a mission between 1 and 20,000 characters.")
    files = [int(i) for i in spec.get("files", [])]
    if len(files) > 20 or sum(len(file(p, i)["data"]) for i in files) > c.LIMIT * 3:
        raise ValueError("Use up to 20 attachments and 24 MiB total.")
    parent = int(spec.get("parent") or 0)
    if parent:
        job(p, parent)
    agent = spec.get("agent", "Atlas")
    model = spec.get("model", "local")
    mode = spec.get("mode", "Agent")
    if agent not in roles(p) or mode not in (
        "Agent",
        "Chat",
        "Council",
        "Compare",
        "Plan",
        "Vision",
        "Workflow",
        "Independent",
        "Master",
        "Verified",
        "Fusion",
        "Guide",
        "Blueprint",
        "Agent designer",
        "Evidence",
        "Curriculum",
        "Decision",
        "Debate",
    ):
        raise ValueError("Choose an existing agent and mode.")
    if model not in ("local", "auto") and model not in c.MODELS:
        raise ValueError("That model is unavailable. Check .env and restart.")
    from . import master

    with transaction():
        meta = master.register(p, spec)
        if meta[-1]:
            old = one("SELECT j FROM policies WHERE p=? AND stamp=?", p, meta[-1])
            if old:
                return old["j"]
        j = write(
            """INSERT INTO jobs(p,prompt,mode,agent,model,files,parent,status,priority,created,updated,schedule)
          VALUES (?,?,?,?,?,?,?,'queued',?,?,?,?)""",
            p,
            prompt,
            mode,
            agent,
            model,
            json.dumps(files),
            parent,
            max(0, min(10, int(spec.get("priority", 5)))),
            now(),
            now(),
            schedule,
        )
        master.attach(p, j, meta, max(0, min(10, int(spec.get("priority", 5)))))
        audit(j, "Queued", f"{mode} · {agent} · {model}")
    return j


def daily_backup():
    import datetime
    import os

    days = max(0, min(90, int(c.env("BACKUP_DAYS", "0"))))
    if not days:
        return
    folder = c.HOME / "backups"
    folder.mkdir(exist_ok=True, mode=0o700)
    dest = folder / ("daily-" + datetime.date.today().isoformat() + ".sqlite")
    if dest.exists():
        return
    tmp = dest.with_suffix(".tmp")
    with transaction() as con:
        backup = sqlite3.connect(tmp)
        try:
            con.backup(backup)
        finally:
            backup.close()
        os.replace(tmp, dest)
        for old in sorted(folder.glob("daily-????-??-??.sqlite"))[:-days]:
            old.unlink()
