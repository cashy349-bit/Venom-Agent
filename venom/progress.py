"""Explicit recovery semantics, local measurements and transparent task routing."""

import csv
import io
import re
import json
from decimal import Decimal
from difflib import get_close_matches
from . import store as db
from .tools import TOOLS, extract, tool, redact


class ProviderDeclined(Exception):
    pass


def refusal(msg, finish):
    if finish in ("content_filter", "safety", "blocked") or msg.get("refusal"):
        raise ProviderDeclined("The provider declined this part of the request.")


def suggestions(name):
    matches = get_close_matches(name, sorted(TOOLS), n=3, cutoff=0.53)
    return (
        (" Did you mean " + ", ".join("/" + n for n in matches) + "?")
        if matches
        else " Open Toolbox to select a command."
    )


def record(ctx, args):
    # Work in cents. Never silently truncate a financial file or guess a currency conversion.
    if ctx.files:
        if len(ctx.files) != 1:
            raise ValueError("Select one expense file at a time.")
        f = ctx.first()
        if f["name"].lower().endswith(".csv"):
            text = f["data"].decode("utf-8-sig")
        else:
            text = extract(f)
            if len(text) >= 240000:
                raise ValueError("Expense data may be truncated. Use a CSV file.")
        src = f["name"] + " · revision #" + str(f["id"])
    else:
        text = args
        src = "Inline CSV"
    rows = csv.DictReader(io.StringIO(text.strip()), strict=True)
    headers = [k.strip().casefold() for k in (rows.fieldnames or [])]
    if not {"category", "amount"} <= set(headers) or len(set(headers)) != len(headers):
        raise ValueError("Use one CSV with unique category and amount headers.")
    d = {}
    currencies = set()
    count = 0
    for n, r in enumerate(rows, 2):
        row = {str(k).strip().casefold(): str(v or "").strip() for k, v in r.items()}
        if None in r:
            raise ValueError(
                f"Row {n} has too many columns. Quote values that contain commas."
            )
        value = row["amount"]
        unit = row.get("currency", "").upper()
        if unit:
            if not re.fullmatch("[A-Z]{3}", unit):
                raise ValueError(f"Invalid currency code on row {n}.")
            currencies.add(unit)
        if value[:1] in {"$", "₹", "€", "£"}:
            currencies.add({"$": "USD", "₹": "INR", "€": "EUR", "£": "GBP"}[value[0]])
            value = value[1:].strip()
        if len(currencies) > 1:
            raise ValueError(
                "Mixed currencies detected. Split by currency before adding amounts."
            )
        if len(value) > 22 or not re.fullmatch(
            r"[+-]?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d{1,2})?", value
        ):
            raise ValueError(
                f"Row {n} needs an amount with at most two decimal places."
            )
        value = int(Decimal(value.replace(",", "")) * 100)
        label = row["category"] or "Other"
        if len(label) > 150 or any(ord(ch) < 32 for ch in label):
            raise ValueError("Category names must be short, single-line labels.")
        d[label] = d.get(label, 0) + value
        count += 1
        if len(d) > 500:
            raise ValueError("Use at most 500 categories for the on-screen report.")
    if not d:
        raise ValueError("No expense rows found.")
    return dict(values=d, currency=next(iter(currencies), ""), rows=count, source=src)


def render_report(ctx, data, kind="full"):
    d = data["values"]

    def money(v):
        return (
            data["currency"] + " " if data["currency"] else ""
        ) + f"{Decimal(v)/100:,.2f}"

    order = sorted(d, key=lambda k: (-d[k], k.casefold()))
    body = "\n".join(k + "   " + money(d[k]) for k in order)
    if kind in ("highest", "lowest"):
        target = (max if kind == "highest" else min)(d.values())
        names = [k for k in order if d[k] == target]
        body = (
            kind.capitalize()
            + " category total\n"
            + "\n".join(k + "   " + money(target) for k in names)
        )
        if len(names) > 1:
            body += f"\n{len(names)} categories tied."
    elif kind == "list":
        body = "\n".join("• " + k + "   " + money(d[k]) for k in order)
    else:
        body = "Total " + money(sum(d.values())) + "\n\n" + body
    ctx.log(
        "Verified", f"{data['rows']} rows · {len(d)} categories · " + data["source"]
    )
    ctx.numbers = data
    return body


def route(ctx):
    if "expenses" not in TOOLS or ctx.row["mode"] not in ("Agent", "Chat"):
        return None
    q = ctx.row["prompt"].lower().strip()
    if len(q) > 270 or q.startswith("/"):
        return None
    prev = None
    if ctx.row["parent"]:
        parent = db.job(ctx.p, ctx.row["parent"])
        if parent["status"] == "done":
            prev = json.loads(parent["checkpoint"]).get("numbers")
        if ctx.files and parent["files"] != ctx.row["files"]:
            prev = None
    match_high = re.search(r"\b(highest|largest|most|biggest|max|maximum)\b", q)
    match_low = re.search(r"\b(lowest|smallest|least|min|minimum)\b", q)
    if match_high and match_low:
        return None
    asks_amount = re.search(
        r"\b(category|categories|spent|expense|expenses|spending|costs?|amounts?|totals?)\b",
        q,
    )
    if not asks_amount and not (
        prev
        and re.fullmatch(
            r"(?:which|what|what's|show|give me|and|the|was|one|is|total|highest|lowest|most|least|[ ?!.])+",
            q,
        )
        and (match_high or match_low)
    ):
        return None
    if re.search(
        r"\b(recommend|forecast|explain|why|write|translate|email|save|send|second|third|next|predict|plot|chart|average|median|per|excluding|except|compare|and then)\b",
        q,
    ):
        return None
    if prev and (match_high or match_low or "bullet" in q or "total" in q):
        kind = (
            "highest"
            if match_high
            else "lowest" if match_low else "list" if "bullet" in q else "full"
        )
        return prev, kind
    if (
        len(ctx.files) == 1
        and ctx.files[0]["name"].lower().endswith(".csv")
        and re.search(r"\b(expenses?|spending|spent|category|categories)\b", q)
    ):
        header = ctx.files[0]["data"][:1024].lower().split(b"\n")[0]
        if (
            b"category" in header
            and b"amount" in header
            and (
                match_high
                or match_low
                or re.fullmatch(
                    r"(?:show|list|summarize|calculate|group|total|give)[\w ]{1,60}(?:expenses|spending|by category|expense totals)[?.!]*",
                    q,
                )
            )
        ):
            return record(ctx, ""), (
                "highest" if match_high else "lowest" if match_low else "full"
            )
    return None


@tool(
    "preflight",
    "Preview command names, tool availability and review requirements without running anything",
    agent=False,
)
def preflight(ctx, a):
    result = []
    for line in a.splitlines()[:16]:
        k = line.strip().split(" ", 1)[0].lstrip("/").lower()
        if k in TOOLS:
            item = TOOLS[k]
            result.append(
                f"/{k} · {item['help']}"
                + (" · may require approval" if item["approval"] else "")
            )
        elif k:
            result.append(f"/{k} · unavailable." + suggestions(k))
    return "Preview only · no steps run\n" + (
        "\n".join(result) or "Provide commands on separate lines."
    )


@tool("recover", "List failed or partial missions and show how much progress was saved")
def recover(ctx, a):
    jobs = db.query(
        "SELECT id,status,prompt,checkpoint FROM jobs WHERE p=? AND status IN ('partial','failed','blocked','paused') ORDER BY updated DESC LIMIT 25",
        ctx.p,
    )
    return (
        "\n".join(
            f"#{r['id']} · {r['status']} · {json.loads(r['checkpoint']).get('cursor',0)} steps processed · {redact(r['prompt'].splitlines()[0])[:100]}"
            for r in jobs
        )
        or "No unfinished missions found."
    )
