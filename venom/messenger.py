"""Owner-operated Telegram controls. Network output requires explicit listener configuration."""

import time, json, re, secrets, subprocess, tempfile, hmac, datetime, urllib.request
from pathlib import Path
from . import store as db, plusdata as pd, config as c, connections
from .tools import redact


def narration(text):
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "message.txt"
        path.write_text(" ".join(text.split())[:1100], encoding="utf8")
        args = [
            "ffmpeg",
            "-nostdin",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "flite=textfile=message.txt:voice=slt",
            "-t",
            "90",
            "-c:a",
            "libopus",
            "-b:a",
            "32k",
            "-f",
            "ogg",
            "pipe:1",
        ]
        raw = subprocess.run(args, cwd=d, capture_output=True, timeout=30)
        if raw.returncode or not raw.stdout.startswith(b"OggS"):
            raise ValueError(
                "Install FFmpeg with flite and libopus for spoken answers."
            )
        return raw.stdout


def upload(owner, kind, name, raw):
    if len(raw) > c.LIMIT:
        raise ValueError("Attachment exceeds the project file limit.")
    field, method, mime = {
        "file": ("document", "sendDocument", "application/octet-stream"),
        "voice": ("voice", "sendVoice", "audio/ogg"),
    }[kind]
    boundary = "venom" + secrets.token_hex(18)
    filename = re.sub("[^a-zA-Z0-9._-]", "_", Path(name).name)[:115] or "result"
    packet = (
        (
            f'--{boundary}\r\nContent-Disposition: form-data; name="chat_id"\r\n\r\n{owner}\r\n--{boundary}\r\nContent-Disposition: form-data; name="{field}"; filename="{filename}"\r\nContent-Type: {mime}\r\n\r\n'
        ).encode()
        + raw
        + f"\r\n--{boundary}--\r\n".encode()
    )
    url = "https://api.telegram.org/bot" + c.env("TELEGRAM_TOKEN") + "/" + method
    req = urllib.request.Request(
        url,
        packet,
        headers={"Content-Type": "multipart/form-data; boundary=" + boundary},
    )
    with urllib.request.build_opener(connections.NoRedirect).open(
        req, timeout=50
    ) as result:
        if not json.loads(result.read(2_000_000)).get("ok"):
            raise ValueError("Delivery failed.")


def card(p, r, detail=False):
    from .bridge import approval_code

    j = r["id"]
    state = r["status"]
    stamp = approval_code(r)
    title = f"Mission #{j} · {state}"
    if detail:
        title += "\n" + redact(r["prompt"])[:240]
        if r.get("answer"):
            title += "\n\n" + redact(r["answer"])[:2500]

    def b(label, cmd):
        return {"text": label, "callback_data": f"{cmd}|{j}|{stamp}"}

    rows = []
    if state == "waiting":
        if len(r["approval"]) <= 2800:
            title = title[:450] + "\n\n" + r["approval"]
            rows.append([b("Approve once", "approve"), b("Cancel", "cancel")])
        else:
            title += "\nReview the long approval on your private dashboard."
    if state in ("running", "queued"):
        rows.append([b("Pause", "pause"), b("Cancel", "cancel")])
    if state == "paused":
        rows.append([b("Resume", "resume"), b("Cancel", "cancel")])
    buttons = [b("Review", "review")]
    if state in ("done", "partial") and r.get("answer"):
        buttons.append(b("Voice reply", "voice"))
    rows.append(buttons)
    for f in db.query(
        "SELECT id,name FROM assets WHERE p=? AND job=? AND deleted=0 ORDER BY id DESC LIMIT 6",
        p,
        j,
    ):
        rows.append([b("Send " + Path(f["name"]).name[:32], "file" + str(f["id"]))])
    return {"text": title[:4000], "reply_markup": {"inline_keyboard": rows}}


def callback(p, owner, cb):
    from . import bridge, engine

    cmd, ident, code = cb["data"].split("|")
    with db.gate:
        r = db.job(p, int(ident))
        if not hmac.compare_digest(bridge.approval_code(r), code):
            raise ValueError("Expired action.")
        if cmd in ("approve", "cancel", "pause", "resume"):
            if cmd == "approve" and len(r["approval"]) > 2800:
                raise ValueError("Review this approval on the dashboard.")
            engine.control(p, r["id"], cmd)
            answer = "Recorded " + cmd
        elif cmd in ("review", "voice") or re.fullmatch("file[0-9]+", cmd):
            answer = "Preparing response"
        else:
            raise ValueError("Unsupported card action.")
    bridge.tg("answerCallbackQuery", callback_query_id=cb["id"], text=answer)
    if cmd == "review":
        bridge.tg("sendMessage", chat_id=owner, **card(p, r, True))
    if cmd.startswith("file"):
        f = db.file(p, int(cmd[4:]))
        if f["job"] != r["id"]:
            raise ValueError("Select an attachment created by this run.")
        upload(owner, "file", f["name"], f["data"])
    if cmd == "voice":
        if not r["answer"]:
            raise ValueError("No reply yet.")
        upload(owner, "voice", "response.ogg", narration(redact(r["answer"])))


def digest(p, now):
    summary = db.query(
        "SELECT status,COUNT(*) n FROM jobs WHERE p=? AND updated>=? GROUP BY status ORDER BY status",
        p,
        now - 86400,
    )
    waiting = db.query(
        "SELECT id FROM jobs WHERE p=? AND status='waiting' ORDER BY id DESC LIMIT 10",
        p,
    )
    tasks = db.query(
        "SELECT title FROM tasks WHERE p=? AND state!='done' ORDER BY priority DESC LIMIT 5",
        p,
    )
    return "\n".join(
        [
            "Venom Agent · Last 24 hours",
            ", ".join(str(x["n"]) + " " + x["status"] for x in summary)
            or "No recent missions",
            "Waiting for review · "
            + (", ".join("#" + str(x["id"]) for x in waiting) or "none"),
        ]
        + ["• " + redact(t["title"])[:130] for t in tasks]
    )


def daily(p, owner, now=None):
    from .bridge import tg

    at = c.env("TELEGRAM_DAILY_UTC")
    if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", at):
        return False
    when = datetime.datetime.fromtimestamp(
        now if now is not None else time.time(), datetime.timezone.utc
    )
    day = when.date().isoformat()
    if when.strftime("%H:%M") < at or pd.get(p, "daily-telegram") == day:
        return False
    tg("sendMessage", chat_id=owner, text=digest(p, when.timestamp()))
    pd.put(p, "daily-telegram", day)
    return True
