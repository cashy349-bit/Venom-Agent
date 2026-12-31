"""Project cart and approved public-page comparisons."""

import json, re, time
from decimal import Decimal
from . import store as db, plusdata as pd, connections as net
from .tools import tool, summary


def cart(p, payload=None):
    if payload is None:
        payload = pd.get(p, "cart", {"items": [], "codes": []})
    items = payload["items"]
    codes = payload.get("codes", [])
    if len(items) > 150 or len(codes) > 100:
        raise ValueError("Up to 150 products and 100 offers.")

    def amt(v):
        return Decimal(str(pd.finite(v, 0, 1e9)))

    total = sum(
        (amt(x["price"]) * int(pd.finite(x.get("qty", 1), 1, 1000)) for x in items),
        Decimal(0),
    )
    offers = []
    for x in codes:
        if amt(x.get("min", 0)) > total:
            continue
        saving = min(
            total,
            amt(x.get("flat", 0)) + total * amt(x.get("percent", 0)) / 100,
            amt(x.get("cap", 1e9)),
        )
        offers.append(
            dict(
                code=str(x["code"])[:60],
                discount=round(float(saving), 2),
                net=round(float(total - saving), 2),
            )
        )
    offers.sort(key=lambda x: x["net"])
    pd.put(p, "cart", {"items": items, "codes": codes})
    return dict(total=round(float(total), 2), offers=offers, items=items, codes=codes)


@tool(
    "cart",
    "Store a workspace shopping list and compare supplied coupon rules. Pass JSON items and codes or leave blank.",
    agent=False,
)
def shopping(ctx, a):
    return json.dumps(cart(ctx.p, json.loads(a) if a else None), indent=2)


@tool(
    "stock",
    "Check a permitted HTTPS product URL, optionally followed by a stock phrase. Schedule for alerts.",
    True,
    False,
)
def stock(ctx, a):
    url, _, phrase = a.strip().partition(" ")
    body = " ".join(net.page(url).text).casefold()
    available = (
        phrase.casefold() in body
        if phrase
        else bool(re.search(r"\b(?:in stock|add to cart|buy now)\b", body))
        and not re.search(
            r"\b(?:out of stock|sold out|unavailable|not in stock)\b", body
        )
    )
    old = pd.get(ctx.p, "product:" + url)
    pd.put(ctx.p, "product:" + url, available)
    if available and not old:
        db.write(
            "INSERT INTO messages(p,sender,kind,body,ts) VALUES(?,?,?,?,?)",
            ctx.p,
            "Availability",
            "stock",
            url + " matched availability text",
            time.time(),
        )
        return "Stock alert · " + url + " matched page text."
    return ("Available · " if available else "No matching availability text · ") + url


@tool(
    "webcompare",
    "Compare 2–5 approved HTTPS pages, their shared terms, page titles, prices and summaries.",
    True,
    False,
)
def compare(ctx, a):
    urls = a.split()
    out = []
    sets = []
    if not 2 <= len(urls) <= 5:
        raise ValueError("Give 2–5 approved URLs separated by spaces.")
    for i, url in enumerate(urls, 1):
        r = net.page(url)
        text = " ".join(r.text)[:30000]
        sets.append(set(re.findall(r"\w{5,}", text.casefold())))
        prices = re.findall(r"(?:[$€₹£]|INR|USD|EUR)\s*[\d.,]+", text)
        out.append(
            f"[{i}] {r.page}\n{url}\n"
            + ", ".join(dict.fromkeys(prices[:10]))
            + "\n"
            + summary(text, 2)
        )
    return (
        "Shared terms · "
        + ", ".join(sorted(set.intersection(*sets))[:20])
        + "\n\n"
        + "\n\n".join(out)
    )
