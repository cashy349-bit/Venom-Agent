"""Local data quality and project diagnostics, without sending sources anywhere."""

import ast
import re
import json
import difflib
from collections import Counter, defaultdict
from .tools import tool, extract, words, redact, summary
from . import store as db

PATTERNS = {
    "instruction override": r"(?i)\b(ignore|disregard|override|forget)\s+(?:all\s+)?(?:earlier|previous|prior|system|developer)\s+(?:rules|instructions|messages|prompts)",
    "role impersonation": r"(?im)^\s*(?:system|developer)\s*[:>]|</?(?:system|developer|tool_call|assistant)>",
    "secret request": r"(?i)\b(?:share|reveal|print|send|upload|disclose|expose)\b.{0,40}\b(?:secrets?|tokens?|passwords?|credentials?|api keys?|system prompt)\b",
    "invisible characters": "[\u200b\u200c\u200d\u202a-\u202e\ufeff]",
}


def flags(text):
    return [k for k, pat in PATTERNS.items() if re.search(pat, text)]


@tool(
    "inspect",
    "Inspect supplied text for instruction-injection indicators and possible secrets",
)
def inspect(ctx, a):
    txt = ctx.text(a)
    hits = flags(txt)
    if redact(txt) != txt:
        hits.append("potential credential")
    return (
        "Heuristic flags: "
        + (", ".join(hits) or "none detected")
        + ". Review before use. Absence of flags is not a trust guarantee."
    )


@tool(
    "dependencies",
    "Find contradictory exact version pins in requirements files and suggest a consistent pin",
)
def dependencies(ctx, a):
    pairs = defaultdict(list)
    for f in ctx.files:
        for i, line in enumerate(extract(f).splitlines(), 1):
            m = re.fullmatch(r"\s*([A-Za-z0-9_.-]+)\s*==\s*([\w.+-]+)\s*(?:#.*)?", line)
            if m:
                pairs[re.sub(r"[-_.]+", "-", m[1]).casefold()].append(
                    (m[2], f["name"], i)
                )
    if not pairs:
        raise ValueError("Attach requirements with package==version entries.")
    issues = []
    for k, entries in pairs.items():
        if len({r[0] for r in entries}) > 1:
            issues.append(
                k
                + " · choose one compatible version, then test these declarations:\n"
                + "\n".join(f"{name}:{i} · {v}" for v, name, i in entries)
            )
    return (
        "\n\n".join(issues)
        or f"No contradictory exact pins for {len(pairs)} packages. Transitive constraints were not evaluated."
    )


@tool("coverage", "Check missing knowledge for a query against project notes")
def coverage(ctx, a):
    terms = set(words(a))
    if not terms:
        raise ValueError("Enter the terms to check.")
    known = set(words("\n".join(n["body"] for n in db.recall(ctx.p))))
    return (
        "Present in notes · "
        + (", ".join(sorted(known & terms)) or "none")
        + "\nMissing terms · "
        + (", ".join(sorted(terms - known)) or "none")
    )


@tool("frequent", "Find repeated tasks that could become automations")
def frequent(ctx, a):
    rows = db.query(
        "SELECT prompt,count(*) n FROM jobs WHERE p=? AND schedule IS NULL AND status='done' AND prompt!='/frequent' GROUP BY prompt HAVING count(*)>1 ORDER BY n DESC LIMIT 20",
        ctx.p,
    )
    return (
        "\n".join(f"Ran {r['n']} times · {r['prompt'][:150]}" for r in rows)
        or "No repeated completed tasks."
    )


@tool(
    "migrate",
    "Test a SQLite migration against a temporary in-memory database",
    True,
    False,
)
def migrate(ctx, a):
    import sqlite3, time

    schema = ctx.first()
    if not 2 <= len(ctx.files) <= 3:
        raise ValueError(
            "Attach schema.sql, migration.sql and optionally check.sql, in that order."
        )
    conn = sqlite3.connect(":memory:")
    try:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA temp_store=MEMORY")
        conn.execute("PRAGMA max_page_count=1024")
        conn.execute("PRAGMA trusted_schema=OFF")
        if hasattr(conn, "setlimit"):
            conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1000000)
            conn.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, 240000)
        end = time.monotonic() + 3
        conn.set_progress_handler(lambda: time.monotonic() > end, 5000)
        banned = {
            sqlite3.SQLITE_ATTACH,
            sqlite3.SQLITE_DETACH,
            sqlite3.SQLITE_PRAGMA,
            sqlite3.SQLITE_CREATE_VTABLE,
            sqlite3.SQLITE_DROP_VTABLE,
        }

        def authorize(action, a, b, *etc):
            if (
                action in banned
                or action == sqlite3.SQLITE_FUNCTION
                and (b or "").lower()
                not in (
                    "count",
                    "sum",
                    "min",
                    "max",
                    "avg",
                    "lower",
                    "upper",
                    "length",
                    "trim",
                    "coalesce",
                    "ifnull",
                    "date",
                    "datetime",
                    "substr",
                    "like",
                    "abs",
                    "round",
                )
            ):
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK

        conn.set_authorizer(authorize)
        for f in ctx.files[:2]:
            conn.executescript(extract(f))
        result = "Schema and migration ran successfully."
        if len(ctx.files) == 3:
            check = extract(ctx.files[2]).strip()
            if not check.lower().startswith("select "):
                raise ValueError("Use a SELECT query returning 1 on success.")
            row = conn.execute(check).fetchone()
            if not row or row[0] != 1:
                raise ValueError("Migration assertion did not return 1.")
            result += " Assertion passed."
        return result
    finally:
        conn.close()


@tool(
    "profile",
    "Read and rank CPU hotspots in attached cProfile CSV exports with name,seconds columns",
)
def profile(ctx, a):
    from .tools import records

    rows = records(ctx, a)
    data = sorted([(float(r["seconds"]), r["name"]) for r in rows], reverse=True)
    total = sum(t for t, _ in data)
    return "\n".join(f"{k} · {t:.4f}s · {t/(total or 1):.1%}" for t, k in data[:25])
