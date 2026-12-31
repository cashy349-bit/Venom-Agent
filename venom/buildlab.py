"""Read-only development analysis and design extraction. Source files are never imported."""

import ast, collections, html, io, json, re, sqlite3, zipfile, platform
from pathlib import PurePosixPath
from . import store as db, forge, plusdata as pd
from .tools import tool


def color(n):
    for fill in n.get("fills", []) or []:
        if (
            isinstance(fill, dict)
            and fill.get("type") == "SOLID"
            and fill.get("visible", True)
        ):
            value = fill["color"]
            return "#" + "".join(
                f"{round(pd.finite(value.get(k,0),0,1)*255):02x}" for k in "rgb"
            )
    return ""


def pixels(x):
    return str(round(pd.finite(x, -50000, 50000), 2)) + "px"


def figma(data, frame=""):
    root = data.get("document", data)
    if "nodes" in data and "type" not in root:
        root = next(
            (
                item["document"]
                for item in data["nodes"].values()
                if item and item.get("document")
            ),
            None,
        )
    if not root or not root.get("type"):
        raise ValueError("Choose a Figma document or file-nodes JSON export.")
    todo = [root]
    frames = []
    visited = 0
    while todo:
        n = todo.pop()
        visited += 1
        if visited > 10000:
            raise ValueError("Export a smaller frame.")
        if n.get("type") in [
            "FRAME",
            "COMPONENT",
            "INSTANCE",
            "COMPONENT_SET",
            "SECTION",
        ]:
            frames.append(n)
        todo.extend(reversed(n.get("children", [])))
    match = next(
        (
            n
            for n in frames
            if not frame
            or n.get("name", "").lower() == frame.lower()
            or n.get("id") == frame
        ),
        None,
    )
    if frame and match is None:
        raise ValueError(
            "No frame matched. Try " + ", ".join(n.get("name", "") for n in frames[:12])
        )
    root = match or root
    css = [
        "*{box-sizing:border-box}body{margin:0} .project{font-family:system-ui,sans-serif;overflow:hidden}"
    ]
    tokens = set()
    issues = set()
    count = 0

    def emit(n, parent=None, depth=0):
        nonlocal count
        if n.get("visible") is False:
            return ""
        count += 1
        if depth > 36 or count > 1200:
            raise ValueError("Select a frame of at most 1,200 layers and depth 36.")
        cls = "layer" + str(count)
        typ = n["type"]
        box = n.get("absoluteBoundingBox") or {}
        base = (parent or {}).get("absoluteBoundingBox") or {}
        auto = n.get("layoutMode") in ("VERTICAL", "HORIZONTAL")
        absolute = bool(
            parent
            and parent.get("layoutMode") not in ("VERTICAL", "HORIZONTAL")
            and box
        )
        rules = {"position": "absolute" if absolute else "relative"}
        for k in ["width", "height"]:
            if k in box:
                rules[k] = pixels(box[k])
        if absolute:
            for k, axis in [("left", "x"), ("top", "y")]:
                rules[k] = pixels(box.get(axis, 0) - base.get(axis, 0))
        if auto:
            rules.update(
                {
                    "display": "flex",
                    "flex-direction": (
                        "row" if n["layoutMode"] == "HORIZONTAL" else "column"
                    ),
                    "gap": pixels(n.get("itemSpacing", 0)),
                    "padding": " ".join(
                        pixels(n.get("padding" + side, 0))
                        for side in ["Top", "Right", "Bottom", "Left"]
                    ),
                }
            )
            align = {
                "MIN": "flex-start",
                "MAX": "flex-end",
                "CENTER": "center",
                "SPACE_BETWEEN": "space-between",
            }
            rules["justify-content"] = align.get(
                n.get("primaryAxisAlignItems"), "flex-start"
            )
            rules["align-items"] = align.get(
                n.get("counterAxisAlignItems"), "flex-start"
            )
        if n.get("layoutGrow"):
            rules["flex-grow"] = "1"
        if n.get("clipsContent"):
            rules["overflow"] = "hidden"
        if typ == "ELLIPSE":
            rules["border-radius"] = "50%"
        if "cornerRadius" in n:
            rules["border-radius"] = pixels(n["cornerRadius"])
        fill = color(n)
        if fill:
            tokens.add(fill)
            rules["color" if typ == "TEXT" else "background-color"] = fill
        if typ == "TEXT":
            font = n.get("style") or {}
            rules.update(
                {
                    "font-size": pixels(font.get("fontSize", 16)),
                    "font-weight": str(
                        int(pd.finite(font.get("fontWeight", 400), 1, 1000))
                    ),
                    "white-space": "pre-wrap",
                    "margin": "0",
                }
            )
            body = html.escape(n.get("characters", ""))
        else:
            body = "".join(emit(ch, n, depth + 1) for ch in n.get("children", []))
            if typ in ["VECTOR", "BOOLEAN_OPERATION", "LINE"] or any(
                isinstance(a, dict) and a.get("type") == "IMAGE"
                for a in n.get("fills", []) or []
            ):
                issues.add("Vector and image layers require source assets.")
                rules["outline"] = "1px dashed #8793a3"
        css.append(
            "." + cls + "{" + "".join(k + ":" + v + ";" for k, v in rules.items()) + "}"
        )
        tag = "p" if typ == "TEXT" else "section" if not parent else "div"
        return f'<{tag} class="{cls}" data-layer="{html.escape(n.get("name",""),quote=True)}">{body}</{tag}>'

    body = emit(root)
    return '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><style>' + "\n".join(
        css
    ) + '</style><main class="project">' + body + "</main>", {
        "layers": count,
        "palette": sorted(tokens),
        "review": sorted(issues),
    }


@tool(
    "figma",
    "Convert an attached Figma file or nodes JSON export into a styled HTML component. Optional frame name or ID.",
    agent=False,
)
def design(ctx, a):
    doc, meta = figma(json.loads(ctx.first()["data"]), a.strip())
    name = ctx.output("component.html", doc)
    ctx.output("component.json", json.dumps(meta, indent=2))
    return f"Converted {meta['layers']} layers · {name}\n" + " ".join(meta["review"])


def endpoints(p):
    paths = {}
    refs = []
    verbs = {"get", "post", "put", "patch", "delete", "options", "head"}

    def append(path, verb, summary, name, line):
        if verb not in verbs or not isinstance(path, str) or not path.startswith("/"):
            return
        path = re.sub(
            r"<(?:\w+:)?(\w+)>|:(\w+)", lambda m: "{" + str(m[1] or m[2]) + "}", path
        )
        params = [
            dict(name=k, required=True, schema={"type": "string"}, **{"in": "path"})
            for k in re.findall(r"{(\w+)}", path)
        ]
        paths.setdefault(path, {})[verb] = dict(
            summary=summary[:320],
            parameters=params,
            responses={
                "default": {"description": "Review response schema in the handler."}
            },
            **{"x-source": f"{name}:{line}"},
        )
        refs.append(f"{verb.upper()} {path} · {name} L{line}")

    for f, s in forge.workspace(p):
        name = f["name"]
        if name.endswith(".py"):
            try:
                t = ast.parse(s)
            except SyntaxError:
                continue
            for n in ast.walk(t):
                if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                for d in n.decorator_list:
                    if (
                        not isinstance(d, ast.Call)
                        or not isinstance(d.func, ast.Attribute)
                        or not d.args
                        or not isinstance(d.args[0], ast.Constant)
                    ):
                        continue
                    action = d.func.attr
                    methods = [action]
                    if action == "route":
                        methods = ["get"]
                        for key in d.keywords:
                            if key.arg == "methods" and isinstance(
                                key.value, (ast.List, ast.Tuple)
                            ):
                                methods = [
                                    str(m.value).lower()
                                    for m in key.value.elts
                                    if isinstance(m, ast.Constant)
                                ]
                    for method in methods:
                        append(
                            d.args[0].value,
                            method,
                            ast.get_docstring(n) or n.name.replace("_", " "),
                            name,
                            d.lineno,
                        )
        if name.endswith((".js", ".ts", ".jsx", ".tsx")):
            for m in re.finditer(
                r"""\b(?:app|server|router)\.(get|post|put|patch|delete|head|options)\(\s*['"](/[^'"]*)['"]""",
                s,
            ):
                append(
                    m[2],
                    m[1],
                    m[1].upper() + " " + m[2],
                    name,
                    s.count("\n", 0, m.start()) + 1,
                )
    return {
        "openapi": "3.0.3",
        "info": {"title": "Workspace API", "version": "1.0.0"},
        "paths": paths,
    }, refs


@tool(
    "apidocs",
    "Generate an OpenAPI draft from literal Python route decorators and JS/TS router methods.",
    agent=False,
)
def docs(ctx, a):
    spec, refs = endpoints(ctx.p)
    if not refs:
        raise ValueError(
            "Add Python route decorators or Express routes to the workspace first."
        )
    ctx.output("openapi.json", json.dumps(spec, indent=2))
    ctx.output("endpoints.md", "# API routes\n\n" + "\n".join("- " + x for x in refs))
    return "\n".join(refs)


@tool(
    "sqlplan",
    "Explain a SELECT using attached SQLite CREATE TABLE and CREATE INDEX statements in an isolated database.",
    agent=False,
)
def explain(ctx, a):
    if not re.match(r"(?i)^\s*select\b", a) or len(a) > 16000:
        raise ValueError("Write one SELECT query after /sqlplan.")
    conn = sqlite3.connect(":memory:")
    try:
        ticks = iter(range(1000))
        conn.set_progress_handler(lambda: 0 if next(ticks, None) != None else 1, 1000)
        conn.execute("PRAGMA trusted_schema=OFF")
        conn.execute("PRAGMA temp_store=MEMORY")
        conn.execute("PRAGMA max_page_count=1024")
        if hasattr(conn, "setlimit"):
            conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1000000)
            conn.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, 220000)
        for file in ctx.files:
            text = file["data"].decode("utf-8-sig")
            if len(text) > 200000:
                raise ValueError("Use schema-only SQL under 200,000 characters.")
            stmt = ""
            for ch in text:
                stmt += ch
                if ch == ";" and sqlite3.complete_statement(stmt):
                    statement = re.sub(r"(?m)^\s*--[^\n]*", "", stmt).strip()
                    if not re.match(
                        r"(?is)^CREATE\s+(?:TABLE|(?:UNIQUE\s+)?INDEX)\s+", statement
                    ) or re.search(
                        r"(?i)\b(?:AS\s+SELECT|ATTACH|PRAGMA|VIRTUAL|load_extension|readfile|writefile)\b",
                        statement,
                    ):
                        raise ValueError(
                            "Use only CREATE TABLE and CREATE INDEX statements."
                        )
                    conn.execute(statement)
                    stmt = ""
            if stmt.strip():
                raise ValueError("End each schema statement with a semicolon.")
        conn.execute("PRAGMA query_only=ON")
        try:
            detail = [r[3] for r in conn.execute("EXPLAIN QUERY PLAN " + a)]
        except sqlite3.ProgrammingError as e:
            matched = re.search(r"uses (\d+)", str(e))
            if not matched or int(matched[1]) > 500:
                raise ValueError(
                    "Use one SELECT with at most 500 bound variables."
                ) from e
            detail = [
                r[3]
                for r in conn.execute(
                    "EXPLAIN QUERY PLAN " + a, (None,) * int(matched[1])
                )
            ]
        suggestions = []
        for row in detail:
            scan = re.match(r"SCAN (\w+)", row)
            if scan and "USING" not in row:
                table = scan[1]
                fields = {
                    r[1]
                    for r in conn.execute(
                        "SELECT * FROM pragma_table_info(?)", (table,)
                    )
                }
                candidates = [
                    k
                    for k in re.findall(
                        r"(?i)\b([a-z_]\w*)\s*(?:=|<|>|\bIN\b|\bLIKE\b)", a
                    )
                    if k in fields
                ]
                if candidates:
                    col = candidates[0]
                    suggestions.append(
                        f"Test CREATE INDEX idx_{table}_{col} ON {table}({col}); against the real data distribution."
                    )
                else:
                    suggestions.append(
                        "Review full scan of "
                        + table
                        + " against row counts and join filters."
                    )
            if "TEMP B-TREE" in row:
                suggestions.append(
                    "Check whether an index matching the sort or grouping order would help."
                )
        return "\n".join(detail + suggestions) or "No query plan available."
    finally:
        conn.close()


def analytics(p):
    heat = []
    unused = []
    sizes = []
    uses = collections.Counter()
    defined = []
    styles = collections.Counter()
    font_sizes = collections.Counter()
    source = []
    for f, s in forge.workspace(p):
        name = f["name"]
        source.append(s)
        styles.update(v.lower() for v in re.findall(r"(?i)#[0-9a-f]{6}\b", s))
        font_sizes.update(re.findall(r"font-size\s*:\s*(\d+)px", s, re.I))
        if name.endswith(".py"):
            try:
                tree = ast.parse(s)
            except SyntaxError:
                continue
            nodes = list(ast.walk(tree))
            names = {
                n.id
                for n in nodes
                if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)
            }
            uses.update(names)
            uses.update(n.attr for n in nodes if isinstance(n, ast.Attribute))
            for n in nodes:
                if (
                    isinstance(n, (ast.Import, ast.ImportFrom))
                    and getattr(n, "module", "") != "__future__"
                ):
                    for item in n.names:
                        k = item.asname or item.name.partition(".")[0]
                        if k not in names and k != "*":
                            unused.append(f"{name} L{n.lineno} · import {k}")
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    score = 1 + sum(
                        int(
                            isinstance(
                                x,
                                (
                                    ast.If,
                                    ast.For,
                                    ast.While,
                                    ast.ExceptHandler,
                                    ast.IfExp,
                                    ast.AsyncFor,
                                    ast.comprehension,
                                    ast.match_case,
                                ),
                            )
                        )
                        + (len(x.values) - 1 if isinstance(x, ast.BoolOp) else 0)
                        for x in ast.walk(n)
                    )
                    heat.append(
                        dict(name=name, symbol=n.name, score=score, line=n.lineno)
                    )
                    if not n.decorator_list and not n.name.startswith(("__", "test_")):
                        defined.append((name, n))
        elif name.endswith((".js", ".jsx", ".ts", ".tsx")):
            heat.append(
                dict(
                    name=name,
                    symbol="file estimate",
                    score=1
                    + len(re.findall(r"\b(?:if|case|catch|while|for)\b|&&|\|\|", s)),
                    line=1,
                )
            )
    for name, n in defined:
        if not uses[n.name]:
            unused.append(f"{name} L{n.lineno} · function {n.name}")
    text = "\n".join(source)
    for f in db.assets(p):
        name = f["name"]
        if name.startswith("Runs/"):
            continue
        sizes.append(dict(name=name, bytes=f["bytes"]))
        if (
            name.lower().endswith(
                (".png", ".svg", ".jpg", ".woff2", ".gif", ".webp", ".mp3", ".ttf")
            )
            and PurePosixPath(name).name not in text
        ):
            unused.append(name + " · no static reference")
        if name.lower().endswith((".apk", ".zip", ".aab", ".jar", ".whl")):
            try:
                with zipfile.ZipFile(io.BytesIO(db.file(p, f["id"])["data"])) as z:
                    for part in sorted(z.infolist(), key=lambda q: -q.compress_size)[
                        :12
                    ]:
                        sizes.append(
                            dict(
                                name=name + " → " + part.filename,
                                bytes=part.compress_size,
                                inside=True,
                            )
                        )
            except zipfile.BadZipFile:
                pass
    total = sum(r["bytes"] for r in sizes if not r.get("inside"))
    return dict(
        heat=sorted(heat, key=lambda x: -x["score"])[:160],
        unused=unused[:300],
        sizes=sorted(sizes, key=lambda x: -x["bytes"])[:100],
        total=total,
        colors=[x for x, _ in styles.most_common(8)],
        fonts=[int(x) for x, _ in font_sizes.most_common(8)],
    )


@tool(
    "designkit",
    "Generate CSS variables and an HTML component sheet from workspace colors and font sizes. Optionally supply a hex accent.",
    agent=False,
)
def kit(ctx, a):
    data = analytics(ctx.p)
    if a and not re.fullmatch(r"#[0-9a-fA-F]{6}", a):
        raise ValueError("Use a six-digit hex color.")
    colors = list(
        dict.fromkeys(
            ([a] if a else []) + data["colors"] + ["#39edb5", "#101e25", "#e5f5ff"]
        )
    )
    fonts = sorted(set([14, 18, 32] + [x for x in data["fonts"] if 10 <= x <= 80]))
    rgb = [int(colors[0][i : i + 2], 16) for i in [1, 3, 5]]
    ink = (
        "#08111a"
        if sum(x * k for x, k in zip(rgb, [0.299, 0.587, 0.114])) > 150
        else "#ffffff"
    )
    css = (
        ":root{"
        + "".join(f"--color-{i}:{x};" for i, x in enumerate(colors))
        + "".join(f"--font-{i}:{x}px;" for i, x in enumerate(fonts))
        + "--step:8px;--radius:14px;}body{font:var(--font-0) system-ui;color:#e6f6ff;background:#09131a;margin:6vw}button,.badge{border:0;padding:12px;border-radius:var(--radius);background:var(--color-0);color:"
        + ink
        + "}article{border:1px solid #425260;padding:24px;border-radius:var(--radius)}h1{font-size:var(--font-2)}aside{display:flex;flex-wrap:wrap;gap:10px}aside div{padding:16px;border-top:36px solid}"
    )
    ctx.output("design-tokens.css", css)
    ctx.output("tokens.json", json.dumps(dict(colors=colors, fonts=fonts), indent=2))
    return "Design kit · " + ctx.output(
        "design-kit.html",
        '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><style>'
        + css
        + "</style><h1>Design system</h1><aside>"
        + "".join(f'<div style="border-color:{v}">{v}</div>' for v in colors)
        + "</aside><article><h2>Card preview</h2><p>Type scale · "
        + ", ".join(map(str, fonts))
        + ' px</p><button>Continue</button> <span class="badge">Active</span></article>',
    )


def compatibility(p):
    rows = []
    versions = [f"3.{v}" for v in range(10, 16)]
    try:
        from packaging.specifiers import SpecifierSet
        from packaging.requirements import Requirement
    except ImportError:
        return [
            dict(
                name="Python version matrix",
                status="Install packaging for version checks",
                targets={},
            )
        ]

    def matrix(name, rule):
        try:
            test = SpecifierSet(rule)
            rows.append(
                dict(
                    name=name + " " + rule,
                    status=(
                        "host meets"
                        if platform.python_version() in test
                        else "host mismatch"
                    ),
                    targets={v: "yes" if v in test else "no" for v in versions},
                )
            )
        except ValueError:
            rows.append(dict(name=name, status="unparsed", targets={}))

    matrix("Venom host", ">=3.10")
    for f, s in forge.workspace(p):
        if f["name"].endswith("pyproject.toml"):
            m = re.search(r"""(?m)^\s*requires-python\s*=\s*["']([^"']+)""", s)
            if m:
                matrix(f["name"], m[1])
        elif f["name"].endswith("requirements.txt"):
            import importlib.metadata as im

            for line in s.splitlines()[:80]:
                line = line.partition(" #")[0].strip()
                if not line or line.startswith("#"):
                    continue
                try:
                    req = Requirement(line)
                except ValueError:
                    rows.append(dict(name=line[:100], status="unparsed", targets={}))
                    continue
                try:
                    dist = im.distribution(req.name)
                    version = dist.version
                    spec = SpecifierSet(dist.metadata.get("Requires-Python") or "")
                    state = version + (
                        " compatible" if version in req.specifier else " mismatch"
                    )
                except (im.PackageNotFoundError, ValueError):
                    spec = None
                    state = "missing or unknown"
                vals = {}
                for v in versions:
                    enabled = not req.marker or req.marker.evaluate(
                        {"python_version": v, "python_full_version": v + ".0"}
                    )
                    vals[v] = (
                        "skip"
                        if not enabled
                        else "?" if spec is None else "yes" if v in spec else "no"
                    )
                rows.append(dict(name=line[:100], status=state, targets=vals))
    return rows


def readiness(p):
    qa = forge.audit(p)
    matrix = compatibility(p)
    tests = db.query(
        "SELECT id,status FROM jobs WHERE p=? AND (prompt LIKE '/test %' OR prompt='/test' OR prompt LIKE '/regression%' OR prompt LIKE '/migrate%') ORDER BY id DESC LIMIT 12",
        p,
    )
    outstanding = db.one("SELECT count(*) n FROM tasks WHERE p=? AND state!='done'", p)[
        "n"
    ]
    active = db.one(
        "SELECT count(*) n FROM jobs WHERE p=? AND status IN ('queued','waiting','paused')",
        p,
    )["n"]
    checks = [
        {
            "name": "Source checks",
            "result": (
                "no inputs" if not qa["files"] else "review" if qa["issues"] else "pass"
            ),
            "detail": str(qa["issues"]) + " findings",
        },
        {
            "name": "Test history",
            "result": (
                "unverified"
                if not tests
                else "pass" if all(t["status"] == "done" for t in tests) else "review"
            ),
            "detail": ", ".join("#" + str(t["id"]) + " " + t["status"] for t in tests)
            or "Run /test, /regression or /migrate first.",
        },
        {
            "name": "Compatibility",
            "result": (
                "review"
                if any(
                    "mismatch" in r["status"] or "missing" in r["status"]
                    for r in matrix
                )
                else "unverified" if any(not r["targets"] for r in matrix) else "pass"
            ),
            "detail": str(len(matrix)) + " rules inspected",
        },
        {
            "name": "Open tasks",
            "result": "review" if outstanding else "pass",
            "detail": str(outstanding) + " incomplete",
        },
        {
            "name": "Pending missions",
            "result": "review" if active else "pass",
            "detail": str(active) + " pending",
        },
    ]
    return {"checks": checks, "matrix": matrix, "qa": qa["files"][:50], **analytics(p)}


@tool(
    "release",
    "Review latest test outcomes, static quality, runtime dependencies and pending tasks.",
    agent=False,
)
def release(ctx, a):
    data = readiness(ctx.p)
    ctx.output("readiness.json", json.dumps(data, indent=2))
    return "\n".join(
        r["name"] + " · " + r["result"] + " · " + r["detail"] for r in data["checks"]
    )


@tool(
    "unused",
    "Inspect potentially unused Python imports, unreferenced functions and static assets.",
    agent=False,
)
def unused(ctx, a):
    return (
        "\n".join(analytics(ctx.p)["unused"])
        or "No candidates found with these static checks."
    )


@tool(
    "sizes",
    "Rank workspace files and large compressed members of ZIP, APK, AAB and JAR files.",
    agent=False,
)
def sizes(ctx, a):
    data = analytics(ctx.p)
    return f"{data['total']:,} project bytes\n" + "\n".join(
        f"{r['bytes']:,} · {r['name']}" for r in data["sizes"]
    )


@tool(
    "compat",
    "Compare Python dependencies and their declared runtime versions for Python 3.10–3.15.",
    agent=False,
)
def compat(ctx, a):
    return json.dumps(compatibility(ctx.p), indent=2)
