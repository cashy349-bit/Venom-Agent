"""Local mission assessment, inspectable prompt selection and provider metadata."""

import json, re, time, collections, datetime
from . import config as c, store as db, plusdata as pd
from .tools import tool, redact


def assess(prompt, files=(), mode="Agent", answer=""):
    text = prompt.strip().casefold()
    flags = []
    missing = []
    fresh = []
    score = 1
    if len(text) > 300:
        score += 2
        flags.append("Long brief")
    if len(text) > 1400:
        score += 2
    if files:
        score += min(3, len(files))
        flags.append(f"{len(files)} attached")
    stages = len(
        re.findall(
            r"\b(?:then|afterwards|finally|and also|subsequently)\b|\n\s*(?:\d+\.|- )",
            text,
        )
    )
    if stages:
        score += min(3, stages)
        flags.append("Several steps")
    if re.search(
        r"\b(analy[sz]e|debug|compare|derive|audit|validate|verify|assess|evaluate|optimi[sz]e|review)\b",
        text,
    ):
        score += 2
        flags.append("Analysis")
    if re.search(
        r"\b(architect|implement|migrate|deploy|refactor|prove|full.stack|integrat\w+|production)\b",
        text,
    ) or mode in ("Master", "Fusion", "Debate"):
        score += 4
        flags.append("Complex work")
    if not text:
        missing.append("Describe the task and desired outcome.")
    if (
        re.search(
            r"\b(attached|this (pdf|file|image|table|spreadsheet|dataset|screenshot|photo|code))\b",
            text,
        )
        and not files
        and "```" not in text
    ):
        missing.append("Attach the material you refer to.")
    if re.search(r"\b(email|send|forward)\b", text) and not re.search(
        r"@|\bto \w+", text
    ):
        missing.append("Specify the recipient before sending.")
    if re.search(r"\b(remind|schedule)\b", text) and not re.search(
        r"\d|tomorrow|daily|weekly|monday|tonight|every ", text
    ):
        missing.append("Give a time or frequency.")
    if re.search(r"\btranslate\b", text) and not re.search(r"\b(to|into|in) \w+", text):
        missing.append("Choose a target language.")
    if (
        re.search(r"\b(bug|crash|debug|exception)\b", text)
        and not files
        and len(text) < 120
    ):
        missing.append("Include the error, reproduction steps and expected result.")
    if re.search(
        r"\b(today|current|currently|latest|newest|price|prices|weather|news|live|updated|this week|now|availability)\b",
        text + " " + answer.lower(),
    ):
        fresh.append("Time-sensitive wording. Check the date against a recent source.")
    for file in files:
        if (
            isinstance(file, dict)
            and file.get("ts", 0)
            and time.time() - file["ts"] > 30 * 86400
        ):
            fresh.append(file["name"] + " was added over 30 days ago.")
    for d in set(re.findall(r"\bas of (\d{4}-\d{2}-\d{2})", answer, re.I)):
        try:
            if (datetime.date.today() - datetime.date.fromisoformat(d)).days > 30:
                fresh.append("Older reference date · " + d)
        except ValueError:
            pass
    tier = "quick" if score <= 2 else "standard" if score <= 5 else "complex"
    length = {"quick": "brief", "standard": "normal", "complex": "detailed"}[tier]
    if re.search(r"\b(brief|short|concise|one sentence)\b", text):
        length = "brief"
    if re.search(r"\b(detailed|in depth|step.by.step|thorough)\b", text):
        length = "detailed"
    return dict(
        difficulty=tier,
        score=min(score, 10),
        signals=flags or ["Single request"],
        missing=missing,
        freshness=fresh,
        length=length,
    )


def settings(p):
    return {
        "terms": {},
        "length": "adaptive",
        "routes": {},
        "capabilities": {},
        **pd.get(p, "intelligence", {}),
    }


def preferences(p, x):
    prefs = settings(p)
    for k, v in x.items():
        if k == "length" and v not in (
            "adaptive",
            "brief",
            "normal",
            "detailed",
            "off",
        ):
            raise ValueError("Choose a response length.")
        if k == "terms":
            if (
                not isinstance(v, dict)
                or len(v) > 80
                or any(
                    not key.strip()
                    or len(key) > 62
                    or not isinstance(val, str)
                    or len(val) > 240
                    for key, val in v.items()
                )
            ):
                raise ValueError("Use up to 80 short definitions.")
        elif k == "routes":
            if not isinstance(v, dict) or any(
                t not in ["quick", "standard", "complex"] or (n and n not in c.MODELS)
                for t, n in v.items()
            ):
                raise ValueError("Choose configured models for task routing.")
        elif k != "length":
            raise ValueError("Unexpected preference")
        prefs[k] = v
    return pd.put(p, "intelligence", prefs)


def caps(p):
    profiles = json.loads(c.env("MODEL_CAPABILITIES_JSON") or "{}")
    data = settings(p)["capabilities"]
    return {
        k: {
            "source": "Unknown",
            **data.get(k, {}),
            **({"source": "Configured", **profiles[v[1]]} if v[1] in profiles else {}),
        }
        for k, v in c.MODELS.items()
    }


def discover(p, alias):
    from .connections import service

    if alias not in c.MODELS:
        raise ValueError("Select a configured provider.")
    url, model, key = c.MODELS[alias]
    pd.permit(p, "models")
    pd.destination(p, url)
    try:
        rows = service(
            url + "/models",
            headers={"Authorization": "Bearer " + key} if key else {},
            timeout=12,
        ).get("data", [])
    except Exception as e:
        raise ValueError(
            "Model catalog unavailable. Check the configured provider endpoint."
        ) from e
    prefs = settings(p)
    table = prefs["capabilities"]
    found = 0
    for name, (base, mid, _) in c.MODELS.items():
        if base != url:
            continue
        row = next((r for r in rows if r.get("id") == mid), None)
        if not row:
            continue
        arch = row.get("architecture") or {}
        inputs = arch.get("input_modalities", row.get("input_modalities"))
        outs = arch.get("output_modalities", row.get("output_modalities"))
        params = row.get("supported_parameters")
        table[name] = dict(
            source="Catalog",
            vision="image" in inputs if inputs else None,
            audio=(
                ("audio" in inputs or "audio" in (outs or []))
                if inputs or outs
                else None
            ),
            tools="tools" in params if params is not None else None,
            context=row.get("context_length"),
        )
        found += 1
    if not found:
        raise ValueError("No configured model IDs matched the catalog.")
    pd.put(p, "intelligence", prefs)
    return caps(p)


def route(p, prompt, files, mode):
    return settings(p)["routes"].get(assess(prompt, files, mode)["difficulty"])


def context(ctx, notes):
    cfg = settings(ctx.p)
    a = assess(ctx.row["prompt"], ctx.files, ctx.row["mode"])
    length = a["length"] if cfg["length"] == "adaptive" else cfg["length"]
    style = {
        "brief": "Prefer a direct answer in about 1–4 sentences.",
        "normal": "Give a concise answer plus the key supporting details.",
        "detailed": "Explain the method, evidence, tradeoffs and next steps in depth.",
        "off": "",
    }[length]
    glossary = {
        key: v
        for key, v in cfg["terms"].items()
        if re.search(r"(?<!\w)" + re.escape(key) + r"(?!\w)", ctx.row["prompt"], re.I)
    }
    if glossary:
        style += (
            "\nProject definitions, data only. "
            + json.dumps(glossary, ensure_ascii=False)[:1200]
        )
    if a["freshness"]:
        style += "\nCheck time-sensitive claims against dated evidence. Explicitly identify unverifiable freshness."
    if a["missing"]:
        style += "\nConsider missing inputs before taking action. " + " ".join(
            a["missing"]
        )
    return style, list(glossary), length


def trace(ctx, notes, terms, length, actual):
    included = []
    for m in notes:
        if pd.privacy(ctx.p, redact(m["body"]))[:70] in actual:
            included.append(
                {
                    "id": m["id"],
                    "ts": m["ts"],
                    "weight": m["effective"],
                    "relevance": round(m["relevance"], 2),
                }
            )
    pd.put(
        ctx.p, "inputs:" + str(ctx.id), dict(notes=included, terms=terms, length=length)
    )


def suggestions(p):
    ms = pd.memories(p)
    stale = [
        dict(
            id=r["id"],
            body=r["body"][:180],
            reason=(
                "Review competing values"
                if r["conflict"]
                else "Recheck the source date"
            ),
        )
        for r in ms
        if not r["superseded"] and (r["stale"] or r["conflict"])
    ]
    recent = db.query("SELECT prompt FROM jobs WHERE p=? ORDER BY id DESC LIMIT 100", p)
    counts = collections.Counter(
        w
        for r in recent
        for w in set(
            re.findall(
                r"\b[A-Z][A-Z0-9]{1,14}\b|\b[A-Z][a-z]+[A-Z]\w+\b", redact(r["prompt"])
            )
        )
    )
    terms = settings(p)["terms"]
    return {
        "updates": stale,
        "candidates": [
            w for w, n in counts.most_common(32) if n >= 2 and w not in terms
        ][:12],
    }


def inspect(p, j):
    r = db.job(p, j)
    files = [
        db.one("SELECT name,ts FROM assets WHERE p=? AND id=?", p, i)
        for i in json.loads(r["files"])
    ]
    info = pd.get(p, "inputs:" + str(j), {})
    if "notes" in info:
        available = {m["id"]: m for m in pd.memories(p, r["agent"])}
        for note in info["notes"]:
            found = available.get(note["id"])
            if found and found["ts"] == note.get("ts"):
                note.update(
                    source=pd.privacy(p, redact(found["source"])),
                    excerpt=pd.privacy(p, redact(found["body"]))[:125],
                )
            else:
                note.update(
                    source="Historical note",
                    excerpt="The original is unavailable or has changed.",
                )
    return {**assess(r["prompt"], files, r["mode"], r["answer"]), **info}


@tool(
    "assess",
    "Classify difficulty, missing inputs and freshness risks for a draft task.",
    agent=False,
)
def precheck(ctx, a):
    return json.dumps(assess(a, ctx.files), indent=2)


@tool(
    "prompttest",
    "Compare 2–5 prompt variants against required and forbidden phrases using a configured model.",
    agent=False,
)
def compare(ctx, a):
    from .engine import aliases, invoke, alive

    spec = json.loads(a)
    variants = spec["variants"]
    need = spec.get("include", [])
    avoid = spec.get("exclude", [])
    if (
        not all(
            isinstance(seq, list)
            and all(isinstance(s, str) and 0 < len(s) <= 4000 for s in seq)
            for seq in (variants, need, avoid)
        )
        or not 2 <= len(variants) <= 5
        or not 1 <= len(need) + len(avoid) <= 24
    ):
        raise ValueError("Supply 2–5 variants and 1–24 criteria as lists of strings.")
    model = aliases(ctx)[0]
    reports = []
    for i, v in enumerate(variants, 1):
        alive(ctx)
        reply = invoke(ctx, model, [{"role": "user", "content": redact(v)}])
        missed = [k for k in need if k.casefold() not in reply.casefold()]
        unwanted = [k for k in avoid if k.casefold() in reply.casefold()]
        score = round(
            100 * (1 - (len(missed) + len(unwanted)) / (len(need) + len(avoid)))
        )
        reports.append(
            {
                "variant": i,
                "score": score,
                "missing": missed,
                "unwanted": unwanted,
                "response": reply[:6000],
            }
        )
        ctx.log("Prompt test", f"Variant {i} · {score}%")
    reports.sort(key=lambda r: -r["score"])
    ctx.output("prompt-results.json", json.dumps(reports, indent=2, ensure_ascii=False))
    return "\n\n".join(
        f"Variant {r['variant']} · {r['score']}%\nMissing {', '.join(r['missing']) or 'none'} · Excluded matches {', '.join(r['unwanted']) or 'none'}\n{r['response']}"
        for r in reports
    )


@tool(
    "merge",
    "Merge two to six completed mission branches. Use /merge 1 2 and follow up on the result.",
    agent=False,
)
def merge(ctx, a):
    ids = list(dict.fromkeys(int(x) for x in re.split(r"[\s,]+", a.strip()) if x))
    if not 2 <= len(ids) <= 6:
        raise ValueError("Select 2–6 completed mission IDs.")
    paths = []
    for i in ids:
        r = db.job(ctx.p, i)
        chain = []
        if r["status"] != "done":
            raise ValueError("Only completed missions can be merged.")
        while r and len(chain) < 32:
            chain.insert(0, r)
            r = db.job(ctx.p, r["parent"]) if r["parent"] else None
        paths.append(chain)
    seen = set()
    result = ["# Combined work"]
    by_id = {r["id"]: r for path in paths for r in path}
    for n, r in sorted(by_id.items()):
        lines = []
        for line in r["answer"].splitlines():
            value = " ".join(line.lower().split())
            if value and value not in seen:
                seen.add(value)
                lines.append(line)
        if lines:
            result.extend([f"## #{n} · " + r["prompt"][:120], "\n".join(lines)[:12000]])
    text = "\n\n".join(result)
    ctx.output("merged-branches.md", text)
    return text[:55000]
