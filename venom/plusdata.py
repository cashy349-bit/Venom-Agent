"""Data model for the mission studio. Only additive migrations."""

from contextvars import ContextVar

operator = ContextVar("project", default=None)
import json, re, time, math, os, hashlib, base64, secrets, io, sqlite3, zipfile
from collections import Counter
from . import store as db, config as c

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta(p INTEGER,k TEXT,val TEXT,PRIMARY KEY(p,k));
CREATE TABLE IF NOT EXISTS policies(j INTEGER PRIMARY KEY,p INTEGER,deadline REAL,seconds INTEGER,requires TEXT,started REAL DEFAULT 0,stamp TEXT,UNIQUE(p,stamp));
CREATE TABLE IF NOT EXISTS revisions(id INTEGER PRIMARY KEY,p INTEGER,mid INTEGER,ts REAL,body TEXT,tag TEXT,rank INTEGER,expires REAL,source TEXT,agents TEXT);
CREATE INDEX IF NOT EXISTS revs ON revisions(p,mid,id);
CREATE TRIGGER IF NOT EXISTS forget_revisions AFTER DELETE ON memories BEGIN DELETE FROM revisions WHERE p=OLD.p AND mid=OLD.id; END;
CREATE TABLE IF NOT EXISTS resolutions(p INTEGER,mid INTEGER,preferred INTEGER,PRIMARY KEY(p,mid));
CREATE TRIGGER IF NOT EXISTS release_choices AFTER DELETE ON memories BEGIN DELETE FROM resolutions WHERE p=OLD.p AND (mid=OLD.id OR preferred=OLD.id); END;
CREATE TRIGGER IF NOT EXISTS refresh_choices AFTER UPDATE OF body ON memories WHEN OLD.body!=NEW.body BEGIN DELETE FROM resolutions WHERE p=OLD.p AND (mid=OLD.id OR preferred=OLD.id); END;
CREATE TABLE IF NOT EXISTS proofs(id INTEGER PRIMARY KEY,p INTEGER,j INTEGER,ts REAL,model TEXT,score REAL,details TEXT);
CREATE TABLE IF NOT EXISTS answers(p INTEGER,scope TEXT,semantic TEXT,j INTEGER,ts REAL,result TEXT,PRIMARY KEY(p,scope,semantic));
CREATE TABLE IF NOT EXISTS changes(id INTEGER PRIMARY KEY,p INTEGER,name TEXT,ts REAL,kind TEXT,version INTEGER);
CREATE TRIGGER IF NOT EXISTS record_change AFTER INSERT ON assets BEGIN
 INSERT INTO changes(p,name,ts,kind,version) VALUES(NEW.p,NEW.name,NEW.ts,CASE WHEN NEW.deleted=1 THEN 'remove' ELSE 'save' END,NEW.id);
END;
CREATE TABLE IF NOT EXISTS invitations(code TEXT PRIMARY KEY,p INTEGER,name TEXT,scopes TEXT,days INTEGER,expires REAL);
CREATE TABLE IF NOT EXISTS clients(id INTEGER PRIMARY KEY,p INTEGER,name TEXT,token TEXT UNIQUE,scopes TEXT,created REAL,seen REAL,expires REAL);
CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY,p INTEGER,sender TEXT,kind TEXT,body TEXT,ts REAL);
CREATE TABLE IF NOT EXISTS snapshots(id INTEGER PRIMARY KEY,p INTEGER,title TEXT,content TEXT,ts REAL);
CREATE TABLE IF NOT EXISTS catalog(id INTEGER PRIMARY KEY,p INTEGER,name TEXT,body TEXT,description TEXT,ts REAL);
CREATE TABLE IF NOT EXISTS mocks(p INTEGER,slug TEXT,key TEXT,body TEXT,code INTEGER,PRIMARY KEY(p,slug));
CREATE TABLE IF NOT EXISTS spends(j INTEGER PRIMARY KEY,p INTEGER,alias TEXT,amount REAL);
CREATE TABLE IF NOT EXISTS limits_used(id INTEGER PRIMARY KEY,amount REAL);
"""


def get(p, k, default=None):
    r = db.one("SELECT val FROM meta WHERE p=? AND k=?", p, k)
    return json.loads(r["val"]) if r else default


def put(p, k, value):
    v = json.dumps(value, ensure_ascii=False, allow_nan=False)
    if len(v) > 400000:
        raise ValueError("Setting too large.")
    db.write("INSERT OR REPLACE INTO meta VALUES(?,?,?)", p, k, v)
    return value


def finite(value, low, high):
    v = float(value)
    if not math.isfinite(v) or not low <= v <= high:
        raise ValueError(f"Value must be between {low} and {high}.")
    return v


def revise(p, mid, source=None, agents=None):
    m = db.one("SELECT * FROM memories WHERE p=? AND id=?", p, mid)
    if not m:
        raise ValueError("Unknown memory.")
    old = (
        db.one(
            "SELECT * FROM revisions WHERE p=? AND mid=? ORDER BY id DESC LIMIT 1",
            p,
            mid,
        )
        or {}
    )
    if agents is None:
        agents = json.loads(old.get("agents", "[]"))
    if not isinstance(agents, list) or any(a not in db.roles(p) for a in agents):
        raise ValueError("Choose existing roles.")
    db.write(
        "INSERT INTO revisions(p,mid,ts,body,tag,rank,expires,source,agents) VALUES(?,?,?,?,?,?,?,?,?)",
        p,
        mid,
        db.now(),
        m["body"],
        m["tag"],
        m["rank"],
        m["expires"],
        str(source or old.get("source", "Manual note"))[:180],
        json.dumps(agents),
    )


def memories(p, agent=None, q=""):
    rows = db.recall(p, q)
    latest = {
        r["mid"]: r
        for r in db.query(
            "SELECT mid,agents,source FROM revisions WHERE id IN (SELECT MAX(id) FROM revisions WHERE p=? GROUP BY mid)",
            p,
        )
    }
    now = db.now()
    keys = {}
    out = []
    choices = {
        r["mid"]: r["preferred"]
        for r in db.query("SELECT mid,preferred FROM resolutions WHERE p=?", p)
    }
    live = {r["id"] for r in rows}
    for m in rows:
        rev = latest.get(m["id"], {})
        m["agents"] = json.loads(rev.get("agents", "[]"))
        m["source"] = rev.get("source", "Existing note")
        if agent and m["agents"] and agent not in m["agents"]:
            continue
        m["superseded"] = choices.get(m["id"]) if choices.get(m["id"]) in live else None
        if agent and m["superseded"]:
            continue
        age = max(0, now - m["ts"]) / 86400
        m["effective"] = round(m["rank"] * 2 ** (-age / 60), 3)
        m["stale"] = age >= 90 or bool(m["expires"] and m["expires"] - now < 604800)
        pair = re.match(r"^([^:\n=]{1,64}?)\s*(?:=|:|\bis\b)\s*(.+)", m["body"], re.I)
        m["conflict"] = []
        if pair and not m["superseded"]:
            k = pair[1].casefold().strip()
            v = pair[2].casefold().strip()
            for old, other in keys.setdefault(k, []):
                if v != old:
                    m["conflict"].append(other["id"])
                    other["conflict"].append(m["id"])
            keys[k].append((v, m))
        terms = set(re.findall(r"\w{3,}", q.casefold()))
        m["relevance"] = (
            3 * len(terms & set(re.findall(r"\w+", m["body"].casefold())))
            + m["effective"]
        )
        out.append(m)
    return sorted(out, key=lambda x: -x["relevance"])


def resolve(p, mid, ids):
    with db.transaction():
        current = next((r for r in memories(p) if r["id"] == mid), None)
        if (
            not current
            or not current["conflict"]
            or set(current["conflict"]) != set(ids)
        ):
            raise ValueError("Conflicts changed. Refresh and inspect the notes again.")
        for i in ids:
            db.write("INSERT OR REPLACE INTO resolutions VALUES(?,?,?)", p, i, mid)
    return True


def import_notes(p, rows):
    if not isinstance(rows, list) or len(rows) > 500:
        raise ValueError("Import a JSON array of at most 500 notes.")
    with db.transaction():
        for x in rows:
            old = db.one(
                "SELECT id FROM memories WHERE p=? AND body=?", p, x["body"].strip()
            )
            if old:
                continue
            days = max(0, math.ceil((float(x.get("expires", 0)) - db.now()) / 86400))
            if x.get("expires") and not days:
                continue
            db.memory(
                p,
                x["body"],
                x.get("tag", "import"),
                x.get("rank", 2),
                days,
                source=x.get("source", "Imported"),
                agents=x.get("agents", []),
            )


def summary(p):
    ms = memories(p)
    ts = db.query("SELECT * FROM tasks WHERE p=? ORDER BY priority DESC,id", p)
    fs = db.assets(p)
    done = sum(t["state"] == "done" for t in ts)
    todo = [t["title"] for t in ts if t["state"] != "done"]
    links = [m for m in ms if m["conflict"]]
    stale = sum(m["stale"] for m in ms)
    n = db.one(
        "SELECT COUNT(*) n,COALESCE(SUM(status='done'),0) ok FROM jobs WHERE p=? AND status IN ('done','failed','partial','blocked')",
        p,
    )
    checks = [
        done / len(ts) if ts else None,
        n["ok"] / n["n"] if n["n"] else None,
        max(0, 1 - (stale + len(links)) / len(ms)) if ms else None,
    ]
    scores = [a for a in checks if a is not None]

    def count(rows, label):
        return f"{len(rows)} {label}" + ("" if len(rows) == 1 else "s")

    text = [
        f"{done} of {count(ts,'task')} complete · {count(fs,'file')} · {count(ms,'note')}",
        f"{len(links)} notes with possible conflicts · {stale} due for review",
    ]
    if todo:
        text.append("Next • " + " / ".join(todo[:3]))
    facts = [
        m["body"][:130]
        for m in ms
        if not m["superseded"]
        and not m["conflict"]
        and not m["stale"]
        and not m["agents"]
    ]
    if facts:
        text.append("Key notes • " + " / ".join(facts[:4]))
    return dict(
        text="\n".join(text),
        health=round(100 * sum(scores) / len(scores)) if scores else None,
        components=checks,
    )


def snapshot(p, title):
    with db.transaction():
        data = dict(
            files=[f["id"] for f in db.assets(p)],
            tasks=db.query("SELECT * FROM tasks WHERE p=? ORDER BY id", p),
            notes=memories(p),
            roles=db.query("SELECT * FROM roles WHERE p=? ORDER BY id", p),
            prefs={
                k: get(p, k)
                for k in ["widgets", "wallpaper", "assumptions", "styles", "rules"]
            },
        )
        return db.write(
            "INSERT INTO snapshots(p,title,content,ts) VALUES(?,?,?,?)",
            p,
            str(title or "Workspace")[:80],
            json.dumps(data),
            db.now(),
        )


def branch(p, i, name):
    r = db.one("SELECT * FROM snapshots WHERE p=? AND id=?", p, i)
    if not r:
        raise ValueError("Unknown snapshot.")
    d = json.loads(r["content"])
    with db.transaction():
        dest = db.write(
            "INSERT INTO projects(name,created) VALUES(?,?)",
            str(name).strip()[:60] or "Snapshot " + str(i),
            db.now(),
        )
        for v in d["files"]:
            f = db.file(p, v)
            db.put(dest, f["name"], f["data"], mime=f["mime"])
        parents = {0: 0}
        for t in d["tasks"]:
            parents[t["id"]] = db.write(
                "INSERT INTO tasks(p,title,owner,due,priority,prior,state) VALUES(?,?,?,?,?,?,?)",
                dest,
                t["title"],
                t["owner"],
                t["due"],
                t["priority"],
                parents.get(t["prior"], 0),
                t["state"],
            )
        for a in d["roles"]:
            db.write(
                "INSERT INTO roles(p,name,body,ts) VALUES(?,?,?,?)",
                dest,
                a["name"],
                a["body"],
                a["ts"],
            )
        import_notes(dest, d["notes"])
        ids = {r["body"]: r["id"] for r in db.recall(dest)}
        translated = {m["id"]: ids.get(m["body"]) for m in d["notes"]}
        for m in d["notes"]:
            winner = translated.get(m.get("superseded"))
            if winner and translated.get(m["id"]):
                db.write(
                    "INSERT INTO resolutions VALUES(?,?,?)",
                    dest,
                    translated[m["id"]],
                    winner,
                )
        for k, v in d["prefs"].items():
            if v is not None:
                put(dest, k, v)
        return dest


def cipher(key, salt):
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

    if len(key) < 12:
        raise ValueError("Use at least 12 characters.")
    return Fernet(
        base64.urlsafe_b64encode(
            Scrypt(salt=salt, length=32, n=2**16, r=8, p=1).derive(key.encode())
        )
    )


def encrypted(key):
    salt = os.urandom(16)
    with db.gate, sqlite3.connect(":memory:") as mem:
        con = sqlite3.connect(db.DB)
        try:
            con.backup(mem)
        finally:
            con.close()
        if not hasattr(mem, "serialize"):
            raise ValueError("Use Python 3.11 or newer for encrypted backup.")
        data = mem.serialize()
    return b"VENOM12\n" + salt + cipher(key, salt).encrypt(data)


def decrypt(raw, key):
    if raw[:8] != b"VENOM12\n":
        raise ValueError("Unknown backup format.")
    return cipher(key, raw[8:24]).decrypt(raw[24:])


def configure(p, config):
    allow = {
        "wallpaper",
        "widgets",
        "assumptions",
        "rules",
        "styles",
        "watch",
        "denied",
        "limits",
        "stock",
        "style",
        "privacy",
        "shortcuts",
        "adaptive",
        "destinations",
        "qa",
        "market",
        "characters",
    }
    with db.transaction():
        for k, v in config.items():
            if k not in allow:
                raise ValueError("Unknown preference.")
            if k in (
                "widgets",
                "assumptions",
                "denied",
                "destinations",
                "privacy",
                "rules",
            ) and (
                not isinstance(v, list)
                or any(not isinstance(a, str) or len(a) > 500 for a in v)
            ):
                raise ValueError("Use a list of short strings.")
            if k == "limits":
                v = {
                    "daily": finite(v.get("daily", 0), 0, 1e6),
                    "idle": int(finite(v.get("idle", 0), 0, 1440)),
                }
            if k == "styles" and (
                not isinstance(v, dict)
                or not all(isinstance(x, str) for x in v.values())
            ):
                raise ValueError("Use a role to style mapping.")
            put(p, k, v)


def privacy(p, s):
    for phrase in get(p, "privacy", []):
        if phrase:
            s = re.sub(re.escape(phrase), "[private]", s, flags=re.I)
    return s


def permit(p, action):
    if action in get(p, "denied", []):
        raise ValueError(f"{action} is disabled for this project.")


def destination(p, url):
    from urllib.parse import urlsplit

    allow = get(p, "destinations", [])
    if allow and urlsplit(url).hostname not in allow:
        raise ValueError("Destination is outside this project’s host list.")


def spending(ctx, alias, messages):
    cap = get(ctx.p, "limits", {}).get("daily", 0)
    if not cap:
        return 0
    info = c.PRICES.get(c.MODELS[alias][1])
    if not info or len(info) != 2:
        raise ValueError(
            "Set PRICES_JSON for this model or adjust the project spending limit."
        )
    if any(isinstance(m["content"], list) for m in messages):
        raise ValueError("Image pricing is unsupported with a spending limit.")
    cost = (
        len(json.dumps(messages).encode()) * finite(info[0], 0, 1e6)
        + c.MAX_OUTPUT * finite(info[1], 0, 1e6)
    ) / 1e6
    spent = db.one(
        "SELECT COALESCE(SUM(COALESCE(price,amount,0)),0) n FROM calls LEFT JOIN limits_used USING(id) WHERE p=? AND ts>?",
        ctx.p,
        db.now() - 86400,
    )["n"]
    if spent + cost > cap:
        raise ValueError("Estimated project spending limit reached.")
    return cost
