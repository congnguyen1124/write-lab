"""Exercise 9Router transport and settings without sending any data to a real provider."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import httpx2

from tests.diagrams import diagram_set
from tests.test_writelab import grade_response, solo_response
from writelab.demo import sample_hints, sample_set
from writelab.domain import UserError
from writelab.desktop import claim_window
from writelab.router_runtime import RouterRuntime
from writelab.router import RouterTutor, endpoint, is_gpt
from writelab.service import Workspace

BASE = "https://gateway.example.org/ai/v1"
NAME = "openai/gpt-5.4"


class FakeRouter:
    def __init__(self):
        self.calls = []
        self.error = 0
        self.bad_json = False

    def handle(self, request):
        self.calls.append(request)
        if self.error:
            return httpx2.Response(self.error, json={"error": "sensitive-test-key"},
                                   headers={"location": "https://other.example.org/v1/models"})
        if request.method == "GET":
            assert request.url.path == "/ai/v1/models"
            return httpx2.Response(200, json={"data": [{"id": i} for i in
                ("other/other", NAME, NAME, "a/openai/gpt-4o", "gpt-image-1", "gpt-4o-audio-preview",
                 "cx/gpt-5.4[1m]", "test/<tag>", "foo/llama-2")]})
        assert request.url.path == "/ai/v1/chat/completions"
        body = json.loads(request.content)
        assert body["model"] == NAME and body["stream"] is False
        fmt = body["response_format"]["json_schema"]
        assert fmt["strict"] and fmt["schema"]["additionalProperties"] is False
        assert [m["role"] for m in body["messages"]] == ["system", "user"]
        data = {"Task2Set": solo_response(), "Grade": grade_response(), "PracticeSet": sample_set().model_dump(),
                "Hints": sample_hints("1").model_dump(), "Probe": {"status": "OK"}}[fmt["name"]]
        kind = json.loads(body["messages"][1]["content"]).get("requested_kind")
        if fmt["name"] == "PracticeSet" and kind in ("process", "map"):
            data = diagram_set(kind).model_dump()
        content = "{}" if self.bad_json else "```json\n" + json.dumps(data) + "\n```"
        return httpx2.Response(200, json={"choices": [{"finish_reason": "stop", "message": {"content": content}}]})


class RouterTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.api = MagicMock()
        self.api.read.side_effect = AssertionError("must not read the OpenAI key")
        self.api.status.return_value = "keychain"
        self.w = Workspace(self.folder, self.api)
        self.addCleanup(self.w.store.db.close)
        self.server = FakeRouter()
        self.w.router.transport = httpx2.MockTransport(self.server.handle)
        self.config = {"provider": "9router", "local": False, "base": BASE, "key": "sensitive-test-key",
                       "persist": False, "model": NAME, "target": 7.5}

    def run_job(self, action, data):
        work, finish = self.w.router_job(action, data) if action.startswith("router") else self.w.prepare(action, data)
        return finish(work())

    def test_web_and_app_share_only_a_managed_router(self):
        first, second = RouterRuntime(self.folder), RouterRuntime(self.folder)
        first.server.parent.mkdir(parents=True)
        first.server.touch()
        (self.folder / "node-path").touch()
        proc = MagicMock(pid=9876)
        proc.poll.return_value = None
        self.addCleanup(first.stop)
        self.addCleanup(second.stop)
        with patch.object(first, "_launch", side_effect=lambda: setattr(first, "process", proc)):
            first.start()
        with patch.object(second, "_owns_listener", return_value=True) as verify:
            second.start()
            verify.assert_called_once_with("9876")
        self.assertTrue(second.shared)
        second.stop()
        proc.terminate.assert_not_called()
        self.assertTrue(first.running)
        first.stop()
        proc.terminate.assert_called_once()
        with patch.object(second, "_launch", side_effect=UserError("port busy")):
            with self.assertRaises(UserError):
                second.start()
        self.assertIsNone(second.lease)

    def test_second_copy_reuses_window_then_releases_lock(self):
        with patch("writelab.desktop.A.NSRunningApplication") as applications:
            with claim_window(self.folder):
                self.assertIsNone(claim_window(self.folder))
                owner = applications.runningApplicationWithProcessIdentifier_.return_value
                owner.activateWithOptions_.assert_called_once()
            with claim_window(self.folder) as lock:
                self.assertFalse(lock.closed)

    def test_url_filter_and_model_validation(self):
        self.assertEqual(endpoint("https://gateway.example.org/ai/v1/chat/completions/"), BASE)
        self.assertEqual(endpoint("http://localhost:20128"), "http://localhost:20128/v1")
        for address in ("http://remote.example.org", "http://127.0.0.1@other.example.org",
                        "https://user:secret@host/v1", "https://host/?key=bad", "file:///etc", "https://host:abc"):
            with self.assertRaises(UserError):
                endpoint(address)
        self.assertTrue(is_gpt("cx/gpt-6.3-astra[1m]"))
        self.assertFalse(is_gpt("gpt-4o-realtime-preview"))
        self.assertFalse(is_gpt("other/claude"))
        with self.assertRaises(UserError):
            self.w.action("settings", dict(self.config, model="other/claude"))

    def test_models_and_minimal_probe(self):
        choices = self.run_job("routerModels", self.config)
        self.assertEqual(choices, [NAME, "a/openai/gpt-4o", "cx/gpt-5.4[1m]"])
        self.assertTrue(self.run_job("routerProbe", self.config))
        self.assertEqual(len(self.server.calls), 2)
        self.assertNotIn("IELTS", self.server.calls[1].content.decode())
        self.assertNotIn("sensitive-test-key", self.server.calls[1].content.decode())
        self.assertEqual(self.w.settings()["provider"], "chatgpt")

    def test_router_generates_only_task2(self):
        self.w.action("settings", self.config)
        item = self.run_job("generate", dict(topic="Social", mode="task2", essay_kind="discussion"))
        self.assertEqual(item["exam"], solo_response()["exam"])
        self.assertEqual(set(item["hints"]), {"2"})
        self.assertEqual(len(self.server.calls), 1)

    def test_router_can_create_and_grade_processes_and_maps(self):
        self.w.action("settings", self.config)
        for kind in ("process", "map"):
            item = self.run_job("generate", {"kind": kind, "topic": ""})
            visual = diagram_set(kind).exam.chart.model_dump()
            self.assertEqual(item["exam"]["chart"], visual)
            item["answers"]["1"][0] = "My report"
            self.w.store.save(item["id"], 0, item["answers"], item["elapsed"], "1")
            self.run_job("grade", {"id": item["id"], "task": "1"})
            messages = json.loads(self.server.calls[-1].content)["messages"]
            self.assertEqual(json.loads(messages[1]["content"])["chart"], visual)

    def test_full_workflow_uses_selected_router_and_no_openai_key(self):
        result = self.w.action("settings", self.config)
        self.assertTrue(result["ready"])
        self.assertEqual(result["model"], NAME)
        self.assertEqual(result["provider"], "9router")
        self.assertNotIn("sensitive-test-key", json.dumps(result))
        item = self.run_job("generate", {"kind": "line", "topic": "Social"})
        self.assertEqual(len(self.server.calls), 1)
        self.assertEqual(set(item["hints"]), {"1", "2"})
        self.run_job("hints", {"task": "1", "id": item["id"], "question": "Group ideas"})
        item["answers"]["1"][0] = "Student text"
        self.w.store.save(item["id"], 0, item["answers"], item["elapsed"], "1")
        out = self.run_job("grade", {"id": item["id"], "task": "1"})
        grade = out["grades"]["1"][0]
        self.assertTrue(grade["result"]["grammar"])
        self.assertEqual(grade["model"], NAME)
        self.assertEqual(grade["target"], 7.5)
        self.assertEqual(len(self.server.calls), 3)
        for req in self.server.calls:
            self.assertEqual(req.headers["authorization"], "Bearer sensitive-test-key")
        self.assertNotIn("sensitive-test-key", "\\n".join(self.w.store.db.iterdump()))
        self.api.read.assert_not_called()

    @patch.dict(os.environ, {"OPENAI_API_KEY": "openai-secret-never-forward"})
    def test_key_scoped_to_exact_server_and_session(self):
        self.w.action("settings", self.config)
        self.run_job("routerModels", dict(self.config, key=""))
        self.assertEqual(self.server.calls[-1].headers["authorization"], "Bearer sensitive-test-key")
        other = dict(self.config, key="", base="https://other.example.org/ai")
        self.run_job("routerModels", other)
        self.assertNotIn("authorization", self.server.calls[-1].headers)
        new_workspace = Workspace(self.folder, self.api)
        self.addCleanup(new_workspace.store.db.close)
        self.assertFalse(new_workspace.settings()["ready"])
        self.w.action("clearRouterKey", {})
        self.run_job("routerModels", dict(self.config, key=""))
        self.assertNotIn("authorization", self.server.calls[-1].headers)

    def test_no_redirect_no_fallback_no_duplicate_on_failure(self):
        self.w.action("settings", self.config)
        for status in (302, 401, 403, 404, 429, 503):
            self.server.error = status
            with self.assertRaises(UserError) as error:
                self.run_job("generate", {"kind": "line", "topic": ""})
            self.assertNotIn("sensitive-test-key", str(error.exception))
        self.server.error = 0
        self.server.bad_json = True
        with self.assertRaises(UserError):
            self.run_job("generate", {"kind": "line", "topic": ""})
        self.assertEqual(len(self.server.calls), 7)
        self.assertEqual(len(self.w.store.history()), 1)
        self.api.read.assert_not_called()

    def test_offline_router(self):
        def offline(request):
            raise httpx2.ConnectError("offline")
        tutor = RouterTutor(BASE, transport=httpx2.MockTransport(offline))
        with self.assertRaisesRegex(UserError, "Không kết nối được"):
            tutor.models()
