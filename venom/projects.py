"""Persistent goal decomposition, recurring workflows and evidence utilities."""

import re
import json
import csv
import html
import time
from collections import Counter, defaultdict
from .tools import tool, words, extract, redact
from . import store as db, config as c


def tasks(p):
    rows = db.query("SELECT * FROM tasks WHERE p=? ORDER BY id", p)
    by_id = {t["id"]: t for t in rows}
    for t in rows:
        t["blocked"] = bool(t["prior"] and by_id[t["prior"]]["state"] != "done")
    return rows


def save_task(p, x):
    title = x["title"].strip()
    if not title or len(title) > 300:
        raise ValueError("Use a task title up to 300 characters.")
    priority = int(x.get("priority", 3))
    due = x.get("due", "")
    if due:
        time.strptime(due, "%Y-%m-%d")
    prev = int(x.get("prior", 0))
    with db.gate:
        if prev and not db.one("SELECT * FROM tasks WHERE p=? AND id=?", p, prev):
            raise ValueError("Unknown dependency.")
        return db.write(
            "INSERT INTO tasks(p,title,owner,due,priority,prior,state) VALUES(?,?,?,?,?,?,'todo')",
            p,
            title,
            str(x.get("owner", ""))[:50],
            due,
            max(1, min(5, priority)),
            prev,
        )


def move(p, tid, state):
    with db.gate:
        r = next((t for t in tasks(p) if t["id"] == tid), None)
        if r is None or state not in ("todo", "active", "done", "remove"):
            raise ValueError("Unknown task or stage.")
        child = db.one(
            'SELECT id,state FROM tasks WHERE prior=? AND p=? ORDER BY (state="todo")',
            tid,
            p,
        )
        if (state in ("active", "done") and r["blocked"]) or (
            child
            and state != "done"
            and (state == "remove" or child["state"] != "todo")
        ):
            raise ValueError(
                "Finish the dependency first, or move dependent tasks back before changing this one."
            )
        if state == "remove":
            db.write("DELETE FROM tasks WHERE id=? AND p=?", tid, p)
        else:
            db.write("UPDATE tasks SET state=? WHERE p=? AND id=?", state, p, tid)


@tool(
    "track", "Create linked tasks from semicolon-separated milestones, in order", True
)
def track(ctx, a):
    items = [s.strip(" -") for s in re.split(r";|\n| then ", a) if s.strip(" -")]
    if not 1 <= len(items) <= 24 or any(len(s) > 300 for s in items):
        raise ValueError("Supply 1–24 short task names, separated with semicolons.")
    prev = 0
    log = []
    with db.gate:
        for t in items:
            prev = save_task(
                ctx.p, {"title": t, "prior": prev, "owner": ctx.row["agent"]}
            )
            log.append(f"#{prev} · {t}")
    return "Added to the task board\n" + "\n".join(log)


@tool(
    "next", "Rank actionable tasks by priority and deadline and identify blocked work"
)
def next_tasks(ctx, a):
    rows = [r for r in tasks(ctx.p) if r["state"] != "done"]
    rows.sort(key=lambda r: (r["blocked"], -r["priority"], r["due"] or "9999", r["id"]))
    return (
        "\n".join(
            f"#{r['id']} · {r['title']} · {r['due'] or 'no deadline'}"
            + (f" · waiting for #{r['prior']}" if r["blocked"] else " · ready")
            for r in rows
        )
        or "No open tasks."
    )


@tool("workflow", "Draft an editable workflow from a natural-language instruction")
def workflow(ctx, a):
    rules = [
        (
            r"(?:calculate|compute) ([\d\s\.\+\*\-/()]+)",
            lambda m: "/calc " + m[1].strip(),
        ),
        (r"(?:watch|monitor) (https://\S+)", lambda m: "/watch " + m[1]),
        (r"(?:check|read) github ([\w.-]+/[\w.-]+)", lambda m: "/github " + m[1]),
        (r"run tests?", lambda m: "/test"),
        (r"(?:review|check) (?:recent |past )?failures", lambda m: "/review"),
        (r"(?:brief|digest|project update)", lambda m: "/brief"),
        (r"(?:tasks|priorities)", lambda m: "/next"),
        (r"(?:expense|spending)", lambda m: "/expenses"),
        (r"(?:analyze|analyse|statistics|csv)", lambda m: "/stats"),
        (r"(?:summari[sz]e|summary)", lambda m: "/summarize {{last}}"),
        (r"(?:report|save as html)", lambda m: "/report {{last}}"),
        (r"telegram", lambda m: "/telegram {{last}}"),
        (r"discord", lambda m: "/discord {{last}}"),
    ]
    commands = []
    for regex, fn in rules:
        m = re.search(regex, a, re.I)
        if m:
            commands.append((m.start(), fn(m)))
    if not commands:
        raise ValueError("Try /workflow give a project brief then save as HTML")
    return "\n".join(cmd for n, cmd in sorted(commands))


@tool("score", "Score an attached or previous output against comma-separated terms")
def score(ctx, a):
    txt = ctx.previous or ctx.text()
    keys = [k.strip() for k in a.split(",") if k.strip()]
    if not keys:
        raise ValueError("Specify required terms after /score.")
    hits = [k for k in keys if k.casefold() in txt.casefold()]
    return (
        f"Term coverage {len(hits)/len(keys):.1%} · {len(hits)}/{len(keys)}\nMissing: "
        + (", ".join(k for k in keys if k not in hits) or "none")
    )


@tool("timeline", "Extract and order dated lines (YYYY-MM-DD) from attachments or text")
def timeline(ctx, a):
    events = []
    for ln in ctx.text(a).splitlines():
        d = re.search(r"\b\d{4}-\d\d-\d\d\b", ln)
        if d:
            events.append((d[0], ln.strip()))
    return "\n".join(s for _, s in sorted(events)) or "No ISO dates found."


@tool("evidence", "Index shared terms and quoted source lines across attachments")
def evidence(ctx, a):
    ctx.first()
    bodies = [(f["name"], extract(f)) for f in ctx.files]
    keys = words(a) or [
        k for k, _ in Counter(words("\n".join(b for _, b in bodies))).most_common(6)
    ]
    out = []
    for w in keys[:15]:
        out.append("\n" + w.upper())
        for name, body in bodies:
            n = 0
            for i, line in enumerate(body.splitlines()):
                if w in line.lower() and n < 2:
                    out.append(f"[{name}:{i+1}] {line[:250]}")
                    n += 1
    return "\n".join(out) or "No indexable text."


@tool("compareprices", "Sort product prices from attached CSV columns item,store,price")
def compareprices(ctx, a):
    from .tools import records, number

    products = defaultdict(list)
    for r in records(ctx, a):
        if number(r.get("price")) is None:
            raise ValueError(
                "Use a numeric price column. Compare one currency at a time."
            )
        products[r["item"]].append((number(r["price"]), r["store"]))
    return "\n".join(
        name
        + " · "
        + " < ".join(f"{store} ({price:,.2f})" for price, store in sorted(offers))
        for name, offers in products.items()
    )


@tool("docs", "Generate a Markdown reference for attached Python modules", True, False)
def docs(ctx, a):
    import ast

    ctx.first()
    output = ["# API reference"]
    for f in ctx.files:
        tree = ast.parse(extract(f))
        output.extend(["## " + f["name"], ast.get_docstring(tree) or ""])
        for item in tree.body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                sig = item.name + (
                    "(" + ast.unparse(item.args) + ")" if hasattr(item, "args") else ""
                )
                output.extend(
                    ["### " + sig, ast.get_docstring(item) or "No docstring supplied."]
                )
    return "Saved " + ctx.output("reference.md", "\n\n".join(output))


@tool(
    "benchmark",
    "Compare previous responses for the same mission by request duration, reported cost and user ratings",
)
def benchmark(ctx, a):
    rows = db.query(
        """SELECT calls.model model, avg(latency) latency, count(*) n, sum(success) ok,
        avg(r.rating) rating, avg(price) price FROM calls JOIN jobs ON jobs.id=calls.j
        LEFT JOIN ratings r ON r.j=jobs.id WHERE jobs.p=? AND instr(lower(jobs.prompt),lower(?))>0
        GROUP BY calls.model ORDER BY rating DESC, latency""",
        ctx.p,
        a,
    )
    return (
        "\n".join(
            f"{r['model']} · {r['ok']}/{r['n']} calls succeeded · {(r['latency'] or 0):.2f}s average · rating {r['rating'] or 'unrated'} · mean USD {r['price'] if r['price'] is not None else 'unknown'}"
            for r in rows
        )
        or "No matching calls. Start a Compare mission or run two models first."
    )


@tool(
    "estimate",
    "Estimate text tokens and configured input costs. Approximation for English text.",
)
def estimate(ctx, a):
    t = (len(ctx.text(a)) + 3) // 4
    return (
        f"Approximately {t:,} input tokens using 4 characters per token. Excludes context, system instructions and output.\n"
        + "\n".join(
            f"{model} · USD {t*prices[0]/1e6:.6f}" for model, prices in c.PRICES.items()
        )
    )
