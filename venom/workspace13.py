"""Private Venom desktop API."""

import shutil, subprocess, time, threading
from . import store as db, mind, buildlab, bridge, plusdata as pd, config as c

metrics_lock = threading.Lock()
sample = {}


def metrics(p):
    global sample
    with metrics_lock:
        if not sample or time.monotonic() - sample["t"] >= 2:
            cpu = ram = gpu = None
            try:
                import psutil

                cpu = psutil.cpu_percent(interval=0.07)
                ram = psutil.virtual_memory().percent
            except (ImportError, RuntimeError, OSError, AttributeError):
                pass
            if shutil.which("nvidia-smi"):
                try:
                    result = subprocess.run(
                        [
                            "nvidia-smi",
                            "--query-gpu=utilization.gpu",
                            "--format=csv,noheader,nounits",
                        ],
                        capture_output=True,
                        timeout=1,
                        text=True,
                    )
                    gpu = pd.finite(result.stdout.splitlines()[0], 0, 100)
                except (ValueError, OSError, IndexError, subprocess.SubprocessError):
                    pass
            sample = dict(cpu=cpu, ram=ram, gpu=gpu, t=time.monotonic())
    amount = db.one(
        "SELECT coalesce(sum(tokensin+tokensout),0) used FROM calls WHERE p=? AND ts>?",
        p,
        time.time() - 86400,
    )["used"]
    count = db.one("SELECT count(*) n FROM calls WHERE ts>?", time.time() - 86400)["n"]
    try:
        goal = int(pd.finite(c.env("TOKEN_TARGET", "100000"), 1, 10**12))
    except (ValueError, TypeError):
        goal = 100000
    return {**sample, "tokens": amount, "calls": count, "limit": c.DAILY, "goal": goal}


def presence(p):
    now = db.now()
    devices = db.query(
        "SELECT id,name,seen,expires,scopes FROM clients WHERE p=? ORDER BY seen DESC",
        p,
    )
    for d in devices:
        d["state"] = (
            "expired"
            if now >= d["expires"]
            else (
                "never synced"
                if not d["seen"]
                else "online" if now - d["seen"] < 85 else "away"
            )
        )
    return devices


def api(p, x):
    op = x["op"]
    if op == "assess":
        files = [
            db.one("SELECT name,ts FROM assets WHERE p=? AND id=?", p, i)
            for i in x.get("files", [])[:20]
        ]
        return mind.assess(
            str(x.get("prompt", ""))[:20000], files, x.get("mode", "Agent")
        )
    if op == "inspect":
        return mind.inspect(p, int(x["id"]))
    if op == "intelligence":
        return dict(prefs=mind.settings(p), caps=mind.caps(p), **mind.suggestions(p))
    if op == "preferences":
        return mind.preferences(p, x["prefs"])
    if op == "catalog":
        return mind.discover(p, x["alias"])
    if op == "release":
        return buildlab.readiness(p)
    if op == "presence":
        return presence(p)
    if op == "metrics":
        return metrics(p)
    if op == "qr":
        return bridge.create_qr(p, x)
    if op == "fleet":
        jobs = db.query(
            "SELECT j.id,j.agent,j.status,j.updated,j.mode,substr(j.prompt,1,120) title FROM jobs j WHERE p=? ORDER BY j.updated DESC LIMIT 100",
            p,
        )
        return dict(
            jobs=jobs, roles=list(db.roles(p)), devices=presence(p), metrics=metrics(p)
        )
    if op == "timeline":
        j = int(x["id"])
        r = db.job(p, j)
        return {
            "job": j,
            "prompt": r["prompt"][:140],
            "status": r["status"],
            "steps": db.query(
                "SELECT ts,stage,detail FROM events WHERE j=? ORDER BY id LIMIT 160", j
            ),
        }
    raise ValueError("Unknown workspace operation.")
