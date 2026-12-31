"""Owner-only operations for the studio panels."""

import math, re, json, base64, io, zipfile, platform, shutil, time, os, secrets, statistics, importlib.util
from . import store as db, config as c, bridge, forge, master, plusdata as pd, commerce
from .tools import TOOLS

TEMPLATES = {
    "Launch": [
        "Define measurable goals",
        "Build a working prototype",
        "Prepare evidence and demo",
        "Review release checklist",
    ],
    "Development": [
        "Write acceptance tests",
        "Implement the smallest change",
        "Run workspace QA",
        "Review the diff",
        "Publish release notes",
    ],
    "Research": [
        "Collect sources",
        "Check claims against documents",
        "Reconcile differences",
        "Publish cited findings",
    ],
    "Design": [
        "Define the audience",
        "Prepare a color palette",
        "Draft the storyboard",
        "Review the visual assets",
    ],
}
ROLES = [
    {
        "id": -1,
        "name": "Editor",
        "description": "Tighten text and flag ambiguous statements.",
        "body": "Edit for precise language, preserve all numbers and report unsupported claims separately.",
    },
    {
        "id": -2,
        "name": "ReleaseLead",
        "description": "Review a release and describe readiness.",
        "body": "Create a concise ship checklist grounded in test receipts. Identify failures and missing information.",
    },
    {
        "id": -3,
        "name": "Storyboarder",
        "description": "Plan scenes and recurring characters.",
        "body": "Create original visual beats. Maintain character identity, position and lighting. Return a shot list.",
    },
]


def latest(p):
    return dict(
        summary=pd.summary(p),
        projects=db.query("SELECT id,name FROM projects ORDER BY id"),
        settings={
            k: pd.get(p, k, default)
            for k, default in [
                ("styles", {}),
                ("adaptive", False),
                ("denied", []),
                ("privacy", []),
                ("rules", []),
                ("destinations", []),
                ("limits", {"daily": 0, "idle": 0}),
                ("widgets", ["Overview", "Missions", "Tasks", "Recommendations"]),
                ("wallpaper", "Aurora"),
                ("assumptions", []),
            ]
        },
        jobs=bridge.jobs(p),
        tools=len(TOOLS),
        prefs=dict(
            companion=c.env("COMPANION_PORT", "0"),
            telegram=c.env("TELEGRAM_LISTEN") == "1",
            temporary=c.env("VENOM_TEMP") == "1",
        ),
        templates=TEMPLATES,
        changes=db.query(
            "SELECT * FROM changes WHERE p=? ORDER BY id DESC LIMIT 18", p
        ),
        devices=db.query(
            "SELECT id,name,created,expires,seen,scopes FROM clients WHERE p=? ORDER BY id DESC",
            p,
        ),
        snapshots=db.query(
            "SELECT id,title,ts FROM snapshots WHERE p=? ORDER BY id DESC", p
        ),
        catalog=ROLES + db.query("SELECT * FROM catalog WHERE p=? ORDER BY id DESC", p),
        events=db.query(
            "SELECT * FROM messages WHERE p=? AND kind!='annotation' ORDER BY id DESC LIMIT 25",
            p,
        ),
        proofs=db.query(
            "SELECT j,model,score,ts FROM proofs WHERE p=? ORDER BY id DESC LIMIT 80", p
        ),
        queue=db.query(
            "SELECT j,requires,deadline,seconds,started,priority,status FROM policies JOIN jobs ON jobs.id=policies.j WHERE policies.p=? ORDER BY j DESC LIMIT 30",
            p,
        ),
        cart=pd.get(p, "cart", {"items": [], "codes": []}),
        recommendations=db.query(
            "SELECT substr(prompt,1,140) task,count(*) n FROM jobs WHERE p=? AND status='done' GROUP BY prompt HAVING count(*)>1 ORDER BY n DESC LIMIT 4",
            p,
        ),
        accuracy=db.query(
            "SELECT model,count(*) n,avg(score) mean FROM proofs WHERE p=? GROUP BY model",
            p,
        ),
        host=dict(
            platform=platform.system(),
            cpu=os.cpu_count(),
            python=platform.python_version(),
            git=bool(shutil.which("git")),
            ffmpeg=bool(shutil.which("ffmpeg")),
            whisper=bool(importlib.util.find_spec("faster_whisper")),
            backup=bool(importlib.util.find_spec("cryptography")),
            pillow=bool(importlib.util.find_spec("PIL")),
        ),
    )


def import_agent(p, obj):
    name = obj["name"].strip()
    body = obj["body"].strip()
    if (
        not name
        or len(name) > 48
        or name in c.ROLE
        or name in ("__proto__", "constructor", "prototype")
        or not 1 <= len(body) <= 4000
    ):
        raise ValueError("Use a new role name and a short instruction.")
    if name in db.roles(p) and not obj.get("overwrite"):
        raise ValueError("Already installed. Rename this role first.")
    return db.write(
        "INSERT INTO roles(p,name,body,ts) VALUES(?,?,?,?)", p, name, body, db.now()
    )


def consistency(p):
    import hashlib

    issues = []
    for f in db.assets(p):
        if hashlib.sha256(db.file(p, f["id"])["data"]).hexdigest() != f["digest"]:
            issues.append("Digest mismatch · " + f["name"])
    tasks = {t["id"]: t for t in db.query("SELECT * FROM tasks WHERE p=?", p)}
    for t in tasks.values():
        trail = set()
        i = t["id"]
        while i:
            if i in trail or i not in tasks:
                issues.append("Dependency issue · " + t["title"])
                break
            trail.add(i)
            i = tasks[i]["prior"]
    for j in db.query("SELECT id,files,status,checkpoint FROM jobs WHERE p=?", p):
        cp = json.loads(j["checkpoint"])
        if j["status"] == "waiting" and not cp.get("pending"):
            issues.append("Orphaned approval #" + str(j["id"]))
        for f in json.loads(j["files"]):
            if not db.one("SELECT id FROM assets WHERE p=? AND id=?", p, f):
                issues.append("Missing mission file #" + str(f))
    return {"issues": issues, "sqlite": list(db.one("PRAGMA quick_check").values())[0]}


def api(p, x):
    op = x.get("op", "overview")
    if op == "overview":
        return latest(p)
    if op == "snapshot":
        return pd.snapshot(p, x.get("title"))
    if op == "branch":
        return pd.branch(p, x["id"], x["name"])
    if op == "prefs":
        pd.configure(p, x["value"])
        return True
    if op == "consistency":
        return consistency(p)
    if op == "plan":
        return master.preview(p, x["flow"])
    if op == "recover":
        return master.recover(p, int(x["id"]))
    if op == "deps":
        return forge.deps(p)
    if op == "lint":
        return forge.lint(x["name"], str(x["source"])[:160000], pd.get(p, "rules", []))
    if op == "rename":
        return forge.rename(p, x["old"], x["new"], x.get("confirm"))
    if op == "schema":
        return forge.table_data(
            [db.file(p, int(i)) for i in x["files"][:12]], x.get("query", "")
        )
    if op == "git":
        with db.gate:
            return forge.git(
                p, x["action"], x.get("name", ""), x.get("author", "Local operator")
            )
    if op == "pair":
        return bridge.issue(p, x["name"], x["scopes"], x.get("days", 7))
    if op == "revoke":
        db.write("DELETE FROM clients WHERE p=? AND id=?", p, x["id"])
        return True
    if op == "share":
        return bridge.dispatch(p, "Owner", bridge.ALLOWED, x["data"])
    if op == "resolve":
        return pd.resolve(p, int(x["id"]), x["ids"])
    if op == "reopen":
        db.write("DELETE FROM resolutions WHERE p=? AND mid=?", p, int(x["id"]))
        return True
    if op == "revisions":
        return db.query(
            "SELECT * FROM revisions WHERE p=? AND mid=? ORDER BY id DESC", p, x["id"]
        )
    if op == "noteRestore":
        r = db.one("SELECT * FROM revisions WHERE p=? AND id=?", p, x["id"])
        if not r:
            raise ValueError("Revision not found.")
        db.memory(
            p,
            r["body"],
            r["tag"],
            r["rank"],
            max(0, math.ceil((r["expires"] - db.now()) / 86400)),
            r["mid"],
            r["source"],
            json.loads(r["agents"]),
        )
        return True
    if op == "import":
        pd.import_notes(p, x["notes"])
        return True
    if op == "publish":
        if x["name"] not in db.roles(p) or x["name"] in c.ROLE:
            raise ValueError("Publish a custom role.")
        return db.write(
            "INSERT INTO catalog(p,name,body,description,ts) VALUES(?,?,?,?,?)",
            p,
            x["name"],
            db.roles(p)[x["name"]],
            x["description"][:300],
            db.now(),
        )
    if op == "install":
        return import_agent(p, x["role"])
    if op == "cart":
        return commerce.cart(p, x.get("value"))
    if op == "template":
        with db.transaction():
            proj = db.write(
                "INSERT INTO projects(name,created) VALUES(?,?)",
                x["name"].strip()[:60],
                db.now(),
            )
            prior = 0
            for task in TEMPLATES[x["template"]]:
                prior = db.write(
                    "INSERT INTO tasks(p,title,owner,due,priority,prior,state) VALUES(?,?,?,'',3,?,'todo')",
                    proj,
                    task,
                    "Atlas",
                    prior,
                )
            db.put(
                proj,
                "Overview.md",
                "# "
                + x["name"]
                + "\n\n"
                + "\n".join("- [ ] " + s for s in TEMPLATES[x["template"]]),
            )
            return proj
    if op == "mock":
        slug = x["slug"]
        if not re.fullmatch("[a-zA-Z0-9_-]{1,64}", slug):
            raise ValueError("Use a short URL name.")
        key = secrets.token_urlsafe(20)
        body = json.dumps(x["response"])
        if len(body) > 100000:
            raise ValueError("Response too large.")
        db.write(
            "INSERT OR REPLACE INTO mocks VALUES(?,?,?,?,?)",
            p,
            slug,
            key,
            body,
            int(pd.finite(x.get("code", 200), 200, 599)),
        )
        return f"/mock/{p}/{slug}/{key}"
    if op == "unmock":
        db.write("DELETE FROM mocks WHERE p=? AND slug=?", p, x["slug"])
        return True
    if op == "encrypt":
        try:
            return base64.b64encode(pd.encrypted(x["passphrase"])).decode()
        except ImportError:
            raise ValueError("Install cryptography to encrypt backups.")
    raise ValueError("Unknown Studio command.")


def mock(path):
    m = re.fullmatch(
        "/mock/([0-9]+)/([a-zA-Z0-9_-]+)/([a-zA-Z0-9_-]+)", path.split("?")[0]
    )
    if not m:
        return
    return db.one(
        "SELECT code,body FROM mocks WHERE p=? AND slug=? AND key=?",
        int(m[1]),
        m[2],
        m[3],
    )
