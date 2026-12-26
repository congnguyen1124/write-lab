"""Exercise the real loopback transport with a disposable shared workspace."""
from concurrent.futures import ThreadPoolExecutor
import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from tests.test_writelab import MemoryVault, MockTutor
from writelab.service import Workspace
from writelab.web import LocalServer


class BrowserTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.desktop = Workspace(self.home, MemoryVault(), MockTutor)
        self.addCleanup(self.desktop.chat.http.close)
        self.addCleanup(self.desktop.store.db.close)
        self.desktop.store.set_pref("provider", "api")
        self.server = LocalServer(0, self.home, lambda f, v: Workspace(f, MemoryVault(), MockTutor))
        self.addCleanup(self.server.server_close)
        thread = threading.Thread(target=self.server.serve_forever, args=(.01,), daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(self.server.shutdown)
        self.headers = {"Origin": self.server.origin, "Content-Type": "application/json",
                        "Authorization": "Bearer " + self.server.url.split("#")[1]}

    def request(self, route="/rpc", data=None, headers=None):
        conn = http.client.HTTPConnection(*self.server.server_address, timeout=5)
        try:
            conn.request("GET" if data is None else "POST", route, data, headers or {})
            response = conn.getresponse()
            return response.status, response.read()
        finally:
            conn.close()

    def rpc(self, action, data=None, client="tab1", error=False):
        status, body = self.request(data=json.dumps([client, action, data or {}]), headers=self.headers)
        self.assertEqual(status, 200)
        msg = json.loads(body)
        if error:
            self.assertTrue(msg.get("error"))
            return msg["error"]
        self.assertNotIn("error", msg)
        return msg["result"]

    def test_local_origin_and_session_are_required_and_only_assets_are_public(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        status, html = self.request("/")
        self.assertEqual(status, 200)
        self.assertIn(b"browser.js", html)
        self.assertNotIn(self.server.authorization, html)
        self.assertIn(b"pageFind", self.request("/find.js")[1])
        for path in ("/../web.py", "/writing.sqlite3", "/prompts/grading.md", "/rpc", "/.env"):
            self.assertEqual(self.request(path)[0], 404)
        for change in ({"Origin": "https://untrusted.example"}, {"Host": "other.example"},
                       {"Authorization": "Bearer wrong"}, {"Origin": "null"}):
            headers = {**self.headers, **change}
            self.assertEqual(self.request(data='["t","init",{}]', headers=headers)[0], 403)
        self.assertEqual(self.request(data="bad", headers=self.headers)[0], 400)
        self.assertEqual(self.request(data='["t","init",{}]')[0], 403)
        self.assertNotIn("unit-test-only", json.dumps(self.rpc("init")))
        self.rpc("unknownAction", error=True)

    def test_desktop_and_browser_share_drafts_timer_settings_and_results(self):
        item = self.rpc("init")["item"]
        self.rpc("appearance", {"language": "en", "theme": "dark"})
        self.assertEqual(self.desktop.appearance(), {"language": "en", "theme": "dark"})
        timer = self.rpc("timer", {"id": 1, "mode": "start"})
        self.assertEqual(self.desktop.store.load()["timer"], timer)
        item["answers"]["1"][0] = "From my browser."
        draft = dict(test_id=1, answers=item["answers"], elapsed=item["elapsed"], revision=0, current="1")
        self.assertEqual(self.rpc("save", draft), 1)
        local = self.desktop.store.load()
        self.assertEqual(local["answers"], item["answers"])
        local["answers"]["1"][0] = "Edited in app."
        self.desktop.store.save(1, 1, local["answers"], local["elapsed"], "1")
        self.rpc("save", draft, error=True)
        self.rpc("grade", {"id": 1, "task": "1", "revision": 1}, error=True)
        self.assertEqual(self.rpc("sync", {"id": 1})["item"]["answers"], local["answers"])
        self.rpc("grade", {"id": 1, "task": "1", "revision": 2})
        self.assertEqual(self.desktop.store.load()["grades"]["1"][0]["answers"], local["answers"]["1"])
        for kind in ("process", "map"):
            created = self.rpc("generate", {"kind": kind, "topic": "Social"})
            self.assertEqual(created["exam"]["chart"]["kind"], kind)
            self.assertEqual(self.desktop.store.load()["exam"], created["exam"])
        self.rpc("sync", {"id": 1})
        self.assertEqual(self.desktop.store.load()["id"], created["id"])

    def test_browser_task2_only_uses_same_workspace(self):
        formats = self.rpc("init")["essayFormats"]
        self.assertIn("discussion", formats)
        item = self.rpc("generate", dict(topic="City transport", mode="task2", essay_kind="discussion"))
        self.assertEqual(item["current"], "2")
        self.assertNotIn("task1", item["exam"])
        self.assertEqual(item["exam"], self.desktop.store.load()["exam"])

    def test_stale_intake_cannot_replace_or_clear_a_newer_form(self):
        original = self.rpc("intake")
        self.desktop.action("intake", dict(original, question="Question", essay="Newer essay"))
        self.rpc("intake", dict(original, essay="Older essay"), error=True)
        self.rpc("importEssay", dict(question="Prompt", answers=["Text", "", "", ""],
                                      revision=original["revision"]), error=True)
        self.assertEqual(self.rpc("intake")["essay"], "Newer essay")
        self.assertEqual(len(self.desktop.store.history()), 1)

    def test_cancellation_does_not_block_saves_or_create_a_partial_exam(self):
        started, resume = threading.Event(), threading.Event()
        generate = MockTutor.generate

        def slow(tutor, *args):
            started.set()
            resume.wait(4)
            return generate(tutor, *args)

        with patch.object(MockTutor, "generate", slow), ThreadPoolExecutor(1) as pool:
            waiting = pool.submit(self.rpc, "generate", {"kind": "map", "topic": ""}, "tab1", True)
            try:
                self.assertTrue(started.wait(3))
                self.rpc("intake", {"question": "Question", "essay": "Draft", "revision": 0})
                self.rpc("cancel", client="tab2")
                self.assertFalse(waiting.done())
                self.rpc("cancel")
                self.assertIn("dừng", waiting.result(2))
            finally:
                resume.set()
        self.assertEqual(len(self.desktop.store.history()), 1)
