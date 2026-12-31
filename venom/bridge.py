"""Optional companion surface. Run separately from the owner HTTP API."""

import base64, io, json, hashlib, hmac, os, secrets, threading, time, urllib.request, urllib.parse, logging, re
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from . import store as db, config as c, plusdata as pd, connections as net

ALLOWED = {
    "monitor",
    "submit",
    "clipboard",
    "collaborate",
    "scan",
    "handOff",
    "notify",
    "control",
}


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def issue(p, name, scopes, days=7):
    if not name.strip() or not set(scopes) <= ALLOWED or not scopes:
        raise ValueError("Name the device and select permissions.")
    token = secrets.token_urlsafe(32)
    db.write(
        "INSERT INTO clients(p,name,token,scopes,created,seen,expires) VALUES(?,?,?,?,?,?,?)",
        p,
        name.strip()[:60],
        digest(token),
        json.dumps(scopes),
        db.now(),
        0,
        db.now() + 86400 * int(pd.finite(days, 1, 90)),
    )
    return token


def create_qr(p, x):
    try:
        import qrcode
    except ImportError:
        raise ValueError(
            "Install qrcode in the host Python environment to enable QR pairing."
        )
    scopes = x["scopes"]
    name = x["name"].strip()[:60]
    if not name or not scopes or not set(scopes) <= ALLOWED:
        raise ValueError("Choose permissions and a device name.")
    origin = x["origin"].strip().rstrip("/")
    parsed = urllib.parse.urlsplit(origin)
    if (
        len(origin) > 300
        or parsed.username
        or parsed.password
        or parsed.path
        or parsed.fragment
        or parsed.query
        or not parsed.hostname
        or not (
            parsed.scheme == "https"
            or (
                parsed.scheme == "http"
                and parsed.hostname in ("localhost", "127.0.0.1")
            )
        )
    ):
        raise ValueError(
            "Use the HTTPS companion origin or same-device loopback address."
        )
    code = secrets.token_urlsafe(32)
    uri = "venomagent://pair?" + urllib.parse.urlencode(
        {"origin": origin, "code": code}
    )
    qr = qrcode.QRCode(border=4, error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(uri)
    qr.make(fit=True)
    matrix = qr.get_matrix()
    expires = db.now() + 120
    with db.transaction():
        db.write(
            "DELETE FROM invitations WHERE expires<=? OR (p=? AND name=?)",
            db.now(),
            p,
            name,
        )
        db.write(
            "INSERT INTO invitations VALUES(?,?,?,?,?,?)",
            digest(code),
            p,
            name,
            json.dumps(scopes),
            int(pd.finite(x.get("days", 7), 1, 90)),
            expires,
        )
    return {"matrix": matrix, "expires": expires, "origin": origin}


def redeem(code):
    with db.transaction():
        row = db.one(
            "SELECT * FROM invitations WHERE code=? AND expires>?",
            digest(code),
            db.now(),
        )
        if not row:
            raise ValueError("Expired or used pairing code. Create another one.")
        db.write("DELETE FROM invitations WHERE code=?", row["code"])
        key = issue(row["p"], row["name"], json.loads(row["scopes"]), row["days"])
    return {"key": key, "name": row["name"]}


def allowed(token):
    if not token:
        raise ValueError("Pair this device first.")
    r = db.one(
        "SELECT * FROM clients WHERE token=? AND expires>?", digest(token), db.now()
    )
    if not r:
        raise ValueError("Invalid or expired device key.")
    db.write("UPDATE clients SET seen=? WHERE id=?", db.now(), r["id"])
    return r["p"], r["name"], set(json.loads(r["scopes"]))


def send(p, who, kind, body):
    if kind not in ["chat", "handoff", "annotation", "alert", "status", "stock"]:
        raise ValueError("Unsupported event.")
    if not str(body).strip():
        raise ValueError("An empty message cannot be saved.")
    db.write(
        "INSERT INTO messages(p,sender,kind,body,ts) VALUES(?,?,?,?,?)",
        p,
        who,
        kind,
        str(body)[:2000],
        db.now(),
    )


def jobs(p):
    return db.query(
        "SELECT id,substr(prompt,1,140) prompt,status,mode,updated FROM jobs WHERE p=? ORDER BY updated DESC,id DESC LIMIT 35",
        p,
    )


def room(p, who, x):
    action = x.get("op", "feed")
    with db.gate:
        current = db.now()
        if "point" in x:
            pos = x["point"]
            if pos is not None:
                peers = pd.get(p, "cursors", {})
                person = who[:50] + " · " + str(x.get("session", ""))[:6]
                peers = {k: v for k, v in peers.items() if current - v[2] < 12}
                peers[person] = [
                    pd.finite(pos[0], 0, 1),
                    pd.finite(pos[1], 0, 1),
                    current,
                ]
                pd.put(p, "cursors", dict(list(peers.items())[-30:]))
        if action == "note":
            note = {
                "x": pd.finite(x["x"], 0, 1),
                "y": pd.finite(x["y"], 0, 1),
                "text": str(x["text"]).strip()[:280],
            }
            send(p, who, "annotation", json.dumps(note, ensure_ascii=False))
        return {
            "cursors": {
                k: v for k, v in pd.get(p, "cursors", {}).items() if current - v[2] < 12
            },
            "notes": db.query(
                "SELECT id,sender,body FROM messages WHERE p=? AND kind='annotation' ORDER BY id DESC LIMIT 40",
                p,
            ),
        }


def dispatch(p, who, scopes, x):
    op = x.get("op", "feed")

    def check(k):
        if k not in scopes:
            raise ValueError("This device needs " + k + " permission.")

    if op == "control":
        from . import engine

        check("control")
        if x["cmd"] not in ("pause", "resume"):
            raise ValueError("Only pause or resume is allowed.")
        engine.control(p, int(x["id"]), x["cmd"])
        return {"ok": True}
    if op in ("feed", "status"):
        check("monitor")
        data = {
            "jobs": jobs(p),
            "control": "control" in scopes,
            "project": db.one("SELECT name FROM projects WHERE id=?", p)["name"],
        }
        if "notify" in scopes:
            data["events"] = db.query(
                "SELECT id,sender,kind,body,ts FROM messages WHERE p=? AND kind!='annotation' ORDER BY id DESC LIMIT 30",
                p,
            )
        return data
    if op == "submit":
        check("submit")
        text = str(x["text"]).strip()
        if not text.startswith("/"):
            text = "/plan " + text
        if text.split()[0] not in (
            "/calc",
            "/plan",
            "/summarize",
            "/notify",
            "/redact",
            "/help",
            "/decide",
            "/solve",
        ):
            raise ValueError(
                "Use /calc, /plan, /summarize, /notify, /redact, /help, /decide or /solve."
            )
        return {
            "id": db.enqueue(
                p, {"prompt": text, "requestId": str(x.get("requestId") or "")[:100]}
            )
        }
    if op == "result":
        check("monitor")
        row = db.job(p, int(x["id"]))
        return {"status": row["status"], "answer": row["answer"][:6000]}
    if op == "handoff":
        check("handOff")
        send(p, who, "handoff", x["text"])
        return {"ok": True}
    if op in ["clip", "paste"]:
        check("clipboard")
        if op == "clip":
            pd.put(
                p,
                "clipboard",
                dict(text=str(x["text"])[:12000], sender=who, expires=db.now() + 600),
            )
        clip = pd.get(p, "clipboard", {})
        return {
            "text": clip.get("text", "") if clip.get("expires", 0) > db.now() else ""
        }
    if op in ("room", "note"):
        check("collaborate")
        return room(p, who, x)
    if op == "scan":
        check("scan")
        raw = base64.b64decode(x["image"], validate=True)
        if not raw.startswith((b"\xff\xd8\xff", b"\x89PNG")) or len(raw) > 4000000:
            raise ValueError("Use a JPEG or PNG up to 4 MB.")
        f = db.put(
            p,
            "Scans/"
            + secrets.token_hex(8)
            + (".png" if raw.startswith(b"\x89") else ".jpg"),
            raw,
        )
        return {"id": db.enqueue(p, {"prompt": "/scan", "files": [f]})}
    raise ValueError("Unknown companion action.")


def telegram_user(init):
    pairs = urllib.parse.parse_qsl(init, keep_blank_values=True, max_num_fields=60)
    d = dict(pairs)
    if len(pairs) != len(d):
        raise ValueError("Duplicate launch field.")
    check = d.pop("hash", "")
    token = c.env("TELEGRAM_TOKEN")
    owner = c.env("TELEGRAM_OWNER")
    if not owner or not token:
        raise ValueError("Telegram sign-in is disabled.")
    secret = hmac.digest(b"WebAppData", token.encode(), "sha256")
    body = "\n".join(k + "=" + v for k, v in sorted(d.items()))
    if not hmac.compare_digest(
        check, hmac.new(secret, body.encode(), hashlib.sha256).hexdigest()
    ):
        raise ValueError("Invalid Telegram launch.")
    if (
        not -30 <= time.time() - int(d["auth_date"]) < 3600
        or str(json.loads(d["user"])["id"]) != owner
    ):
        raise ValueError("Relaunch from the owner account.")
    return (
        int(c.env("TELEGRAM_PROJECT", "1")),
        "Telegram",
        {"monitor", "notify", "submit", "handOff"},
    )


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, body, status=200, mime="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        for k, v in {
            "Content-Type": mime,
            "Content-Length": str(len(body)),
            "Referrer-Policy": "no-referrer",
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'self'; connect-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' https://telegram.org; frame-ancestors 'self' https://web.telegram.org https://*.telegram.org",
        }.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        route = self.path.split("?")[0]
        name = {"/": "mini.html", "/mini.js": "mini.js", "/venom.svg": "venom.svg"}.get(
            route
        )
        if not name:
            return self.reply({}, 404)
        payload = (c.ROOT / "companion" / name).read_bytes()
        if name == "mini.html" and not (
            c.env("TELEGRAM_OWNER")
            and c.env("TELEGRAM_TOKEN")
            and c.env("MINI_APP_URL")
        ):
            payload = re.sub(
                b'<script src="https://telegram[.]org/[^"]+" defer></script>',
                b"",
                payload,
            )
        self.reply(
            payload,
            200,
            {
                "mini.html": "text/html; charset=utf-8",
                "mini.js": "text/javascript",
                "venom.svg": "image/svg+xml",
            }[name],
        )

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            if self.path != "/companion" or not 0 < n < 6000000:
                return self.reply({}, 400)
            self.connection.settimeout(15)
            x = json.loads(self.rfile.read(n))
            if x.get("op") == "redeem":
                return self.reply(redeem(x["code"]))
            auth = self.headers.get("Authorization", "")
            if auth.startswith("Telegram "):
                creds = telegram_user(auth[9:])
            elif auth.startswith("Bearer "):
                creds = allowed(auth[7:])
            else:
                raise ValueError(
                    "A pairing code or Telegram authorization is required."
                )
            self.reply(dispatch(*creds, x))
        except (KeyError, TypeError, AttributeError, ValueError, OverflowError) as e:
            self.reply({"error": str(e)[:230]}, 403)


def tg(method, **data):
    url = "https://api.telegram.org/bot" + c.env("TELEGRAM_TOKEN") + "/" + method
    result = net.service(url, data, timeout=35)
    if not result.get("ok"):
        raise ValueError("Telegram request failed.")
    return result["result"]


def voice(file_id):
    f = tg("getFile", file_id=file_id)
    if int(f.get("file_size", 0)) > 3000000:
        raise ValueError("Try a shorter voice note.")
    if not re.fullmatch(r"[\w/-]+\.\w+", f["file_path"]):
        raise ValueError("Unexpected path.")
    with urllib.request.build_opener(net.NoRedirect).open(
        "https://api.telegram.org/file/bot"
        + c.env("TELEGRAM_TOKEN")
        + "/"
        + f["file_path"],
        timeout=20,
    ) as resp:
        data = resp.read(3000001)
    if len(data) > 3000000:
        raise ValueError("Voice input too long.")
    from faster_whisper import WhisperModel

    segments, _ = WhisperModel(
        c.env("WHISPER_PATH") or "tiny",
        device="cpu",
        compute_type="int8",
        local_files_only=True,
    ).transcribe(io.BytesIO(data), vad_filter=True)
    return " ".join(s.text for s in segments).strip()


def approval_code(row):
    return digest(str(row["id"]) + "|" + str(row["updated"]) + "|" + row["approval"])[
        :16
    ]


def update(p, owner, u):
    from . import engine

    cb = u.get("callback_query")
    m = cb["message"] if cb else u.get("message") or {}
    if (
        str((cb or m).get("from", {}).get("id")) != owner
        or str(m.get("chat", {}).get("id")) != owner
        or m.get("chat", {}).get("type") != "private"
    ):
        return
    from . import messenger

    if cb:
        return messenger.callback(p, owner, cb)
    text = m.get("text", "").strip()
    if m.get("voice"):
        text = voice(m["voice"]["file_id"])
        if not text:
            raise ValueError("No speech recognized.")
        text = (
            "/calc " + text[10:]
            if text.lower().startswith("calculate ")
            else "/plan " + text
        )
    if text == "/daily":
        return tg("sendMessage", chat_id=owner, text=messenger.digest(p, db.now()))
    if re.fullmatch(r"/mission [0-9]+", text):
        return tg(
            "sendMessage",
            chat_id=owner,
            **messenger.card(p, db.job(p, int(text.split()[1])), True)
        )
    if text in ("/start", "/status"):
        body = (
            "\n".join("#" + str(r["id"]) + " · " + r["status"] for r in jobs(p)[:8])
            or "Ready. Try /calc 7 * 6 or send a voice note."
        )
        kb = {}
        if c.env("MINI_APP_URL").startswith("https://"):
            kb["reply_markup"] = {
                "inline_keyboard": [
                    [{"text": "Venom Agent", "web_app": {"url": c.env("MINI_APP_URL")}}]
                ]
            }
        tg("sendMessage", chat_id=owner, text=body, **kb)
        return
    result = dispatch(
        p,
        "Telegram",
        {"submit"},
        {"op": "submit", "text": text, "requestId": "tg-" + str(u["update_id"])},
    )
    tg("sendMessage", chat_id=owner, text="Queued mission #" + str(result["id"]))


def telegram_loop(stop):
    p = int(c.env("TELEGRAM_PROJECT", "1"))
    owner = c.env("TELEGRAM_OWNER")
    cursor = pd.get(p, "tg_offset", 0)
    since = db.now()
    sent = {}
    from . import messenger

    while not stop.is_set():
        try:
            messenger.daily(p, owner)
            updates = tg(
                "getUpdates",
                offset=cursor,
                timeout=3,
                allowed_updates=["message", "callback_query"],
            )
            for u in updates:
                try:
                    update(p, owner, u)
                except Exception:
                    logging.warning(
                        "Skipped an unavailable or invalid Telegram command."
                    )
                cursor = u["update_id"] + 1
                pd.put(p, "tg_offset", cursor)
            for r in db.query(
                "SELECT id,status,approval,updated,prompt,answer FROM jobs WHERE p=? AND updated>=? ORDER BY updated",
                p,
                since,
            ):
                sig = (r["status"], r["updated"])
                if sent.get(r["id"]) == sig:
                    continue
                tg("sendMessage", chat_id=owner, **messenger.card(p, r))
                sent[r["id"]] = sig
                since = max(since, r["updated"])
        except Exception:
            logging.warning(
                "Companion polling paused. Check configuration, webhook and network."
            )
            stop.wait(10)


def launch(stop):
    port = int(c.env("COMPANION_PORT", "0"))
    instance = None
    if port:
        instance = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        threading.Thread(target=instance.serve_forever, daemon=True).start()
        print("Companion listening on 127.0.0.1:" + str(port), flush=True)
    if (
        c.env("TELEGRAM_LISTEN") == "1"
        and c.env("TELEGRAM_TOKEN")
        and c.env("TELEGRAM_OWNER").isdigit()
    ):
        threading.Thread(target=telegram_loop, args=(stop,), daemon=True).start()
    return instance
