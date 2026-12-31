"""Bounded public HTTPS reading and operator-configured connections."""

from html.parser import HTMLParser
import difflib
import http.client
import ipaddress
import json
import re
import socket
import ssl
import time
from urllib.parse import urlsplit, urlencode, quote
import urllib.request
import urllib.error
from .tools import tool, redact, summary
from . import config as c, store as db


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **kw):
        return None


def service(url, body=None, headers=None, timeout=50, limit=3000000):
    from . import plusdata as pd

    if pd.operator.get() is not None:
        pd.destination(pd.operator.get(), url)
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode() if body is not None else None,
        headers={
            "User-Agent": "VenomAgent/1.3",
            "Content-Type": "application/json",
            **(headers or {}),
        },
    )
    try:
        with urllib.request.build_opener(NoRedirect).open(
            req, timeout=timeout
        ) as response:
            data = response.read(limit + 1)
            if len(data) > limit:
                raise ValueError("Response exceeded size limit.")
            return json.loads(data)
    except urllib.error.HTTPError as e:
        kind = RuntimeError if e.code in (408, 429, 500, 502, 503, 504) else ValueError
        raise kind(
            f"Service returned HTTP {e.code}. Check endpoint, credentials, rate limits and model ID."
        ) from None
    except (OSError, ValueError):
        raise RuntimeError(
            "Service unavailable or invalid JSON. Check your connection and service configuration."
        ) from None


class Reader(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hidden = 0
        self.text = []
        self.links = []
        self.forms = []
        self.title = False
        self.page = ""

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("script", "style", "noscript", "template"):
            self.hidden += 1
        if tag == "title":
            self.title = True
        if tag == "a" and attrs.get("href", "") and len(self.links) < 50:
            self.links.append(attrs["href"][:400])
        if tag in ("input", "textarea", "select"):
            self.forms.append(f"{attrs.get('name','field')} ({attrs.get('type',tag)})")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "template"):
            self.hidden = max(0, self.hidden - 1)
        if tag == "title":
            self.title = False

    def handle_data(self, data):
        if self.title:
            self.page += data.strip()
        if not self.hidden and data.strip():
            self.text.append(" ".join(data.split()))


def page(url):
    p = urlsplit(url.strip())
    host = p.hostname
    if (
        not host
        or p.scheme != "https"
        or p.username is not None
        or p.port not in (None, 443)
        or host not in c.DOMAINS
        or not re.fullmatch(r"[a-z0-9.-]+", host)
    ):
        raise ValueError(
            "Web access needs an HTTPS URL with an exact public host allowed in WEB_HOSTS. No custom ports."
        )
    ips = [r[4][0] for r in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)]
    if not ips or not all(
        ipaddress.ip_address(v).is_global and not ipaddress.ip_address(v).is_multicast
        for v in ips
    ):
        raise ValueError("Only public destinations are supported.")
    cli = http.client.HTTPSConnection(
        host, timeout=12, context=ssl.create_default_context()
    )
    cli._create_connection = lambda addr, *args, **kw: socket.create_connection(
        (ips[0], 443), 12
    )
    try:
        cli.request(
            "GET",
            quote(p.path or "/", safe="/%:;@-_.~")
            + ("?" + quote(p.query, safe="=&%+-_.~") if p.query else ""),
            headers={
                "User-Agent": "VenomAgent/1.3",
                "Accept": "text/html,text/plain,application/json",
            },
        )
        response = cli.getresponse()
        if response.status != 200:
            raise ValueError(
                f"HTTP {response.status}. Use the final URL. Redirects are off."
            )
        if response.headers.get_content_type() not in (
            "text/html",
            "text/plain",
            "application/json",
            "application/xhtml+xml",
        ):
            raise ValueError("Only HTML, JSON and plain text pages are supported.")
        src = response.read(1000000).decode("utf-8", "replace")
        info = Reader()
        info.feed(src)
        return info
    finally:
        cli.close()


@tool("fetch", "Extract text and links from an allowed public HTTPS page", True)
def fetch(ctx, a):
    r = page(a)
    return a + "\n" + "\n".join(r.text)[:16000] + "\nLinks\n" + "\n".join(r.links[:15])


@tool("watch", "Compare a public page against its last saved text", True)
def watch(ctx, a):
    r = page(a)
    body = "\n".join(r.text)[:50000]
    old = db.one("SELECT * FROM watches WHERE p=? AND url=?", ctx.p, a)
    db.write(
        "INSERT OR REPLACE INTO watches VALUES(?,?,?,?)", ctx.p, a, body, time.time()
    )
    if not old:
        return "Baseline saved · " + r.page + "\n" + summary(body, 3)
    diff = "\n".join(
        difflib.unified_diff(
            old["body"].splitlines(), body.splitlines(), n=2, lineterm=""
        )
    )
    return ("Changes · " + a + "\n" + diff[:18000]) if diff else "No changes · " + a


@tool(
    "research",
    "Summarize up to five allowed HTTPS URLs separated by spaces and cite them",
    True,
)
def research(ctx, a):
    from concurrent.futures import ThreadPoolExecutor

    def inspect(item):
        i, url = item
        try:
            r = page(url)
            return (
                f'[{i}] {r.page}\n{url} · retrieved {time.strftime("%Y-%m-%d")}\n'
                + summary("\n".join(r.text), 4)
            )
        except Exception as e:
            return f"[{i}] {url} · unavailable · {str(e)[:250]}"

    urls = a.split()[:5]
    if not urls:
        raise ValueError("Enter one or more allowed HTTPS URLs.")
    with ThreadPoolExecutor(3) as pool:
        return "\n\n".join(pool.map(inspect, enumerate(urls, 1)))


@tool("prices", "Extract displayed price strings from one approved page", True)
def prices(ctx, a):
    strings = re.findall(r"(?:[$€₹£]|INR|USD|EUR)\s*\d[\d.,]*", " ".join(page(a).text))
    return (
        a
        + "\n"
        + "\n".join(
            list(dict.fromkeys(strings))[:50]
            or ["No price strings found in static HTML."]
        )
    )


@tool("papers", "Find papers and DOI citations with Crossref", True)
def papers(ctx, a):
    res = service(
        "https://api.crossref.org/works?"
        + urlencode(
            {"query": a[:400], "rows": 8, "select": "title,author,DOI,published"}
        )
    )
    items = []
    for k, rec in enumerate(res["message"]["items"], 1):
        authors = ", ".join(x.get("family", "") for x in rec.get("author", [])[:3])
        year = rec.get("published", {}).get("date-parts", [["n.d."]])[0][0]
        items.append(
            f"[{k}] {authors} ({year}). "
            + " ".join(rec.get("title", []))
            + ". https://doi.org/"
            + rec.get("DOI", "")
        )
    return "\n\n".join(items) or "No papers found."


@tool("datasets", "Search public dataset metadata on Hugging Face", True)
def datasets(ctx, a):
    data = service(
        "https://huggingface.co/api/datasets?"
        + urlencode({"search": a[:150], "limit": 10})
    )
    return (
        "\n".join("https://huggingface.co/datasets/" + i["id"] for i in data)
        or "No datasets found."
    )


@tool(
    "github",
    "Read public issues for owner/repo or a specific issue owner/repo/number",
    True,
    False,
)
def github(ctx, a):
    if not re.fullmatch(r"[a-zA-Z0-9_-]+/[\w.-]+(?:/\d+)?", a):
        raise ValueError("Use owner/repo or owner/repo/issueNumber.")
    owner, repo, *n = a.split("/")
    if repo in (".", ".."):
        raise ValueError("Invalid repository name.")
    headers = (
        {"Authorization": "Bearer " + c.env("GITHUB_TOKEN")}
        if c.env("GITHUB_TOKEN")
        else {}
    )
    obj = service(
        f"https://api.github.com/repos/{owner}/{repo}/issues"
        + ("/" + n[0] if n else "?per_page=15"),
        headers=headers,
    )
    return (
        "\n\n".join(
            f"#{x['number']} · {x['title']}\n{x['html_url']}\n"
            + (x.get("body") or "")[: (6000 if n else 180)]
            for x in ([obj] if n else obj)
        )
        or "No issues."
    )


# Fixed endpoints for explicitly requested reads. Tokens are never supplied to the model.
SERVICES = {
    "gmail": ("GOOGLE_TOKEN", "https://gmail.googleapis.com/gmail/v1/users/me/labels"),
    "drive": (
        "GOOGLE_TOKEN",
        "https://www.googleapis.com/drive/v3/files?pageSize=30&fields=files(id,name,webViewLink)",
    ),
    "calendar": (
        "GOOGLE_TOKEN",
        "https://www.googleapis.com/calendar/v3/calendars/primary/events?singleEvents=true&maxResults=25&orderBy=startTime",
    ),
    "outlook": (
        "MS_TOKEN",
        "https://graph.microsoft.com/v1.0/me/messages?$select=subject,receivedDateTime&$top=20",
    ),
    "onedrive": (
        "MS_TOKEN",
        "https://graph.microsoft.com/v1.0/me/drive/root/children?$select=name,size,webUrl&$top=25",
    ),
    "gitlab": (
        "GITLAB_TOKEN",
        "https://gitlab.com/api/v4/projects?membership=true&per_page=15&simple=true",
    ),
    "notion": ("NOTION_TOKEN", "https://api.notion.com/v1/users?page_size=20"),
    "home": ("HA_TOKEN", c.env("HA_URL").rstrip("/") + "/api/states"),
}


@tool("connect", "Read a configured account: " + ", ".join(SERVICES), True, False)
def connect(ctx, a):
    if a not in SERVICES:
        raise ValueError("Use one of " + ", ".join(SERVICES))
    env, url = SERVICES[a]
    if not c.env(env):
        raise ValueError(
            "Set " + env + " with the required read scope in .env and restart."
        )
    if a == "home" and not url.startswith(
        ("https://", "http://127.0.0.1:", "http://localhost:")
    ):
        raise ValueError("Set HA_URL to a trusted HTTPS or local endpoint.")
    headers = {"Authorization": "Bearer " + c.env(env)}
    if a == "notion":
        headers["Notion-Version"] = "2022-06-28"
    if a == "calendar":
        url += "&timeMin=" + time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    return redact(
        json.dumps(service(url, headers=headers), indent=2, ensure_ascii=False)
    )[:32000]


@tool(
    "telegram",
    "Send a message to your configured Telegram chat after confirmation",
    True,
    False,
)
def telegram(ctx, a):
    token = c.env("TELEGRAM_TOKEN")
    chat = c.env("TELEGRAM_CHAT_ID")
    if not token or not chat:
        raise ValueError("Configure TELEGRAM_TOKEN and TELEGRAM_CHAT_ID in .env.")
    if len(a) > 4000:
        raise ValueError("Shorten the message to 4,000 characters.")
    res = service(
        "https://api.telegram.org/bot" + token + "/sendMessage",
        {"chat_id": chat, "text": a},
    )
    if not res.get("ok"):
        raise ValueError("Telegram did not confirm delivery.")
    return "Message sent to your configured chat."


@tool(
    "discord", "Post to your configured Discord webhook after confirmation", True, False
)
def discord(ctx, a):
    url = c.env("DISCORD_WEBHOOK")
    if not url.startswith("https://discord.com/api/webhooks/"):
        raise ValueError("Set DISCORD_WEBHOOK in .env.")
    service(
        url.split("?")[0] + "?wait=true",
        {"content": a[:1900], "allowed_mentions": {"parse": []}},
    )
    return "Message sent to your configured Discord channel."


@tool(
    "mcp",
    "List tools or call an allowed MCP tool: name then JSON arguments",
    True,
    False,
)
def mcp(ctx, a):
    import asyncio
    from mcp import ClientSession
    from mcp.client.streamable_http import streamablehttp_client

    url = c.env("MCP_URL")
    if not url.startswith(("https://", "http://127.0.0.1:", "http://localhost:")):
        raise ValueError("Set MCP_URL to an operator-controlled endpoint.")
    name, _, args = a.partition(" ")
    allowed = c.env("MCP_TOOLS").split(",")
    if name and name != "list" and name not in allowed:
        raise ValueError("Allow individual tools in MCP_TOOLS first.")

    async def run():
        headers = (
            {"Authorization": "Bearer " + c.env("MCP_TOKEN")}
            if c.env("MCP_TOKEN")
            else {}
        )
        async with streamablehttp_client(url, headers=headers) as (reader, writer, _):
            async with ClientSession(reader, writer) as session:
                await session.initialize()
                if not name or name == "list":
                    return "\n".join(
                        t.name + " · " + (t.description or "")
                        for t in (await session.list_tools()).tools
                    )
                result = await session.call_tool(
                    name, arguments=json.loads(args or "{}")
                )
                if result.isError:
                    raise ValueError("MCP tool returned an error.")
                return "\n".join(
                    getattr(item, "text", "[non-text result]")
                    for item in result.content
                )

    return asyncio.run(asyncio.wait_for(run(), 60))
