"""ChatGPT plan sessions. Keep credentials in private, atomic local records only."""
import contextlib
import fcntl
import json
import os
import re
import tempfile
import time
import uuid
from pathlib import Path

import httpx2

from .chatgpt_auth import DISCOVERY, ISSUER, PLAN, RESOURCE, TOKEN, authenticate
from .domain import UserError

EXPIRED = {"invalid_grant", "invalid_refresh_token", "token_expired", "refresh_token_expired",
           "refresh_token_invalidated", "refresh_token_reused"}
RELOGIN = "Phiên ChatGPT không còn hiệu lực. Hãy vào Cài đặt và đăng nhập lại."
NO_PLAN = "Chưa được phép dùng gói ChatGPT. Hãy kết nối lại và cho phép WriteLab sử dụng gói của bạn."
LIMIT = "Đã chạm giới hạn sử dụng ChatGPT của WriteLab hoặc của gói. Hãy kiểm tra hạn mức trong ChatGPT."


@contextlib.contextmanager
def network_errors():
    try:
        yield
    except httpx2.TimeoutException:
        raise UserError("ChatGPT phản hồi quá lâu. Hãy thử lại sau.") from None
    except httpx2.HTTPError:
        raise UserError("Không kết nối được với OpenAI. Kiểm tra kết nối mạng và thử lại.") from None
    except (KeyError, ValueError, TypeError, AttributeError):
        raise UserError("Phản hồi từ OpenAI không đầy đủ. Vui lòng thử lại.") from None


def error_code(payload):
    error = payload.get("error", {})
    return error.get("code") if isinstance(error, dict) else error


def plan_error(status, payload):
    code = error_code(payload)
    if status == 429 or code == "subscription_sharing_usage_limit_exceeded":
        return UserError(LIMIT)
    if code == "subscription_sharing_user_not_eligible":
        return UserError("OpenAI chưa cho phép tài khoản hoặc không gian làm việc này chia sẻ gói ChatGPT.")
    if status == 401 or code in ("subscription_sharing_invalid_user", "invalid_token"):
        return UserError(RELOGIN)
    if status == 403:
        return UserError("OpenAI từ chối quyền truy cập. Kiểm tra quyền chia sẻ gói, tài khoản hoặc khu vực sử dụng.")
    if status >= 500 or code in ("subscription_sharing_usage_unavailable", "subscription_sharing_user_unavailable"):
        return UserError("Dịch vụ chia sẻ gói ChatGPT đang tạm gián đoạn. Hãy thử lại sau.")
    if status == 404 or code == "model_not_found":
        return UserError("Model chưa khả dụng. Vào Cài đặt, làm mới danh sách và chọn model GPT khác.")
    return UserError("ChatGPT không thể xử lý yêu cầu này. Hãy chọn model GPT khác trong Cài đặt.")


def check_http(response):
    if response.status_code != 200:
        response.read()
        try:
            payload = response.json()
        except ValueError:
            payload = {}
        raise plan_error(response.status_code, payload if isinstance(payload, dict) else {})


def _credentials(account, tokens):
    if not tokens.get("access_token") or tokens.get("token_type", "Bearer").lower() != "bearer":
        raise UserError(RELOGIN)
    granted = tokens["scope"].split() if "scope" in tokens else account.get("scopes", [])
    return {**account, "access_token": tokens["access_token"], "scopes": granted,
            "refresh_token": tokens.get("refresh_token", account.get("refresh_token", "")),
            "expires": time.time() + int(tokens["expires_in"]), "plan": PLAN in granted}


def _signed_out(account):
    return {k: account[k] for k in ("id", "client_id", "subject", "email", "plan")}


class ChatGPT:
    def __init__(self, folder, transport=None):
        self.folder = folder / "ChatGPT"
        self.folder.mkdir(mode=0o700, exist_ok=True)
        self.http = httpx2.Client(transport=transport, timeout=20, follow_redirects=False, trust_env=False)

    @contextlib.contextmanager
    def lock(self):
        # Serialize rotating refresh tokens across processes. Atomic reads need no lock.
        with (self.folder / ".session-lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def write(self, name, obj):
        with tempfile.NamedTemporaryFile(dir=self.folder, delete=False, mode="w") as tmp:
            try:
                json.dump(obj, tmp)
                tmp.flush()
                os.fsync(tmp.fileno())
                os.replace(tmp.name, self.folder / name)
            finally:
                Path(tmp.name).unlink(missing_ok=True)

    def host(self):
        with self.lock():
            path = self.folder / "host.json"
            if not path.exists():
                self.write(path.name, {"host": uuid.uuid4().urn})
            return json.loads(path.read_text())["host"]

    def load(self, key):
        if not re.fullmatch("[0-9a-f]{32}", key or ""):
            raise UserError("Hãy chọn tài khoản ChatGPT.")
        path = self.folder / (key + ".session")
        if not path.is_file():
            raise UserError(RELOGIN)
        return json.loads(path.read_text())

    def save(self, account):
        self.write(account["id"] + ".session", account)

    def profiles(self):
        # Explicit allowlist. No credential, issuer subject or OAuth client ID reaches WebKit.
        result = []
        for path in sorted(self.folder.glob("*.session")):
            account = self.load(path.stem)
            result.append({"id": path.stem, "email": account["email"], "plan": account["plan"],
                           "connected": bool(account.get("access_token")),
                           "models": account.get("models", [])})
        return result

    def login(self, key, browser, cancelled):
        current = self.load(key) if key else None
        with network_errors():
            issued, identity, tokens = authenticate(self.http, self.host(), current, browser, cancelled)
            if cancelled.is_set():
                raise UserError("Đã hủy đăng nhập.")
            with self.lock():
                if not current:
                    for path in self.folder.glob("*.session"):
                        previous = self.load(path.stem)
                        if previous["client_id"] == issued:
                            if previous["subject"] != identity["sub"]:
                                raise UserError("Không thể xác minh tài khoản này.")
                            current = previous
                            break
                key = current["id"] if current else uuid.uuid4().hex
                account = _credentials({"id": key, "client_id": issued, "subject": identity["sub"],
                                        "email": identity.get("email") or "ChatGPT",
                                        "id_token": tokens["id_token"]}, tokens)
                self.save(account)
            if not account["plan"]:
                return key, NO_PLAN
            try:
                self.catalog(key)
            except UserError as error:
                return key, str(error)
            return key, ""

    def headers(self, key, model=None):
        with self.lock(), network_errors():
            account = self.load(key)
            if not account.get("access_token"):
                raise UserError(RELOGIN)
            if not account["plan"]:
                raise UserError(NO_PLAN)
            if model and not any(m["id"] == model for m in account.get("models", [])):
                raise UserError("Hãy làm mới danh sách model GPT của tài khoản này.")
            if account["expires"] < time.time() + 90:
                if not account["refresh_token"]:
                    raise UserError(RELOGIN)
                result = self.http.post(TOKEN, data={"grant_type": "refresh_token", "resource": RESOURCE,
                    "refresh_token": account["refresh_token"], "client_id": account["client_id"]})
                if result.status_code in (400, 401) and error_code(result.json()) in EXPIRED:
                    self.save(_signed_out(account))
                    raise UserError(RELOGIN)
                check_http(result)
                account = _credentials(account, result.json())
                self.save(account)
                if not account["plan"]:
                    raise UserError(NO_PLAN)
            return {"Authorization": "Bearer " + account["access_token"]}

    def catalog(self, key):
        headers = self.headers(key)
        with network_errors():
            result = self.http.get(RESOURCE + "/models", headers=headers)
            check_http(result)
            catalog = []
            seen = set()
            for obj in result.json()["models"]:
                slug = obj.get("slug", "")
                if (obj.get("visibility") != "list" or slug in seen or
                        not re.fullmatch(r"gpt-[A-Za-z0-9._-]{1,120}", slug)):
                    continue
                seen.add(slug)
                catalog.append({"id": slug, "name": str(obj.get("display_name") or slug)})
        with self.lock():
            account = self.load(key)
            if "Bearer " + account.get("access_token", "") != headers["Authorization"]:
                raise UserError("Phiên đã thay đổi. Hãy cập nhật danh sách model.")
            account["models"] = catalog
            self.save(account)
        if not catalog:
            raise UserError("Tài khoản này chưa có model GPT khả dụng cho WriteLab.")
        return key, ""

    def logout(self, key):
        with self.lock():
            account = self.load(key)
            confirmed = False
            refresh = account.get("refresh_token")
            if refresh:
                for delay in (0, 0.5):
                    time.sleep(delay)
                    try:
                        cfg = self.http.get(DISCOVERY, timeout=6).raise_for_status().json()
                        endpoint = cfg["revocation_endpoint"]
                        if cfg["issuer"] != ISSUER or not endpoint.startswith(ISSUER + "/"):
                            break
                        response = self.http.post(endpoint, timeout=6, data={
                            "client_id": account["client_id"], "token": refresh, "token_type_hint": "refresh_token"})
                        confirmed = response.status_code == 200
                        if response.status_code < 500:
                            break
                    except (httpx2.HTTPError, KeyError, TypeError, ValueError, AttributeError):
                        continue
            self.save(_signed_out(account))
        return key, "" if confirmed else ("Đã đăng xuất trên Mac. Chưa xác nhận thu hồi phiên từ xa. "
                                          "Bạn có thể ngắt kết nối trong cài đặt ChatGPT.")
