"""No user identity or API key. Real loopback callback and signed test ID tokens."""
import base64
import hashlib
import json
import tempfile
import threading
import time
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import parse_qs, urlencode, urlsplit
from unittest.mock import Mock, patch

import httpx2
import jwt
from cryptography.hazmat.primitives.asymmetric.rsa import generate_private_key

from tests.test_writelab import grade_response, solo_response
from writelab.chatgpt_auth import AUTH, DISCOVERY, DYNAMIC, ISSUER, JWKS, RESOURCE, SCOPES, TOKEN, authenticate
from writelab.demo import sample_hints, sample_set
from writelab.domain import UserError
from writelab.plan import ChatGPT
from writelab.service import Workspace


class PlanServer:
    """In-memory identity, catalog and Responses server for both unit and native UI tests."""
    def __init__(self):
        self.signing = generate_private_key(public_exponent=65537, key_size=2048)
        self.calls = []
        self.scope = SCOPES
        self.account = "tester"
        self.mode = "ok"
        self.replies = []
        self.catalog = [{"slug": "gpt-one", "display_name": "GPT One", "visibility": "list"},
                        {"slug": "gpt-hidden", "visibility": "hidden"},
                        {"slug": "not-gpt", "visibility": "list"},
                        {"slug": "gpt-two", "display_name": "GPT Two", "visibility": "list"}]

    def open_browser(self, url):
        assert url.startswith(AUTH + "?")
        self.query = q = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
        assert q["redirect_uri"].startswith("http://127.0.0.1:") and q["redirect_uri"].endswith("/auth/callback")
        assert q["resource"] == RESOURCE and q["code_challenge_method"] == "S256"
        assert q["scope"] == SCOPES
        callback = {"state": q["state"], "code": "test-code"}
        if q["client_id"] == DYNAMIC:
            assert q["agent_name_hint"] == "WriteLab"
            callback["client_id"] = "oaiapp_" + self.account
        else:
            assert "agent_name_hint" not in q
        if self.mode == "denied":
            callback["error"] = "access_denied"
        elif self.mode == "mismatch":
            callback["client_id"] = "other"

        def user():
            with httpx2.Client(trust_env=False, timeout=3) as local:
                for args in ({**callback, "state": "ignore-invalid"}, callback):
                    response = local.get(q["redirect_uri"] + "?" + urlencode(args))
                    self.replies.append(response.status_code)
        self.thread = threading.Thread(target=user)
        self.thread.start()
        return True

    def handle(self, request):
        url = str(request.url)
        self.calls.append((url, request))
        if url == TOKEN:
            form = {k: v[0] for k, v in parse_qs(request.content.decode()).items()}
            assert "client_secret" not in form and form["resource"] == RESOURCE
            assert form["client_id"] != DYNAMIC
            if form["grant_type"] == "refresh_token":
                assert "scope" not in form and form["refresh_token"] == "local-refresh"
                if self.mode == "expired":
                    return httpx2.Response(400, json={"error": "invalid_grant"})
                return httpx2.Response(200, json={"access_token": "rotated", "refresh_token": "new-refresh",
                                                  "expires_in": 3600})
            assert form["code"] == "test-code" and form["redirect_uri"] == self.query["redirect_uri"]
            pkce = base64.urlsafe_b64encode(hashlib.sha256(form["code_verifier"].encode()).digest())
            assert self.query["code_challenge"] == pkce.decode().rstrip("=")
            claims = dict(aud=form["client_id"], iss=ISSUER, sub=self.account, email="me@example.com",
                          exp=int(time.time()) + 3600, nonce=self.query["nonce"])
            if self.mode in ("nonce", "aud", "iss"):
                claims[self.mode] = "invalid"
            signing = (generate_private_key(public_exponent=65537, key_size=2048)
                       if self.mode == "signature" else self.signing)
            token = jwt.encode(claims, signing, algorithm="RS256", headers={"kid": "test"})
            return httpx2.Response(200, json=dict(id_token=token, access_token="local-access",
                                   refresh_token="local-refresh", expires_in=3600, scope=self.scope))
        if url == JWKS:
            key = jwt.algorithms.RSAAlgorithm.to_jwk(self.signing.public_key(), as_dict=True)
            return httpx2.Response(200, json={"keys": [{**key, "kid": "test", "alg": "RS256"}]})
        if url == DISCOVERY:
            return httpx2.Response(200, json={"issuer": ISSUER, "revocation_endpoint": ISSUER + "/revoke"})
        if url == ISSUER + "/revoke":
            assert b"token=local-refresh" in request.content and b"client_id=oaiapp_" in request.content
            return httpx2.Response(200)
        assert request.headers["Authorization"] in ("Bearer local-access", "Bearer rotated")
        if url == RESOURCE + "/models":
            return httpx2.Response(200, json={"models": self.catalog})
        assert url == RESOURCE + "/responses"
        req = json.loads(request.content)
        assert set(req) == {"model", "instructions", "input", "stream", "store", "text"}
        assert req["stream"] is True and not req["store"] and req["input"][0]["role"] == "user"
        assert req["model"] in ("gpt-one", "gpt-two")
        fmt = req["text"]["format"]
        assert fmt["strict"] and fmt["type"] == "json_schema"
        data = {"Task2Set": solo_response(), "Grade": grade_response(), "Hints": sample_hints("1").model_dump(),
                "PracticeSet": sample_set().model_dump()}[fmt["name"]]
        events = [{"type": "response.output_text.delta", "delta": json.dumps(data)}]
        if self.mode == "limit":
            events.append({"type": "response.failed", "response": {"error": {
                "code": "subscription_sharing_usage_limit_exceeded"}}})
        elif self.mode != "interrupted":
            events.append({"type": "response.completed", "response": {"status": "completed"}})
        return httpx2.Response(200, text="".join("data: " + json.dumps(e) + "\n\n" for e in events))


class PlanTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)
        self.vault = Mock()
        self.vault.status.return_value = "keychain"
        self.vault.read.side_effect = AssertionError("Paid key must not be read")
        self.w = Workspace(self.path, self.vault)
        self.addCleanup(self.w.store.db.close)
        self.server = PlanServer()
        self.w.chat = ChatGPT(self.path, httpx2.MockTransport(self.server.handle))

    def connect(self, key="", action="login"):
        work, finish = self.w.connection(action, {"id": key}, self.server.open_browser, threading.Event())
        try:
            return finish(work())
        finally:
            if hasattr(self.server, "thread"):
                self.server.thread.join(3)

    def test_plan_can_create_task2_only(self):
        self.connect()
        run, finish = self.w.prepare("generate", dict(topic="", mode="task2"))
        self.assertEqual(finish(run())["exam"], solo_response()["exam"])

    def test_loopback_catalog_persistence_and_all_tutor_actions(self):
        self.assertEqual(self.w.settings()["provider"], "chatgpt")
        self.assertFalse(self.w.settings()["ready"])
        outcome = self.connect()
        self.assertTrue(outcome["welcome"])
        self.assertEqual(self.server.replies, [400, 200])
        settings = outcome["settings"]
        self.assertEqual(settings["model"], "gpt-one")
        self.assertEqual([m["id"] for m in settings["profiles"][0]["models"]], ["gpt-one", "gpt-two"])
        for secret in ("local-access", "local-refresh", "oaiapp_", "id_token"):
            self.assertNotIn(secret, json.dumps(settings))
        key = settings["profile"]
        self.assertEqual((self.w.chat.folder / (key + ".session")).stat().st_mode & 0o777, 0o600)
        prefs = dict(provider="chatgpt", profile=key, model="gpt-two", target=7.5)
        self.w.action("settings", prefs)
        with self.assertRaises(UserError):
            self.w.action("settings", dict(prefs, model="gpt-hidden"))
        reopened = Workspace(self.path, self.vault)
        self.addCleanup(reopened.store.db.close)
        self.assertEqual(reopened.settings()["model"], "gpt-two")
        job, finish = self.w.prepare("generate", {"topic": "Social", "kind": "line"})
        item = finish(job())
        item["answers"]["1"][0] = "My task"
        self.w.store.save(item["id"], 0, item["answers"], item["elapsed"], "1")
        for action in ("hints", "grade"):
            job, finish = self.w.prepare(action, {"id": item["id"], "task": "1"})
            finish(job())
        self.assertTrue(self.w.store.load(item["id"])["grades"]["1"][0]["result"]["grammar"])
        submitted = [json.loads(r.content) for url, r in self.server.calls if url.endswith("/responses")]
        self.assertEqual([r["model"] for r in submitted], ["gpt-two"] * 3)
        self.vault.read.assert_not_called()

    def test_multiple_accounts_reauthorization_and_logout(self):
        first = self.connect()["settings"]["profile"]
        host = self.server.query["ext_agent_host_id"]
        self.assertFalse(self.connect(first)["welcome"])
        self.assertEqual(self.server.query["client_id"], "oaiapp_tester")
        self.assertEqual(host, self.server.query["ext_agent_host_id"])
        self.assertIn("id_token_hint", self.server.query)
        self.server.account = "second"
        with self.assertRaises(UserError):
            self.connect(first)
        other = self.connect()["settings"]["profile"]
        self.assertNotEqual(first, other)
        self.assertEqual(len(self.w.settings()["profiles"]), 2)
        self.connect(other, "logout")
        self.assertFalse(self.w.settings()["ready"])
        self.assertNotIn("access_token", self.w.chat.load(other))
        self.assertIn("access_token", self.w.chat.load(first))
        self.connect(other)
        self.assertEqual(self.server.query["client_id"], "oaiapp_second")
        self.assertNotIn("id_token_hint", self.server.query)

    def test_declined_and_invalid_signins_do_not_replace_active_account(self):
        first = self.connect()["settings"]["profile"]
        for failure in ("denied", "mismatch", "nonce", "aud", "iss", "signature"):
            self.server.mode = failure
            with self.assertRaises(UserError):
                self.connect(first)
            self.assertTrue(self.w.settings()["ready"])

    def test_no_consent_no_inference_and_no_paid_fallback(self):
        self.server.scope = "openid profile email"
        result = self.connect()
        self.assertTrue(result["warning"])
        self.assertFalse(result["settings"]["ready"])
        self.assertFalse(any(url.endswith("/models") for url, _ in self.server.calls))
        with self.assertRaises(UserError):
            self.w.prepare("generate", {"topic": "", "kind": "line"})
        self.vault.read.assert_not_called()
        self.server.scope = SCOPES
        self.connect(result["settings"]["profile"])
        self.assertEqual(self.server.query["prompt"], "consent")

    def test_refresh_rotation_or_confirmed_expiry(self):
        for mode in ("ok", "expired"):
            self.server.mode = mode
            key = self.connect()["settings"]["profile"]
            self.w.chat.save(dict(self.w.chat.load(key), expires=1))
            if mode == "ok":
                self.connect(key, "refreshModels")
                self.assertEqual(self.w.chat.load(key)["refresh_token"], "new-refresh")
            else:
                with self.assertRaises(UserError):
                    self.connect(key, "refreshModels")
                self.assertFalse(self.w.settings()["ready"])

    def test_concurrent_refresh_uses_one_rotating_token(self):
        key = self.connect()["settings"]["profile"]
        self.w.chat.save(dict(self.w.chat.load(key), expires=1))
        second = ChatGPT(self.path, httpx2.MockTransport(self.server.handle))
        with ThreadPoolExecutor(max_workers=2) as pool:
            requests = [pool.submit(client.headers, key) for client in (self.w.chat, second)]
            for request in requests:
                self.assertEqual(request.result(timeout=5)["Authorization"], "Bearer rotated")
        self.assertEqual(sum(url == TOKEN for url, _ in self.server.calls), 2)

    def test_empty_catalog_does_not_offer_unavailable_models(self):
        previous = self.connect()["settings"]
        self.server.catalog = [{"slug": "gpt-one", "visibility": "hidden"}]
        with self.assertRaisesRegex(UserError, "chưa có model"):
            self.connect(previous["profile"], "refreshModels")
        self.assertFalse(self.w.settings()["ready"])
        self.assertEqual(self.w.settings()["model"], "")
        self.vault.read.assert_not_called()

    def test_timeout_after_sleep_and_manual_cancel(self):
        stop = threading.Event()
        with patch("writelab.chatgpt_auth.time.time", side_effect=[100, 401]):
            with self.assertRaisesRegex(UserError, "hết 5 phút"):
                authenticate(None, "local", None, lambda url: True, stop)
        stop.set()
        with self.assertRaisesRegex(UserError, "hủy đăng nhập"):
            authenticate(None, "local", None, lambda url: True, stop)
        self.assertEqual(self.w.chat.profiles(), [])

    def test_incomplete_or_over_limit_never_saves_or_retries(self):
        self.connect()
        for kind, match in (("limit", "giới hạn"), ("interrupted", "ngắt")):
            self.server.mode = kind
            job, finish = self.w.prepare("generate", {"topic": "", "kind": "line"})
            with self.assertRaisesRegex(UserError, match):
                finish(job())
            self.assertEqual(len(self.w.store.history()), 1)
        self.assertEqual(sum(url.endswith("/responses") for url, _ in self.server.calls), 2)
        self.vault.read.assert_not_called()

