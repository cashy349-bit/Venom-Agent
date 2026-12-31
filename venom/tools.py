"""Deterministic tools, also callable by configured language models."""

import ast
import csv
import difflib
import html
import io
import json
import math
import operator
import os
import re
import time
import statistics
from collections import Counter, defaultdict
from pathlib import PurePosixPath
from . import config as c, store as db, plusdata as pd

TOOLS = {}


def tool(name, help, approval=False, agent=True):
    def add(fn):
        if name not in c.DISABLED:
            TOOLS[name] = dict(
                name=name, help=help, approval=approval, agent=agent, fn=fn
            )
        return fn

    return add


class Context:
    def __init__(self, row):
        self.p = row["p"]
        self.id = row["id"]
        self.row = row
        self.files = [db.file(self.p, i) for i in json.loads(row["files"])]
        self.previous = ""

    def log(self, title, body):
        db.audit(self.id, title, body)

    def save(self, name, data):
        from .engine import alive

        alive(self)
        idx = db.put(self.p, name, data, self.id)
        self.log("File", f"{name} · version #{idx}")
        return name

    def output(self, suffix, data):
        return self.save(f"Runs/{self.id}/{suffix}", data)

    def text(self, arg=""):
        text = "\n\n".join([arg] + [extract(f) for f in self.files]).strip()
        if not text:
            raise ValueError(
                "Attach a document, select a project file or add text after the command."
            )
        return text[:240000]

    def first(self):
        if not self.files:
            raise ValueError(
                "Attach a file with the plus button or select one from Files."
            )
        return self.files[0]


def redact(value):
    value = re.sub(
        r"(?i)\b(api[_ -]?key|password|secret|access_token|authorization)\s*[:=]\s*(?:bearer\s+)?[^\s,;]{4,}",
        r"\1=[redacted]",
        value,
    )
    value = re.sub(
        r"\b(?:sk-|ghp_|github_pat_|AIza)[a-zA-Z0-9_-]{15,}", "[redacted]", value
    )
    return re.sub(
        r"-----BEGIN [^\n]*PRIVATE KEY-----.*?-----END [^\n]*PRIVATE KEY-----",
        "[redacted PEM]",
        value,
        flags=re.S,
    )


def extract(f):
    ext = PurePosixPath(f["name"]).suffix.lower()
    raw = f["data"]
    stream = io.BytesIO(raw)
    try:
        if ext == ".pdf":
            from pypdf import PdfReader

            return "\n".join(
                (page.extract_text() or "")[:30000]
                for page in PdfReader(stream).pages[:60]
            )[:240000]
        if ext == ".docx":
            from docx import Document

            doc = Document(stream)
            return "\n".join(
                [p.text for p in doc.paragraphs]
                + [
                    "\t".join(c.text for c in r.cells)
                    for t in doc.tables
                    for r in t.rows
                ]
            )[:240000]
        if ext == ".pptx":
            from pptx import Presentation

            return "\n".join(
                s.text
                for slide in Presentation(stream).slides
                for s in slide.shapes
                if hasattr(s, "text")
            )[:240000]
        if ext == ".xlsx":
            import openpyxl

            book = openpyxl.load_workbook(stream, data_only=True, read_only=True)
            out = io.StringIO()
            writer = csv.writer(out)
            for r in book.active.iter_rows(
                max_col=min(100, book.active.max_column or 100), values_only=True
            ):
                writer.writerow(r)
                if out.tell() > 240000:
                    break
            book.close()
            return out.getvalue()
        if b"\x00" in raw[:8192]:
            raise ValueError("This is a binary file. Try /ocr, /media, or Vision mode.")
        return raw[:240000].decode("utf-8-sig", errors="replace")
    except ImportError as exc:
        raise ValueError(
            "Install the optional document dependencies in requirements-extras.txt."
        ) from exc


def words(text):
    stop = set(
        "this some which there have your that these those with from about they will would were what their more than very also when then like make into should only after over using just been them could other much through because where each here must being does often while before but for the and are can you our not has its was how may any".split()
    )
    return [w for w in re.findall(r"[\w-]{3,}", text.lower()) if w not in stop]


def summary(text, count=6):
    lines = list(
        dict.fromkeys(
            x.strip()[:1100]
            for x in re.split(r"(?<=[.!?。])\s+|\n+", text)
            if x.strip()
        )
    )[:4000]
    if not lines:
        return "No extractable text. For scanned pages, run OCR first."
    freq = Counter(words(text))

    def score(i):
        terms = set(words(lines[i]))
        return sum(math.log1p(freq[t]) for t in terms) / math.sqrt(
            5 + len(terms)
        ) + 0.6 / (1 + i)

    chosen = sorted(sorted(range(len(lines)), key=score, reverse=True)[:count])
    return "\n".join("• " + lines[i] for i in chosen)


@tool("help", "Show local commands and prerequisites")
def help_(ctx, a):
    return (
        "Built-in commands\n\n"
        + "\n".join(
            "/" + k + " — " + t["help"] + (" [approval]" if t["approval"] else "")
            for k, t in sorted(TOOLS.items())
        )
        + "\n\nUse Workflow for one command per line. Insert {{last}} to reuse the previous result."
    )


@tool(
    "summarize",
    "Extract key sentences, terms and action items from text or attached files",
)
def summarize(ctx, a):
    text = ctx.text(a)
    freq = Counter(words(text))
    actions = [
        s.strip()
        for s in re.split(r"\n|(?<=\.) ", text)
        if re.search(
            r"(?i)\b(todo|deadline|action|assigned|due|must|need to|follow.up|by (?:mon|fri|tue|wed|thu|sat|sun))",
            s,
        )
    ]
    return (
        f"Key points · {len(text.split()):,} words reviewed\n\n"
        + summary(text)
        + "\n\nTop terms\n"
        + ", ".join(t for t, _ in freq.most_common(8))
        + (
            "\n\nAction candidates\n" + "\n".join("• " + a[:400] for a in actions[:12])
            if actions
            else ""
        )
    )


@tool("compare", "Show a unified text diff for two attachments")
def compare(ctx, a):
    if len(ctx.files) != 2:
        raise ValueError("Select exactly two versions or documents in Files.")
    x, y = ctx.files
    return (
        "\n".join(
            difflib.unified_diff(
                extract(x).splitlines()[:4000],
                extract(y).splitlines()[:4000],
                x["name"],
                y["name"],
                lineterm="",
            )
        )[:35000]
        or "The extracted text matches."
    )


@tool("calc", "Evaluate arithmetic such as (42 * 9) / 7")
def calc(ctx, a):
    ops = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
    }

    def visit(n):
        if type(n) == ast.Constant and type(n.value) in (int, float):
            val = n.value
        elif type(n) == ast.UnaryOp and type(n.op) in ops:
            val = ops[type(n.op)](visit(n.operand))
        elif type(n) == ast.BinOp and type(n.op) in ops:
            x, y = visit(n.left), visit(n.right)
            if isinstance(n.op, ast.Pow) and abs(y) > 50:
                raise ValueError("Exponent exceeds 50.")
            val = ops[type(n.op)](x, y)
        else:
            raise ValueError("Use numbers, parentheses and + - * / % // **.")
        if type(val) not in (float, int) or abs(val) > 1e100 or not math.isfinite(val):
            raise ValueError("Result outside calculator range.")
        return val

    if len(a) > 240:
        raise ValueError("Expression too long.")
    return f'{a} = {visit(ast.parse(a.strip().replace("^","**"),mode="eval").body)}'


def records(ctx, a):
    text = ctx.text(a)
    data = list(csv.DictReader(io.StringIO(text)))
    if not data:
        raise ValueError("Supply a CSV file or a CSV header and at least one row.")
    return data


def number(x):
    try:
        f = float(re.sub(r"[$₹€£, ]", "", str(x)))
        return f if math.isfinite(f) else None
    except ValueError:
        return None


@tool("stats", "Compute column statistics for an attached CSV or XLSX table")
def stats(ctx, a):
    rows = records(ctx, a)
    lines = [f"{len(rows):,} rows · {len(rows[0])} columns"]
    for k in list(rows[0])[:100]:
        v = [r.get(k) for r in rows if r.get(k)]
        nums = [number(x) for x in v]
        lines.append(f"\n{k} · {len(rows)-len(v)} blank")
        if v and None not in nums:
            lines.append(
                f"Sum {sum(nums):,.3f}   Mean {statistics.mean(nums):,.3f}   Median {statistics.median(nums):,.3f}\nRange {min(nums):,} – {max(nums):,}"
            )
        else:
            lines.append(
                "Most common: "
                + ", ".join(
                    f"{x} ({n})" for x, n in Counter(map(str, v)).most_common(4)
                )
            )
    return "\n".join(lines)


@tool("expenses", "Group CSV amounts by category. Headers: category,amount")
def expenses(ctx, a):
    from .progress import record, render_report

    return render_report(ctx, record(ctx, a))


@tool("plan", "Build a milestone checklist for a goal")
def plan(ctx, a):
    goal = ctx.text(a)
    items = [
        x.strip(" .-")
        for x in re.split(r"[\n;]+|\s+then\s+|\s+and\s+", goal, flags=re.I)
        if x.strip()
    ][:15]
    dev = bool(
        re.search(
            r"(?i)\b(app|site|code|project|software|api|backend|frontend|build|website|bot)\b",
            goal,
        )
    )
    work = (
        [
            "Define inputs, output and one acceptance test",
            "Create a minimal working implementation",
            "Test a successful case and an invalid input",
            "Record the startup steps and unresolved risks",
        ]
        if dev
        else [
            "Define one observable success criterion",
            "Gather the required materials and check dependencies",
            "Complete the first pass",
            "Compare the result with the criterion and record gaps",
        ]
    )
    return (
        "Mission plan\n\n"
        + "\n\n".join(
            f"{i+1}. {item[:400]}\n" + "\n".join("[ ] " + s for s in work)
            for i, item in enumerate(items)
        )
        + "\n\nDelivery\n[ ] Confirm all requested outputs are present\n[ ] Review outstanding decisions with the owner"
    )


@tool("remember", "Save a project fact or preference", True)
def remember(ctx, a):
    db.memory(ctx.p, a, source="Mission #" + str(ctx.id))
    return "Saved to project memory: " + a


@tool("recall", "Retrieve matching project notes")
def recall(ctx, a):
    rows = pd.memories(ctx.p, ctx.row["agent"], a)
    if a:
        rows = [
            r
            for r in rows
            if any(
                t in r["body"].lower() or t in r["tag"].lower()
                for t in a.lower().split()
            )
        ]
    return (
        "\n".join(f"[{r['tag']}] {r['body']}" for r in rows[:30])
        or "No matching memories."
    )


@tool("brief", "Summarize project activity, open issues, schedules and priorities")
def brief(ctx, a):
    p = ctx.p
    runs = db.query(
        "SELECT prompt,status FROM jobs WHERE p=? AND id!=? ORDER BY id DESC LIMIT 100",
        p,
        ctx.id,
    )
    files = db.assets(p)
    schedules = db.query(
        "SELECT due,spec FROM schedules WHERE p=? AND active=1 ORDER BY due", p
    )
    notes = pd.memories(p, ctx.row["agent"])
    recent = "\n".join("• " + r["status"] + " · " + r["prompt"][:96] for r in runs[:6])
    due = "\n".join(
        time.strftime("%d %b %H:%M", time.localtime(r["due"]))
        + " · "
        + json.loads(r["spec"])["prompt"][:90]
        for r in schedules[:5]
    )
    failed = sum(r["status"] in ("failed", "waiting", "paused") for r in runs)
    return (
        f"Project brief · {time.strftime('%d %b %Y')}\n\n{len(files)} current files · {len(notes)} memories · {len(schedules)} automations\n{failed} runs need attention in the last {len(runs)}.\n\nRecent activity\n"
        + (recent or "Your first mission is running.")
        + "\n\nUp next\n"
        + (due or "No scheduled work.")
        + "\n\nPriority notes\n"
        + (
            "\n".join("• " + n["body"][:200] for n in notes[:5])
            or "Add an objective in Memory to include it here."
        )
    )


@tool("files", "List project file names, sizes and version IDs")
def files(ctx, a):
    return (
        "\n".join(
            f"{f['name']} · {f['bytes']} bytes · #{f['id']}"
            for f in db.assets(ctx.p)
            if a.lower() in f["name"].lower()
        )
        or "No matching files."
    )


@tool("read", "Extract text from an attachment or specified project file name")
def read(ctx, a):
    return extract(db.file(ctx.p, a)) if a else ctx.text()


@tool("find", "Search text across project files")
def find(ctx, a):
    if not a:
        raise ValueError("Enter a search phrase.")
    results = []
    for f in db.assets(ctx.p)[:150]:
        if f["bytes"] > 600000:
            continue
        try:
            body = extract(db.file(ctx.p, f["id"]))
        except Exception:
            continue
        for i, line in enumerate(body.splitlines(), 1):
            if a.casefold() in line.casefold():
                results.append(f"{f['name']}:{i}  {line[:260]}")
                if len(results) >= 70:
                    return "\n".join(results)
    return "\n".join(results) or "No matching lines."


@tool(
    "write",
    "Create a file or save a revision. Input: relative name, newline, then full content",
    True,
)
def write(ctx, a):
    name, sep, body = a.partition("\n")
    if not sep or not body.strip():
        raise ValueError(
            "Supply a file name and then the full content on the next line."
        )
    return "Saved " + ctx.save(name, body)


@tool("report", "Save text or an attached document as a printable HTML report", True)
def report(ctx, a):
    body = html.escape(ctx.text(a))
    name = ctx.output(
        "report.html",
        '<!doctype html><meta charset="utf-8"><title>Venom report</title><style>body{margin:8%;font:16px/1.7 system-ui;color:#15272b}b{color:#00866c;letter-spacing:3px}article{white-space:pre-wrap;overflow-wrap:anywhere}</style><b>VENOM AGENT / REPORT</b><hr><article>'
        + body
        + "</article>",
    )
    return "Saved " + name + ". Open its preview in Files or download to print."


@tool("redact", "Mask common credential patterns, email addresses and phone numbers")
def clean(ctx, a):
    body = redact(ctx.text(a))
    body = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[email]", body)
    return re.sub(r"(?<!\w)\+?\d[\d ()-]{7,}\d(?!\w)", "[number]", body)


@tool(
    "map", "Map Python imports and symbols, JavaScript imports and files in a project"
)
def code_map(ctx, a):
    out = []
    for f in (ctx.files or db.assets(ctx.p))[:120]:
        name = f["name"]
        if name.endswith((".py", ".js", ".ts", ".tsx", ".jsx")):
            source = extract(db.file(ctx.p, f["id"]))
            if name.endswith(".py"):
                try:
                    tree = ast.parse(source)
                except SyntaxError as e:
                    out.append(f"{name} · {e.msg} on line {e.lineno}")
                    continue
                deps = [
                    t.module or "."
                    for t in ast.walk(tree)
                    if isinstance(t, ast.ImportFrom)
                ]
                deps += [
                    k.name
                    for t in ast.walk(tree)
                    if isinstance(t, ast.Import)
                    for k in t.names
                ]
                symbols = [
                    t.name
                    for t in tree.body
                    if isinstance(
                        t, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
                    )
                ]
            else:
                deps = re.findall(
                    r"""(?:from\s+|require\(|import\s+)["']([^"']+)""", source
                )
                symbols = re.findall(r"(?:function|class)\s+(\w+)", source)
            out.append(
                f"{name}\n  Imports: "
                + ", ".join(sorted(set(deps)))
                + "\n  Defines: "
                + ", ".join(symbols)
            )
        else:
            out.append(name)
    return "\n\n".join(out) or "Add source files to map the project."


@tool(
    "audit",
    "Check attached Python syntax, JSON, unresolved markers and possible embedded secrets",
)
def audit(ctx, a):
    ctx.first()
    alerts = []
    for f in ctx.files:
        name = f["name"]
        src = extract(f)
        try:
            if name.endswith(".py"):
                ast.parse(src)
            elif name.endswith(".json"):
                json.loads(src)
        except (ValueError, SyntaxError) as e:
            alerts.append(f"{name} · {e}")
        for i, line in enumerate(src.splitlines(), 1):
            if redact(line) != line:
                alerts.append(
                    f"{name}:{i} · Possible secret. Remove from source and review exposure."
                )
            if line.startswith(("<<<<<<< ", ">>>>>>> ")):
                alerts.append(f"{name}:{i} · Unresolved merge marker.")
            if re.search(r"\b(TODO|FIXME)\b", line):
                alerts.append(f"{name}:{i} · Unresolved task.")
    return f"Checked {len(ctx.files)} files with local rules.\n" + (
        "\n".join(alerts[:100]) or "No issues found by these limited checks."
    )


@tool("review", "Review failed runs and repeated errors for this project")
def review(ctx, a):
    errors = db.query(
        "SELECT answer FROM jobs WHERE p=? AND status='failed' ORDER BY id DESC LIMIT 100",
        ctx.p,
    )
    freq = Counter(r["answer"][:160] for r in errors)
    feedback = db.query(
        "SELECT * FROM ratings WHERE p=? ORDER BY j DESC LIMIT 10", ctx.p
    )
    return (
        f"{len(errors)} recent failures\n"
        + "\n".join(f"{v} × {k}" for k, v in freq.most_common(10))
        + "\n\nFeedback\n"
        + "\n".join(str(r["rating"]) + " · " + r["feedback"] for r in feedback)
    )


@tool("remind", "Create a one-time reminder, e.g. /remind 30m Check the build", True)
def remind(ctx, a):
    match = re.fullmatch(r"(\d{1,5})([mhd])\s+(.+)", a, re.S)
    if not match or not int(match[1]):
        raise ValueError(
            "Use /remind 15m message, /remind 2h message or /remind 1d message."
        )
    if "notify" not in TOOLS:
        raise ValueError("Notify is disabled.")
    due = db.now() + int(match[1]) * dict(m=60, h=3600, d=86400)[match[2]]
    db.write(
        "INSERT INTO schedules(p,spec,period,due,active) VALUES(?,?,0,?,1)",
        ctx.p,
        json.dumps({"prompt": "/notify " + match[3]}),
        due,
    )
    return "Scheduled for " + time.strftime("%d %b %Y %H:%M", time.localtime(due))


@tool("notify", "Display a message in a completed run", agent=False)
def notify(ctx, a):
    return "Reminder · " + a


@tool("graph", "List shared topics between stored project memories")
def graph(ctx, a):
    items = pd.memories(ctx.p, ctx.row["agent"])[:100]
    index = defaultdict(list)
    for r in items:
        for w in set(words(r["body"])):
            index[w].append(str(r["id"]))
    return (
        "\n".join(
            f"{k} → notes {', '.join(ids)}"
            for k, ids in sorted(index.items())
            if len(ids) > 1
        )
        or "No shared terms between notes yet."
    )


@tool("sample", "Run an offline sample analysis and save a report in Files", True)
def sample(ctx, a):
    data = "channel,visits,orders\nSearch,1200,84\nSocial,850,34\nDirect,410,39\n"
    ctx.output("example.csv", data)
    result = (
        "Demo · Sample traffic by channel\n\n"
        + stats(ctx, data)
        + "\n\nConversion by channel\n"
        + "\n".join(
            f"{r['channel']} · {int(r['orders'])/int(r['visits']):.1%}"
            for r in records(ctx, data)
        )
    )
    ctx.output("analysis.md", result)
    return result
