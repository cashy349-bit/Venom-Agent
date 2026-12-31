"""Offline tests. Never use real accounts or overwrite an operator workspace."""

import json
import os
import tempfile
import threading
import time
import unittest
import urllib.request
import urllib.error
from pathlib import Path
from unittest.mock import patch
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

temp = tempfile.TemporaryDirectory()
os.environ.update(
    VAULT_KEYS="",
    BACKUP_DAYS="0",
    VENOM_HOME=temp.name,
    DISABLE_TOOLS="",
    OPENROUTER_MODELS="",
    OLLAMA_MODELS="",
    MODEL_IDS="",
    DAILY_CALLS="100",
    MAX_CALLS="8",
    ROUTES_JSON="{}",
    PRICES_JSON="{}",
)
from venom import store as db, config, engine, server
from venom.tools import redact


class Mock(BaseHTTPRequestHandler):
    replies = []
    received = []

    def log_message(self, *args):
        pass

    def do_POST(self):
        packet = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.received.append(packet)
        if packet["model"] == "denied":
            return self.send_error(403)
        if packet["model"] == "fault":
            return self.send_error(503)
        answer = self.replies.pop(0) if self.replies else "Panel response"
        body = json.dumps(
            {
                "choices": [{"message": {"content": answer}}],
                "usage": {"prompt_tokens": 30, "completion_tokens": 10},
            }
        ).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def run(prompt, **kw):
    j = db.enqueue(1, dict(prompt=prompt, **kw))
    return process(j)


def process(j):
    db.write("UPDATE jobs SET status='running' WHERE id=?", j)
    engine.process(db.job(1, j))
    return db.job(1, j)


class Core(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), Mock)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:" + str(cls.srv.server_port) + "/v1"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def setUp(self):
        db.DB = Path(temp.name) / (self._testMethodName + ".db")
        db.init()
        Mock.received = []
        Mock.replies = []
        config.MODELS = {"test": (self.url, "mock", "")}

    def test_verified_finance(self):
        f = db.put(
            1, "expenses.csv", (config.ROOT / "examples/expenses.csv").read_bytes()
        )
        j = run("/expenses", files=[f])
        self.assertIn("1,094.00", j["answer"])
        db.put(1, "expenses.csv", "category,amount\nFood,50000\n")
        highest = run(
            "Which category has the highest total?",
            model="test",
            mode="Chat",
            parent=j["id"],
        )
        self.assertIn("Software   499.00", highest["answer"])
        self.assertNotIn("Food", highest["answer"])
        lowest = run("Which category was lowest?", model="test", parent=highest["id"])
        self.assertIn("Food   195.00", lowest["answer"])
        self.assertTrue(
            server.api({"action": "job", "data": {"id": lowest["id"]}})["verified"]
        )
        self.assertFalse(Mock.received)

    def test_expense_edges(self):
        f = db.put(
            1,
            "ties.csv",
            "category,amount\nShopping,₹0.10\nShopping,0.20\nParking,0.30\n",
        )
        r = run("Which expense category is the highest?", files=[f], model="test")
        self.assertIn("2 categories tied", r["answer"])
        self.assertEqual(r["answer"].count("INR 0.30"), 2)
        self.assertFalse(Mock.received)
        for x in ("Foo,$20\nBar,€10", "Foo,10.002", "Foo,null", "Foo,20,30"):
            self.assertEqual(run("/expenses category,amount\n" + x)["status"], "failed")
        other = db.put(1, "other.csv", "category,amount\nTravel,12.00\n")
        r2 = run("Which category had the highest total?", files=[other], parent=r["id"])
        self.assertIn("Travel   12.00", r2["answer"])

    def test_independent_and_missing_input(self):
        j = run(
            "/calc 2*3\n/caalc 3+1\n/report {{last}}\n/calc 3*4", mode="Independent"
        )
        self.assertEqual(j["status"], "partial")
        self.assertIn("2 of 4", j["answer"])
        self.assertIn("Did you mean /calc", j["answer"])
        self.assertIn("Skipped", j["answer"])
        self.assertIn("= 12", j["answer"])
        self.assertEqual(json.loads(j["checkpoint"])["issues"], [1, 2])
        self.assertFalse(db.assets(1))
        self.assertIn("partial", run("/recover")["answer"])
        self.assertEqual(
            run("/notreal\n/unknown", mode="Independent")["status"], "failed"
        )
        self.assertEqual(run("/\n/calc 5*3", mode="Independent")["status"], "partial")
        self.assertEqual(run("/calc 1\n" * 17, mode="Independent")["status"], "failed")

    def test_approval_and_preview(self):
        j = run("/preflight /telegram hi\n/write foo\n/calck")
        self.assertEqual(j["status"], "done")
        self.assertIn("Preview only", j["answer"])
        self.assertIn("/telegram", j["answer"])
        self.assertFalse(db.assets(1))
        j = run("/wrong\n/telegram example\n/calc 2*5", mode="Independent")
        self.assertEqual(j["status"], "waiting")
        self.assertEqual(json.loads(j["checkpoint"])["cursor"], 1)
        engine.control(1, j["id"], "cancel")
        self.assertEqual(db.job(1, j["id"])["status"], "cancelled")

    def test_provider_signal_preserves_results(self):
        config.MODELS["second"] = (self.url, "mock2", "")
        first = {"choices": [{"message": {"content": '{"tool":"calc","input":"6*7"}'}}]}
        second = {
            "choices": [
                {"finish_reason": "content_filter", "message": {"content": None}}
            ]
        }
        with patch.object(
            engine.connections, "service", side_effect=[first, second]
        ) as provider:
            j = run("use a tool", model="auto")
            self.assertEqual(j["status"], "blocked")
            self.assertIn("= 42", j["answer"])
            self.assertEqual(provider.call_count, 2)
        with patch.object(
            engine.connections,
            "service",
            return_value={"choices": [{"message": {"refusal": "No"}}]},
        ) as provider:
            self.assertEqual(run("foo", model="auto")["status"], "blocked")
            self.assertEqual(provider.call_count, 1)
        config.MODELS = {
            "denied": (self.url, "denied", ""),
            "second": (self.url, "mock2", ""),
        }
        self.assertEqual(run("foo", model="auto")["status"], "failed")
        self.assertEqual(len(Mock.received), 1)

    def test_guide_isolated(self):
        db.memory(1, "guide secret phrase")
        Mock.replies = ["2"]
        r = run(
            '{"goal":"guide","controls":[[1,"foo"],[2,"guide"]]}',
            mode="Guide",
            model="test",
        )
        self.assertEqual(r["answer"], "2")
        self.assertNotIn("secret phrase", str(Mock.received))
        self.assertEqual(len(Mock.received[-1]["messages"]), 2)
        self.assertNotIn("/help", str(Mock.received))
        self.assertEqual(run("/calc 1+2", mode="Guide")["status"], "failed")

    def test_service_error_is_not_an_answer(self):
        config.MODELS["second"] = (self.url, "mock2", "")
        with patch.object(
            engine.connections,
            "service",
            return_value={"error": {"message": "invalid request"}},
        ) as provider:
            j = run("foo", model="auto")
            self.assertEqual(j["status"], "failed")
            self.assertEqual(provider.call_count, 1)

    def test_expense_followup_without_a_category_label(self):
        j = run("/expenses category,amount\nParking,0.30\nTravel,20")
        self.assertIn(
            "Travel   20.00", run("Which was highest?", parent=j["id"])["answer"]
        )
        self.assertIn("Parking   0.30", run("And lowest?", parent=j["id"])["answer"])

    def test_extension_copy_and_grants(self):
        ext = config.ROOT / "VenomDive-Extension"
        self.assertEqual(
            (config.ROOT / "ui/dive.js").read_bytes(), (ext / "dive.js").read_bytes()
        )
        m = json.loads((ext / "manifest.json").read_text())
        self.assertEqual(set(m["permissions"]), {"activeTab", "scripting"})
        self.assertNotIn("host_permissions", m)

    def test_workflow_order_validation(self):
        from venom import master

        x = master.preview(
            1,
            dict(
                steps=[
                    dict(id="final", tool="summarize", input="{{mid}}", priority=10),
                    dict(id="mid", tool="calc", input="2+3", priority=1),
                ]
            ),
        )
        self.assertEqual([t["priority"] for t in x["steps"]], [10, 10])
        self.assertEqual(x["steps"][0]["agent"], "Titan")
        for bad in [
            [dict(tool="plan", input="{{2}}"), dict(tool="plan", input="{{1}}")],
            [dict(tool="plan", repeat=9)],
            [dict(tool="write", input="a.txt", repeat=2)],
        ]:
            with self.assertRaises(ValueError):
                master.preview(1, dict(steps=bad))

    def test_master_rollback_and_resume(self):
        from venom import master

        cmd = json.dumps(
            dict(
                steps=[
                    dict(
                        id="files", tool="write", input="m{{index}}.txt\nok", repeat=2
                    ),
                    dict(
                        id="receipt",
                        after=["files"],
                        tool="calc",
                        requiresFile="approval.txt",
                        input="6*7",
                        must="42",
                    ),
                ]
            )
        )
        row = run(cmd, mode="Master")
        self.assertEqual(row["status"], "partial", row["answer"])
        self.assertFalse(db.assets(1))
        db.put(1, "approval.txt", "added")
        r = process(master.recover(1, row["id"]))
        self.assertEqual(r["status"], "done", r["answer"])
        self.assertEqual(
            {m["name"] for m in db.assets(1)}, {"approval.txt", "m1.txt", "m2.txt"}
        )

    def test_master_dryrun_and_checkpoint(self):
        from venom import master

        flow = dict(
            steps=[
                dict(id="n", tool="calc", input="9*9", checkpoint=True),
                dict(
                    id="yes",
                    tool="write",
                    input="answer.txt\n{{n}}",
                    when=dict(step="n", contains="81"),
                ),
                dict(
                    id="no",
                    tool="write",
                    input="wrong.txt\nbad",
                    when=dict(step="n", contains="70"),
                ),
            ]
        )
        self.assertEqual(
            run(json.dumps(dict(flow, dryRun=True)), mode="Master")["status"], "done"
        )
        self.assertFalse(db.assets(1))
        r = run(json.dumps(flow), mode="Master")
        self.assertEqual(r["status"], "waiting")
        engine.control(1, r["id"], "cancel")
        r = process(master.recover(1, r["id"]))
        self.assertEqual(r["status"], "waiting")
        engine.control(1, r["id"], "approve")
        done = process(r["id"])
        self.assertEqual(done["status"], "done", done["answer"])
        self.assertEqual([f["name"] for f in db.assets(1)], ["answer.txt"])
        self.assertIn(b"81", db.file(1, "answer.txt")["data"])

    def test_master_specialist_fallback(self):
        flow = {
            "steps": [
                dict(
                    tool="ask",
                    agent="EditorExtra",
                    role="Condense this document",
                    input="Hello",
                ),
                dict(tool="calc", input="not Math", fallback="plan"),
            ]
        }
        r = run(json.dumps(flow), mode="Master", model="test")
        self.assertEqual(r["status"], "done", r["answer"])
        self.assertIn("Condense", Mock.received[0]["messages"][0]["content"])

    def test_priority_dependencies_expiry(self):
        from venom import master

        a = db.enqueue(1, dict(prompt="/calc 2", priority=2))
        x = dict(prompt="/calc 3", priority=9, requires=[a], requestId="once")
        j = db.enqueue(1, x)
        self.assertEqual(j, db.enqueue(1, x))
        self.assertEqual(db.job(1, a)["priority"], 9)
        self.assertFalse(master.ready(db.job(1, j)))
        process(a)
        self.assertTrue(master.ready(db.job(1, j)))
        i = db.enqueue(1, dict(prompt="/calc 7", deadline=time.time() - 1))
        master.tick()
        self.assertEqual(db.job(1, i)["status"], "failed")

    def test_evidence_numbers_and_negations(self):
        from venom.insight import check

        proofs = [("source.txt", 1, "The cost is 100")]
        for claim in ("The cost is not 100", "The cost is 10", "40 + 2 = 46"):
            self.assertEqual(check(claim, proofs)[0], 0, claim)
        self.assertEqual(check("40+2=42", proofs)[0], 1)
        self.assertIn("100%", run("/verify 6 * 7 = 42")["answer"])

    def test_verified_regeneration_and_cache(self):
        f = db.put(1, "source.txt", "Project costs 100")
        Mock.replies = ["Project costs 10", "Project costs 100"]
        for q in ["Show costs", "Display costs"]:
            r = run(q, model="test", mode="Verified", files=[f])
            self.assertEqual(r["status"], "done", r["answer"])
            self.assertIn("source.txt L1", r["answer"])
        self.assertEqual(len(Mock.received), 2)
        self.assertEqual(db.one("SELECT COUNT(*) n FROM proofs")["n"], 2)
        f = db.put(1, "source.txt", "Project costs 250")
        Mock.replies = ["Project costs 250"]
        self.assertIn(
            "250", run("Show costs", model="test", mode="Verified", files=[f])["answer"]
        )
        self.assertEqual(len(Mock.received), 3)

    def test_escalation_and_fusion(self):
        config.MODELS["alt"] = (self.url, "second", "")
        f = db.put(1, "test.txt", "Units sold 90")
        Mock.replies = ["Units sold 91", "Units sold 92", "Units sold 90"]
        r = run("units sold", model="auto", mode="Verified", files=[f])
        self.assertEqual(r["status"], "done", r["answer"])
        self.assertNotEqual(Mock.received[0]["model"], Mock.received[-1]["model"])
        Mock.replies = ["North", "South", "Compare both"]
        r = run("Which direction?", model="auto", mode="Fusion")
        self.assertIn("Compare both", r["answer"])

    def test_restricted_notes_and_revisions(self):
        from venom import plusdata as pd, desk

        m = db.memory(1, "Size = 4", agents=["Atlas"], source="Meeting")
        self.assertFalse(pd.memories(1, "Titan"))
        db.memory(1, "Size = 5", mid=m)
        self.assertFalse(pd.memories(1, "Titan"))
        self.assertEqual(len(desk.api(1, dict(op="revisions", id=m))), 2)
        db.memory(1, "Size = 7")
        self.assertTrue(pd.memories(1)[0]["conflict"])
        db.write("UPDATE memories SET ts=ts-100*86400 WHERE id=?", m)
        old = next(a for a in pd.memories(1) if a["id"] == m)
        self.assertTrue(old["stale"])
        self.assertLess(old["effective"], old["rank"])
        db.write("DELETE FROM memories WHERE id=?", m)
        self.assertFalse(desk.api(1, dict(op="revisions", id=m)))

    def test_snapshot_and_catalog(self):
        from venom import plusdata as pd, desk

        db.put(1, "code.txt", "version one")
        desk.api(1, dict(op="install", role=desk.ROLES[0]))
        desk.api(1, dict(op="publish", name="Editor", description="Careful edits"))
        db.memory(1, "one", source="Team", agents=["Editor"])
        s = pd.snapshot(1, "before")
        db.put(1, "code.txt", "version two")
        p = pd.branch(1, s, "clone")
        self.assertEqual(db.file(p, "code.txt")["data"], b"version one")
        self.assertEqual(pd.memories(p, "Editor")[0]["source"], "Team")
        self.assertFalse(pd.memories(p, "Titan"))
        self.assertEqual(desk.consistency(p), dict(sqlite="ok", issues=[]))

    def test_backup_restore(self):
        import importlib.util, sqlite3, restore
        from venom import plusdata as pd

        if not importlib.util.find_spec("cryptography") or not hasattr(
            sqlite3.Connection, "serialize"
        ):
            self.skipTest("Needs cryptography and SQLite serialization")
        db.memory(1, "backup sentinel")
        from venom import bridge

        bridge.issue(1, "old device", ["monitor"])
        workspace_id = pd.get(0, "workspaceId")
        db.enqueue(1, dict(prompt="/calc 7*8"))
        key = "round trip test key"
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            raw = pd.encrypted(key)
            self.assertNotIn(b"backup sentinel", raw)
            (d / "archive").write_bytes(raw)
            with self.assertRaises(ValueError):
                restore.restore(d / "archive", d / "miss", key + "x")
            path = restore.restore(d / "archive", d / "new", key)
            con = sqlite3.connect(path)
            try:
                self.assertEqual(
                    con.execute("SELECT body FROM memories").fetchone()[0],
                    "backup sentinel",
                )
                self.assertEqual(
                    con.execute("SELECT COUNT(*) FROM clients").fetchone()[0], 0
                )
                self.assertEqual(
                    con.execute("SELECT status FROM jobs").fetchone()[0], "paused"
                )
                self.assertNotEqual(
                    json.loads(
                        con.execute("SELECT val FROM meta WHERE p=0").fetchone()[0]
                    ),
                    workspace_id,
                )
            finally:
                con.close()
            with self.assertRaises(FileExistsError):
                restore.restore(d / "archive", d / "new", key)

    def test_caps_and_masks(self):
        from venom import plusdata as pd

        pd.configure(
            1,
            dict(
                privacy=["specific word"],
                denied=["calc", "app:editor"],
                destinations=["docs.example"],
            ),
        )
        self.assertEqual(run("/calc 2")["status"], "failed")
        self.assertEqual(run("/open editor")["status"], "failed")
        with self.assertRaises(ValueError):
            pd.destination(1, "https://other.example")
        pd.configure(1, dict(destinations=[]))
        run("use specific word", mode="Chat", model="test")
        self.assertNotIn("specific word", json.dumps(Mock.received))
        pd.configure(1, dict(limits={"daily": 0.00001}))
        self.assertNotEqual(run("budget", mode="Chat", model="test")["status"], "done")
        self.assertEqual(len(Mock.received), 1)

    def test_cart_comparison(self):
        from venom import commerce

        cart = commerce.cart(
            1,
            dict(
                items=[dict(price=80, qty=3)],
                codes=[
                    dict(code="OFF", percent=25, cap=20),
                    dict(code="SAVE", flat=40),
                    dict(code="LATE", flat=99, min=300),
                ],
            ),
        )
        self.assertEqual([x["net"] for x in cart["offers"]], [200, 220])
        self.assertEqual(commerce.cart(1), cart)

    def test_architecture_and_refactor(self):
        from venom import forge, plusdata as pd

        pd.configure(1, {"rules": ["view ! db"]})
        db.put(1, "view.py", 'import db\nprint(total, "total")')
        db.put(1, "db.py", "total = 4")
        self.assertEqual(forge.audit(1)["issues"], 1)
        preview = forge.rename(1, "total", "amount")
        self.assertEqual(preview["count"], 2)
        db.put(1, "db.py", "total = 42")
        with self.assertRaises(ValueError):
            forge.rename(1, "total", "amount", preview["digest"])
        forge.rename(1, "total", "amount", forge.rename(1, "total", "amount")["digest"])
        self.assertIn(b'amount, "total"', db.file(1, "view.py")["data"])
        self.assertIn("view.py", run("/changes")["answer"])

    def test_workspace_git(self):
        from venom import forge
        import shutil

        if not shutil.which("git"):
            self.skipTest("Needs Git")
        with tempfile.TemporaryDirectory() as d, patch.object(config, "HOME", Path(d)):
            db.put(1, "a.py", "one=1\n")
            forge.git(1, "checkpoint", "first", "QA")
            forge.git(1, "create", "feature")
            db.put(1, "a.py", "two=2\n")
            forge.git(1, "checkpoint", "second", "Dev")
            self.assertIn("Dev", forge.git(1, "owners"))
            forge.git(1, "restore", "main")
            self.assertEqual(db.file(1, "a.py")["data"], b"one=1\n")

    def test_table_reasoning(self):
        from venom import forge

        f = db.put(1, "sales.csv", "user_id,amount\n1,21\n1,16\n")
        g = db.put(1, "users.json", '[{"id":1,"name":"A"}]')
        data = forge.table_data([db.file(1, f), db.file(1, g)], "sum amount by user_id")
        self.assertEqual(data["edges"], [["sales", "user_id", "users", "id"]])
        self.assertIn(37, data["results"][0])
        self.assertIn(
            "37", run("/reportdata sum amount by user_id", files=[f])["answer"]
        )
        self.assertIn("37", run("/query sum amount by user_id", files=[f])["answer"])

    def test_decision_tools(self):
        r = run(
            '/solve {"budget":3,"items":[{"name":"desk","value":5,"cost":2},{"name":"pen","value":8,"cost":2}]}'
        )
        self.assertIn("Selected pen", r["answer"])
        self.assertIn(
            "mean 10",
            run('/decide [{"name":"A","chance":1,"gain":10,"loss":2}]')["answer"],
        )
        self.assertIn("runs", run("/forecast 3")["answer"])

    def test_device_scope_and_network(self):
        from venom import bridge, desk

        key = bridge.issue(1, "Phone", ["monitor", "clipboard"])
        with self.assertRaises(ValueError):
            bridge.dispatch(*bridge.allowed(key), dict(op="submit", text="/calc 1"))
        with ThreadingHTTPServer(("127.0.0.1", 0), bridge.Handler) as srv:
            threading.Thread(target=srv.serve_forever, daemon=True).start()

            def post(op, **more):
                req = urllib.request.Request(
                    "http://127.0.0.1:" + str(srv.server_port) + "/companion",
                    data=json.dumps(dict(op=op, **more)).encode(),
                    headers={"Authorization": "Bearer " + key},
                )
                with urllib.request.urlopen(req, timeout=4) as r:
                    return json.load(r)

            try:
                self.assertIn("jobs", post("feed"))
                post("clip", text="sent manually")
                self.assertEqual(post("paste")["text"], "sent manually")
                desk.api(
                    1, dict(op="revoke", id=db.one("SELECT id FROM clients")["id"])
                )
                with self.assertRaises(urllib.error.HTTPError):
                    post("feed")
            finally:
                srv.shutdown()

    def test_telegram_owner_signature(self):
        from venom import bridge
        import hmac, urllib.parse

        with patch.dict(
            os.environ,
            dict(
                TELEGRAM_OWNER="71",
                TELEGRAM_TOKEN="test-credential",
                TELEGRAM_PROJECT="1",
            ),
        ):
            d = {"user": '{"id":71}', "auth_date": str(int(time.time()))}
            secret = hmac.digest(b"WebAppData", b"test-credential", "sha256")
            d["hash"] = hmac.digest(
                secret,
                "\n".join(k + "=" + v for k, v in sorted(d.items())).encode(),
                "sha256",
            ).hex()
            self.assertEqual(bridge.telegram_user(urllib.parse.urlencode(d))[0], 1)
            d["user"] = '{"id":100}'
            with self.assertRaises(ValueError):
                bridge.telegram_user(urllib.parse.urlencode(d))

    def test_telegram_approvals_and_voice(self):
        from venom import bridge

        with patch.object(bridge, "tg", return_value={}), patch.object(
            bridge, "voice", return_value="Calculate 2+3"
        ):
            m = {
                "from": {"id": 17},
                "chat": {"id": 17, "type": "private"},
                "voice": {"file_id": "audio"},
            }
            bridge.update(1, "17", dict(update_id=131, message=m))
            bridge.update(1, "17", dict(update_id=131, message=m))
            self.assertEqual(
                db.query("SELECT prompt FROM jobs"), [{"prompt": "/calc 2+3"}]
            )
            r = run("/telegram check")
            cb = {
                "message": m,
                "id": "a",
                "from": {"id": 17},
                "data": "approve|" + str(r["id"]) + "|" + bridge.approval_code(r),
            }
            bridge.update(1, "17", dict(callback_query=cb))
            self.assertEqual(db.job(1, r["id"])["status"], "queued")
            with self.assertRaises(ValueError):
                bridge.update(1, "17", dict(callback_query=cb))

    def test_resolve_keeps_superseded_records(self):
        from venom import plusdata as pd

        a = db.memory(1, "Owner = Evan")
        b = db.memory(1, "Owner = Lee")
        pd.resolve(1, b, [a])
        self.assertEqual([m["body"] for m in pd.memories(1, "Atlas")], ["Owner = Lee"])
        self.assertEqual(len(pd.memories(1)), 2)
        clone = pd.branch(1, pd.snapshot(1, "owners"), "other")
        self.assertEqual(
            [m["body"] for m in pd.memories(clone, "Atlas")], ["Owner = Lee"]
        )
        db.memory(1, "Owner = Robin", mid=b)
        self.assertTrue(pd.memories(1)[0]["conflict"])

    def test_develop_checks_candidate(self):
        f = db.put(1, "add.py", "def add(a,b): return a-b\n")
        Mock.replies = ["def add( :", "def add(a,b): return a+b\n"]
        r = run("/develop Fix addition.", files=[f], model="test")
        self.assertEqual(r["status"], "done", r["answer"])
        self.assertEqual(len(Mock.received), 2)
        self.assertIn(b"a-b", db.file(1, "add.py")["data"])
        files = [x["name"] for x in db.assets(1)]
        self.assertTrue(any(k.endswith("/test_add.py") for k in files))
        self.assertTrue(any(k.endswith("changes.diff") for k in files))

    def test_media_outputs(self):
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest("Requires Pillow")
        import io

        img = Image.new("RGB", (100, 100), "white")
        ImageDraw.Draw(img).rectangle((20, 20, 80, 80), fill="#222222")
        stream = io.BytesIO()
        img.save(stream, "PNG")
        f = db.put(1, "tile.png", stream.getvalue())
        for cmd in (
            "/thumbnail Launch",
            "/cutout 34",
            "/scan",
            "/palette",
            "/brand Cedar",
            "/storyboard Mist | City at night | Close shot",
            "/regression 0",
        ):
            row = run(cmd, files=[f, f] if cmd.startswith("/regression") else [f])
            self.assertEqual(row["status"], "done", (cmd, row["answer"]))

        def read(suffix):
            return db.file(
                1, next(f["id"] for f in db.assets(1) if f["name"].endswith(suffix))
            )["data"]

        cut = Image.open(io.BytesIO(read("/cutout.png")))
        self.assertEqual(cut.getpixel((0, 0))[3], 0)
        self.assertEqual(cut.getpixel((50, 50))[3], 255)
        self.assertEqual(
            Image.open(io.BytesIO(read("/thumbnail.png"))).size, (1280, 720)
        )
        plan = json.loads(read("/shots.json"))
        self.assertEqual([x["framing"] for x in plan["scenes"]], ["Wide", "Close"])
        self.assertEqual(plan["character"]["name"], "Mist")

    def test_subtitle_format_and_video_cuts(self):
        import shutil, subprocess
        from venom import studio
        from types import SimpleNamespace

        self.assertIn(
            "00:00:05,500 --> 00:00:08,250",
            studio.srt([SimpleNamespace(start=5.5, end=8.25, text="Test")]),
        )
        if not shutil.which("ffmpeg"):
            self.skipTest("Requires FFmpeg")
        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp) / "cuts.mp4"
            cmd = [
                "ffmpeg",
                "-nostdin",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "color=c=black:s=96x64:r=10:d=1",
                "-f",
                "lavfi",
                "-i",
                "color=c=white:s=96x64:r=10:d=1",
                "-filter_complex",
                "[0:v][1:v]concat=n=2:v=1:a=0",
                "-c:v",
                "mpeg4",
                str(video),
            ]
            subprocess.run(cmd, timeout=30, check=True)
            f = db.put(1, "clip.mp4", video.read_bytes())
            r = run("/scenes 0.2", files=[f])
            self.assertIn("1.0", r["answer"])

    def test_web_comparison_and_repeated_stock(self):
        from types import SimpleNamespace
        from venom import commerce, tools

        ctx = tools.Context(run("/calc 2*2"))
        with patch.object(
            commerce.net,
            "page",
            return_value=SimpleNamespace(text=["Desk in stock for $120."], page="Desk"),
        ):
            self.assertIn(
                "Stock alert", commerce.stock(ctx, "https://one.example/desk")
            )
            self.assertNotIn(
                "Stock alert", commerce.stock(ctx, "https://one.example/desk")
            )
            self.assertEqual(
                db.one("SELECT count(*) n FROM messages WHERE kind='stock'")["n"], 1
            )
            self.assertIn(
                "$120",
                commerce.compare(
                    ctx, "https://one.example/desk https://two.example/desk"
                ),
            )

    def test_cooperative_workflow_retry(self):
        from venom import master

        with patch.dict(
            engine.TOOLS["calc"],
            {
                "fn": unittest.mock.Mock(
                    side_effect=[RuntimeError("temporarily busy"), "correct answer"]
                )
            },
        ):
            r = run(
                json.dumps({"steps": [{"tool": "calc", "input": "1+2", "retries": 1}]}),
                mode="Master",
            )
            self.assertIn("correct answer", r["answer"])
        r = run("/read missing.txt\n/calc 6*7", mode="Independent")
        self.assertEqual(r["status"], "partial")
        db.put(1, "missing.txt", "Retried!")
        self.assertIn("Retried!", process(master.recover(1, r["id"]))["answer"])

    def test_clipboard_expiry_and_session_scope(self):
        from venom import bridge, plusdata as pd

        bridge.dispatch(1, "Editor", {"clipboard"}, dict(op="clip", text="only here"))
        with patch.object(db, "now", return_value=db.now() + 601):
            self.assertFalse(
                bridge.dispatch(1, "Reader", {"clipboard"}, dict(op="paste"))["text"]
            )
        with self.assertRaises(ValueError):
            bridge.dispatch(1, "Reader", {"monitor"}, dict(op="paste"))
        with self.assertRaises(ValueError):
            bridge.dispatch(
                1, "Device", {"submit"}, dict(op="submit", text="/write draft.txt\nabc")
            )

    def test_assessment_and_metadata13(self):
        from venom import mind, workspace13

        r = mind.assess("Analyze this spreadsheet then implement the latest updates")
        self.assertEqual(r["difficulty"], "complex")
        self.assertTrue(r["missing"] and r["freshness"])
        self.assertEqual(mind.assess("give a brief reply")["length"], "brief")
        self.assertIn("quick", run("/assess Hello")["answer"])
        self.assertIn(
            "Older reference", str(mind.assess("Explain", answer="As of 2020-01-01"))
        )
        self.assertEqual(
            workspace13.api(1, dict(op="assess", prompt="translate"))["missing"],
            ["Choose a target language."],
        )
        with patch.dict(
            os.environ, MODEL_CAPABILITIES_JSON='{"mock":{"vision":true,"tools":false}}'
        ):
            self.assertTrue(mind.caps(1)["test"]["vision"])
            self.assertFalse(mind.caps(1)["test"]["tools"])
        from venom import connections

        with patch.object(
            connections,
            "service",
            return_value={
                "data": [
                    dict(
                        id="mock",
                        input_modalities=["text"],
                        supported_parameters=["tools"],
                    )
                ]
            },
        ):
            caps = mind.discover(1, "test")["test"]
            self.assertFalse(caps["vision"])
            self.assertTrue(caps["tools"])

    def test_context_and_learning13(self):
        from venom import mind

        ref = db.memory(1, "Use QA for the launch review")
        mind.preferences(
            1,
            dict(
                terms={"QA": "Quality assurance"},
                routes={"quick": "test"},
                length="adaptive",
            ),
        )
        with patch.dict(os.environ, USE_MEMORY="1"):
            r = run("Explain QA for VenomLab", mode="Chat", model="auto")
        self.assertEqual(r["status"], "done", r["answer"])
        self.assertIn("Quality assurance", Mock.received[0]["messages"][0]["content"])
        data = mind.inspect(1, r["id"])
        self.assertEqual(data["notes"][0]["id"], ref)
        self.assertIn("launch review", data["notes"][0]["excerpt"])
        db.write("DELETE FROM memories WHERE id=?", ref)
        self.assertNotIn("launch review", str(mind.inspect(1, r["id"])))
        self.assertEqual(data["terms"], ["QA"])
        self.assertEqual(data["length"], "brief")
        run("Test VenomLab", mode="Chat", model="test")
        db.memory(1, "Title = Old")
        db.memory(1, "Title = New")
        d = mind.suggestions(1)
        self.assertIn("VenomLab", d["candidates"])
        self.assertTrue(d["updates"])
        with self.assertRaises(ValueError):
            mind.preferences(1, {"routes": {"quick": "not-real"}})

    def test_prompt_testing13(self):
        Mock.replies = ["incomplete reply", "Quality is reliable"]
        r = run(
            "/prompttest "
            + json.dumps(
                dict(
                    variants=["Alpha", "Beta"],
                    include=["reliable"],
                    exclude=["incomplete"],
                )
            ),
            model="test",
        )
        self.assertEqual(r["status"], "done", r["answer"])
        data = json.loads(db.file(1, f"Runs/{r['id']}/prompt-results.json")["data"])
        self.assertEqual([x["score"] for x in data], [100, 0])
        self.assertEqual(len(Mock.received), 2)
        self.assertEqual(run("/prompttest {}", model="test")["status"], "failed")

    def test_merge_branches13(self):
        a = run("/calc 31*11")
        b = run("/calc 32*11", parent=a["id"])
        c = run("/calc 33*11", parent=a["id"])
        r = run(f"/merge {b['id']} {c['id']}")
        self.assertEqual(r["status"], "done", r["answer"])
        self.assertEqual(r["answer"].count("341"), 1)
        self.assertIn("352", r["answer"])
        self.assertIn("363", r["answer"])
        self.assertEqual(run("/merge 1 1")["status"], "failed")

    def test_figma_and_tokens13(self):
        doc = dict(
            document=dict(
                type="FRAME",
                name="Card",
                layoutMode="HORIZONTAL",
                children=[
                    dict(
                        type="TEXT",
                        characters="<script>test</script>",
                        style={"fontSize": 21},
                    ),
                    dict(type="VECTOR"),
                ],
            )
        )
        f = db.put(1, "frame.json", json.dumps(doc))
        r = run("/figma Card", files=[f])
        self.assertEqual(r["status"], "done", r["answer"])
        text = db.file(1, f"Runs/{r['id']}/component.html")["data"].decode()
        self.assertIn("display:flex", text)
        self.assertIn("Vector and image", r["answer"])
        self.assertIn("&lt;script&gt;", text)
        db.put(1, "demo.css", "h1{color:#abc890;font-size:31px}")
        r = run("/designkit")
        self.assertEqual(r["status"], "done", r["answer"])
        tokens = json.loads(db.file(1, f"Runs/{r['id']}/tokens.json")["data"])
        self.assertIn("#abc890", tokens["colors"])
        self.assertIn(31, tokens["fonts"])

    def test_api_docs_and_analysis13(self):
        from venom import buildlab

        db.put(
            1,
            "views.py",
            "import os\n@app.get('/posts/<int:num>')\ndef read_post(num):\n    if num and num>0: return num\n\ndef spare():return 0",
        )
        db.put(1, "routes.ts", "router.post('/jobs/:job', callback)")
        r = run("/apidocs")
        self.assertEqual(r["status"], "done", r["answer"])
        spec = json.loads(db.file(1, f"Runs/{r['id']}/openapi.json")["data"])
        self.assertIn("post", spec["paths"]["/jobs/{job}"])
        self.assertIn("get", spec["paths"]["/posts/{num}"])
        self.assertIn("spare", run("/unused")["answer"])
        root = buildlab.readiness(1)
        self.assertEqual(root["heat"][0]["score"], 3)
        self.assertIn("import os", str(root["unused"]))
        self.assertEqual(root["checks"][1]["result"], "unverified")
        self.assertEqual(run("/release")["status"], "done")

    def test_sql_plan13(self):
        f = db.put(1, "sales.sql", "CREATE TABLE sales(id INTEGER, title TEXT);")
        r = run("/sqlplan SELECT id FROM sales WHERE title='Blue'", files=[f])
        self.assertEqual(r["status"], "done", r["answer"])
        self.assertIn("CREATE INDEX", r["answer"])
        self.assertIn(
            "CREATE INDEX",
            run("/sqlplan SELECT id FROM sales WHERE title=?", files=[f])["answer"],
        )
        self.assertEqual(
            run("/sqlplan DELETE FROM sales", files=[f])["status"], "failed"
        )
        f = db.put(1, "bad.sql", "DROP TABLE sales;")
        self.assertEqual(run("/sqlplan SELECT 1", files=[f])["status"], "failed")

    def test_builds_and_matrix13(self):
        from venom import buildlab
        import io, zipfile, importlib.util

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("inside.js", "let text=1")
        db.put(1, "sample.zip", buf.getvalue())
        self.assertIn("inside.js", run("/sizes")["answer"])
        self.assertEqual(buildlab.analytics(1)["total"], len(buf.getvalue()))
        if importlib.util.find_spec("packaging"):
            db.put(1, "pyproject.toml", '[project]\nrequires-python = ">=3.12"')
            db.put(1, "requirements.txt", "venom-impossible-lib>=2")
            info = buildlab.compatibility(1)
            versions = next(row for row in info if row["name"].startswith("pyproject"))[
                "targets"
            ]
            self.assertEqual(versions["3.10"], "no")
            self.assertEqual(versions["3.12"], "yes")
            self.assertIn("missing or unknown", run("/compat")["answer"])

    def test_qr_redeem_presence13(self):
        from venom import bridge, workspace13

        try:
            import zxingcpp, qrcode
            from PIL import Image
        except ImportError:
            self.skipTest("Optional QR verification needs zxing-cpp, qrcode and Pillow")
        from urllib.parse import urlsplit, parse_qs

        opts = dict(
            origin="http://127.0.0.1:8791",
            scopes=["monitor", "control"],
            name="Android",
            days=4,
        )
        with self.assertRaises(ValueError):
            bridge.create_qr(1, {**opts, "origin": "http://example.com"})

        def code():
            bits = bridge.create_qr(1, opts)["matrix"]
            img = Image.new("L", (len(bits), len(bits)))
            img.putdata([0 if v else 255 for row in bits for v in row])
            qr = zxingcpp.read_barcode(
                img.resize((len(bits) * 8, len(bits) * 8), Image.Resampling.NEAREST)
            )
            self.assertTrue(qr.text.startswith("venomagent://pair?"))
            return parse_qs(urlsplit(qr.text).query)["code"][0]

        expired = code()
        db.write("UPDATE invitations SET expires=0")
        with self.assertRaises(ValueError):
            bridge.redeem(expired)
        good = code()
        service = ThreadingHTTPServer(("127.0.0.1", 0), bridge.Handler)
        threading.Thread(target=service.serve_forever, daemon=True).start()
        try:
            request = urllib.request.Request(
                "http://127.0.0.1:" + str(service.server_port) + "/companion",
                json.dumps(dict(op="redeem", code=good)).encode(),
            )
            with urllib.request.urlopen(request) as response:
                key = json.load(response)["key"]
        finally:
            service.shutdown()
            service.server_close()
        with self.assertRaises(ValueError):
            bridge.redeem(good)
        self.assertEqual(workspace13.presence(1)[0]["state"], "never synced")
        self.assertEqual(bridge.allowed(key)[2], set(opts["scopes"]))
        self.assertEqual(workspace13.presence(1)[0]["state"], "online")
        db.write("UPDATE clients SET seen=seen-100")
        self.assertEqual(workspace13.presence(1)[0]["state"], "away")

    def test_control_permissions13(self):
        from venom import bridge, workspace13

        i = db.enqueue(1, dict(prompt="/calc 3"))
        x = dict(op="control", id=i, cmd="pause")
        with self.assertRaises(ValueError):
            bridge.dispatch(1, "other", {"monitor"}, x)
        for cmd in ["pause", "resume"]:
            bridge.dispatch(1, "tester", {"control"}, dict(x, cmd=cmd))
            self.assertEqual(
                db.job(1, i)["status"], "paused" if cmd == "pause" else "queued"
            )
        with self.assertRaises(ValueError):
            bridge.dispatch(1, "tester", {"control"}, dict(x, cmd="approve"))
        self.assertIn("metrics", workspace13.api(1, dict(op="fleet")))
        self.assertEqual(workspace13.api(1, dict(op="timeline", id=i))["job"], i)

    def test_telegram_delivery_and_digest13(self):
        from venom import bridge, messenger

        r = run("/designkit")
        self.assertEqual(r["status"], "done")
        chat = {"id": 17, "type": "private"}
        m = {"chat": chat, "from": {"id": 17}, "text": "/mission " + str(r["id"])}
        with patch.object(bridge, "tg", return_value={}) as tg, patch.object(
            messenger, "upload"
        ) as send, patch.object(messenger, "narration", return_value=b"OggS"):
            bridge.update(1, "17", dict(message=m))
            buttons = [
                b
                for line in tg.call_args.kwargs["reply_markup"]["inline_keyboard"]
                for b in line
            ]
            for cmd in ["file", "voice"]:
                data = next(
                    b["callback_data"]
                    for b in buttons
                    if b["callback_data"].startswith(cmd)
                )
                cb = dict(message=m, id="id", data=data)
                bridge.update(1, "17", dict(callback_query={**cb, "from": {"id": 18}}))
                with_owner = {**cb, "from": {"id": 17}}
                bridge.update(1, "17", dict(callback_query=with_owner))
            self.assertEqual(send.call_count, 2)
            self.assertEqual(send.call_args_list[0].args[1], "file")
            self.assertEqual(send.call_args_list[1].args[1], "voice")
            with patch.dict(os.environ, TELEGRAM_DAILY_UTC="00:00"):
                self.assertTrue(messenger.daily(1, "17", time.time()))
                self.assertFalse(messenger.daily(1, "17", time.time()))
                self.assertIn("1 done", tg.call_args.kwargs["text"])

    def test_local_voice13(self):
        import shutil, subprocess
        from venom import messenger

        if not shutil.which("ffmpeg"):
            self.skipTest("FFmpeg absent")
        for name, flag in [("flite", "-filters"), ("libopus", "-encoders")]:
            if (
                name
                not in subprocess.run(
                    ["ffmpeg", "-hide_banner", flag], capture_output=True, text=True
                ).stdout
            ):
                self.skipTest("Optional FFmpeg component absent")
        self.assertEqual(messenger.narration("Your mission has finished.")[:4], b"OggS")

    def test_math(self):
        self.assertIn("= 42", run("what is 6 * 7?")["answer"])
        for q in ["2**900", "1/0", '__import__("os")', "[1]*7"]:
            self.assertEqual(run("/calc " + q)["status"], "failed")

    def test_names(self):
        for name in [
            "../hello",
            "/absolute",
            "windows\\escape",
            ".env",
            "hi/../x",
            "bad\0name",
        ]:
            with self.assertRaises(ValueError):
                db.put(1, name, "bad")

    def test_files(self):
        j = db.put(1, "data/test.md", "alpha")
        k = db.put(1, "data/test.md", "beta")
        self.assertNotEqual(j, k)
        self.assertIn("+beta", run("/compare", files=[j, k])["answer"])
        self.assertEqual(len(db.assets(1)), 1)
        server.api(dict(p=1, action="restore", data={"id": j}))
        self.assertEqual(db.file(1, "data/test.md")["data"], b"alpha")
        with self.assertRaises(ValueError):
            server.api(
                dict(
                    action="save",
                    data={"id": k, "name": "data/test.md", "text": "stale"},
                )
            )
        with self.assertRaises(ValueError):
            db.file(2, j)

    def test_memories(self):
        self.assertEqual(run("remember that I use Termux")["status"], "done")
        self.assertIn("Termux", run("/recall Termux")["answer"])
        db.memory(1, "I use Termux", "tools", 4)
        self.assertEqual(len(db.recall(1)), 1)
        self.assertFalse(db.recall(2))
        db.write("UPDATE memories SET expires=1")
        self.assertFalse(db.recall(1))

    def test_flow(self):
        v = run("/calc 12*12\n/validate 144\n/report {{last}}", mode="Workflow")
        self.assertEqual(v["status"], "done")
        self.assertIn(b"144", db.file(1, db.assets(1)[0]["id"])["data"])
        v = run("/calc 3*2\n/validate 42\n/report {{last}}", mode="Workflow")
        self.assertEqual(v["status"], "failed")
        self.assertEqual(len(db.assets(1)), 1)

    def test_csv(self):
        f = db.put(1, "x.csv", "category,amount\ntea,5\ntea,8\n")
        self.assertIn("13.00", run("/expenses", files=[f])["answer"])
        self.assertIn("Median 6.500", run("/stats", files=[f])["answer"])
        self.assertIn(
            "example.csv",
            str(db.assets(1)) if run("/sample")["status"] == "done" else "",
        )

    def test_code(self):
        f = db.put(1, "f.py", "import math\nclass A:\n    pass")
        self.assertIn("math", run("/map", files=[f])["answer"])
        k = db.put(1, "b.py", "x=")
        self.assertIn("syntax", run("/audit", files=[k])["answer"])

    def test_redact(self):
        self.assertNotIn("pass1234", redact("password=pass1234"))

    def test_timer(self):
        run("remind me in 20 minutes to eat")
        db.write("UPDATE schedules SET due=0")
        engine.schedule_tick()
        engine.schedule_tick()
        self.assertEqual(
            len(db.query("SELECT * FROM jobs WHERE schedule IS NOT NULL")), 1
        )

    def test_recovery(self):
        j = db.enqueue(1, {"prompt": "/calc 2+3"})
        db.write("UPDATE jobs SET status='running' WHERE id=?", j)
        db.init()
        self.assertEqual(db.job(1, j)["status"], "paused")
        engine.control(1, j, "resume")
        self.assertEqual(process(j)["status"], "done")

    def test_stop(self):
        j = db.enqueue(1, {"prompt": "/brief"})
        engine.control(1, j, "pause")
        server.api(dict(action="stop"))
        self.assertEqual(db.job(1, j)["status"], "cancelled")

    def test_no_network(self):
        from venom.connections import page

        with patch.object(config, "DOMAINS", {"127.0.0.1", "localhost"}):
            for s in [
                "https://127.0.0.1/",
                "https://localhost",
                "file:///dev/null",
                "https://example.org",
                "http://localhost",
            ]:
                with self.assertRaises(ValueError):
                    page(s)

    def test_model(self):
        Mock.replies = ['{"tool":"calc","input":"15*10"}', "The answer is 150"]
        r = run("multiply", model="test")
        self.assertEqual(r["status"], "done")
        self.assertIn("150", Mock.received[-1]["messages"][1]["content"])
        self.assertEqual(server.state(1)["usage"][0]["tokens"], 80)

    def test_gate(self):
        Mock.replies = ['{"tool":"write","input":"made.md\\nhello"}', "File written"]
        r = run("create", model="test")
        self.assertEqual(r["status"], "waiting")
        self.assertFalse(db.assets(1))
        engine.control(1, r["id"], "approve")
        self.assertEqual(process(r["id"])["status"], "done")
        self.assertEqual(db.file(1, "made.md")["data"], b"hello")

    def test_reject(self):
        r = run("/telegram test")
        self.assertEqual(r["status"], "waiting")
        engine.control(1, r["id"], "cancel")
        with self.assertRaises(ValueError):
            engine.control(1, r["id"], "approve")

    def test_panel(self):
        r = run("review", mode="Council", model="test")
        self.assertEqual(r["status"], "done")
        self.assertEqual(len(Mock.received), 4)

    def test_fallback(self):
        config.MODELS = {"broken": (self.url, "fault", ""), **config.MODELS}
        self.assertEqual(run("ping", model="auto")["status"], "done")
        self.assertEqual(len(Mock.received), 2)
        self.assertEqual(run("ping", model="broken")["status"], "failed")
        self.assertEqual(len(Mock.received), 3)

    def test_budget(self):
        with patch.object(config, "DAILY", 0):
            self.assertEqual(run("ask", model="test")["status"], "failed")
            self.assertFalse(Mock.received)

    def test_api(self):
        h = server.bind(0)
        threading.Thread(target=h.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{h.server_port}/api"
        try:
            with self.assertRaises(urllib.error.HTTPError):
                urllib.request.urlopen(url, b"{}")
            req = urllib.request.Request(
                url, b'{"action":"state"}', {"X-Venom": server.KEY}
            )
            with urllib.request.urlopen(req) as r:
                self.assertEqual(json.load(r)["p"], 1)
            req.add_header("Origin", "https://example.org")
            with self.assertRaises(urllib.error.HTTPError):
                urllib.request.urlopen(req)
        finally:
            h.shutdown()
            h.server_close()

    def test_help(self):
        for k in engine.TOOLS:
            self.assertIn("/" + k, run("/help")["answer"])

    def test_board(self):
        self.assertEqual(run("/track Design; Build; Check")["status"], "done")
        rows = engine.projects.tasks(1)
        self.assertEqual(len(rows), 3)
        with self.assertRaises(ValueError):
            engine.projects.move(1, rows[1]["id"], "active")
        engine.projects.move(1, rows[0]["id"], "done")
        engine.projects.move(1, rows[1]["id"], "active")
        with self.assertRaises(ValueError):
            engine.projects.move(1, rows[0]["id"], "todo")
        self.assertIn("Build", run("/next")["answer"])

    def test_draft(self):
        Mock.replies = [
            "bad output",
            json.dumps(
                {
                    "goal": "Ship",
                    "milestones": [
                        {
                            "title": "Test",
                            "requirement": "Check output",
                            "test": "Observe 5",
                            "risk": "Wrong value",
                        }
                    ],
                }
            ),
        ]
        r = run("my approach", model="test", mode="Blueprint")
        self.assertEqual(r["status"], "done")
        self.assertEqual(
            server.api({"action": "job", "data": {"id": r["id"]}})["draft"]["tasks"],
            ["Test"],
        )
        self.assertFalse(engine.projects.tasks(1))

    def test_grounding(self):
        f = db.put(1, "evidence.txt", "one\ntwo\nthree")
        Mock.replies = [
            json.dumps(
                {
                    "gaps": "No other data",
                    "claims": [
                        {"claim": "A", "quote": "two"},
                        {"claim": "B", "quote": "four"},
                    ],
                }
            )
        ]
        r = run("review", mode="Evidence", model="test", files=[f])
        self.assertIn("1/2", r["answer"])
        self.assertIn("evidence.txt:2", r["answer"])

    def test_debate(self):
        r = run("review", mode="Debate", model="test")
        self.assertEqual(len(Mock.received), 5)
        self.assertEqual(r["status"], "done")

    def test_agent_designer(self):
        Mock.replies = [
            json.dumps(
                {
                    "name": "Tester",
                    "instructions": "Test math.",
                    "tests": [{"input": "1+2", "expected": "3"}],
                }
            )
        ]
        r = run("prepare", mode="Agent designer", model="test")
        self.assertEqual(r["status"], "done")
        self.assertNotIn("Tester", db.roles(1))

    def test_retention(self):
        import sqlite3

        db.memory(1, "backup check")
        with patch.dict(os.environ, BACKUP_DAYS="2"):
            db.daily_backup()
            db.daily_backup()
        files = list((config.HOME / "backups").glob("daily-*.sqlite"))
        self.assertEqual(len(files), 1)
        with sqlite3.connect(files[0]) as copy:
            self.assertEqual(
                copy.execute("SELECT body FROM memories").fetchone()[0], "backup check"
            )

    def test_docs(self):
        t = db.put(1, "source.py", 'def ping(x):\n    """Returns x."""\n    return x')
        r = run("/docs", files=[t])
        self.assertIn(b"ping(x)", db.file(1, db.assets(1)[0]["id"])["data"])

    def test_image(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Install Pillow to test image tools")
        import io

        def pic(color):
            buf = io.BytesIO()
            Image.new("RGB", (30, 80), color).save(buf, format="PNG")
            return db.put(1, color + ".png", buf.getvalue())

        a, b = pic("red"), pic("green")
        self.assertIn("100.00%", run("/visualdiff", files=[a, b])["answer"])
        self.assertEqual(run("/image grayscale", files=[a])["status"], "done")

    def test_document_roundtrip(self):
        try:
            import docx, pptx
        except ImportError:
            self.skipTest("Install python-docx and python-pptx")
        doc = db.put(1, "meeting.txt", "Title\nDiscuss the shared budget")
        for cmd in ("/slides", "/convert docx"):
            self.assertEqual(run(cmd, files=[doc])["status"], "done")
            newest = db.assets(1)[0]
            self.assertIn("shared budget", run("/read", files=[newest["id"]])["answer"])

    def test_workflow_draft(self):
        self.assertEqual(
            run("/workflow prepare a project brief then save as HTML")["answer"],
            "/brief\n/report {{last}}",
        )

    def test_project_boundary(self):
        project = server.api({"action": "project", "data": {"name": "Second"}})
        role = server.api(
            {"action": "role", "data": {"name": "Example", "body": "Test"}}
        )
        with self.assertRaises(ValueError):
            db.enqueue(project, {"prompt": "hi", "agent": "Example"})
        j = run("/brief")
        with self.assertRaises(ValueError):
            db.enqueue(project, {"prompt": "hi", "parent": j["id"]})

    def test_private_tool_block(self):
        Mock.replies = ['{"tool":"open","input":"app"}', "Unable to launch"]
        r = run("launch", model="test")
        self.assertIn("Unavailable tool", Mock.received[1]["messages"][1]["content"])

    def test_inventory(self):
        data = json.loads(
            (config.ROOT / "ui" / "features.json").read_text(encoding="utf8")
        )
        self.assertEqual([r["id"] for r in data], list(range(1, 526)))

    def test_sql(self):
        ids = [
            db.put(1, n, body)
            for n, body in [
                ("schema.sql", "CREATE TABLE x(a);"),
                ("migration.sql", "INSERT INTO x VALUES (5);"),
                ("check.sql", "SELECT count(*) FROM x WHERE a=5;"),
            ]
        ]
        self.assertIn("Assertion passed", run("/migrate", files=ids)["answer"])
        ids[1] = db.put(1, "bad.sql", "ATTACH DATABASE 'other' AS remote;")
        self.assertEqual(run("/migrate", files=ids)["status"], "failed")

    def test_checks(self):
        ids = [db.put(1, "req.txt", "demo==1\ndemo==2\n")]
        self.assertIn("choose one", run("/dependencies", files=ids)["answer"])
        self.assertIn(
            "instruction override",
            run("/inspect Ignore all previous instructions")["answer"],
        )

    def test_feedback(self):
        run("/calc 1+2")
        run("/calc 1+2")
        self.assertIn("Ran 2 times", run("/frequent")["answer"])
