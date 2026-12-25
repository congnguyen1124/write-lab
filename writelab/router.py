"""9Router's OpenAI-compatible chat endpoint, isolated from both OpenAI connections."""
import json
import re
from contextlib import contextmanager
from urllib.parse import urlsplit

import httpx2
from pydantic import BaseModel, ConfigDict, ValidationError

from .ai import Tutor
from .domain import UserError
from .router_runtime import LOCAL


def endpoint(value):
    """Allow cleartext only to loopback. Never put credentials in URLs."""
    url = str(value).strip().rstrip("/")
    try:
        p = urlsplit(url)
        host, port = p.hostname, p.port
    except ValueError:
        raise UserError("Địa chỉ máy chủ 9Router không hợp lệ.") from None
    if (not host or p.scheme not in ("http", "https") or p.username is not None or port == 0
            or any(ch in url for ch in "?#\\") or any(ch.isspace() or ord(ch) < 32 for ch in url)
            or not re.fullmatch(r"[A-Za-z0-9._:/\-]*", p.path)
            or ".." in p.path.split("/") or len(url) > 512):
        raise UserError("Nhập địa chỉ 9Router hợp lệ, không kèm mật khẩu, API key hoặc tham số.")
    if p.scheme == "http" and host not in ("127.0.0.1", "localhost", "::1"):
        raise UserError("Dùng HTTPS cho máy chủ ngoài Mac. HTTP chỉ dùng với localhost hoặc địa chỉ loopback.")
    if host != "::1" and not re.fullmatch("[A-Za-z0-9.-]+", host):
        raise UserError("Tên máy chủ 9Router không hợp lệ.")
    origin = p.scheme + "://" + ("[::1]" if host == "::1" else host) + (f":{port}" if port else "")
    path = p.path.removesuffix("/chat/completions").removesuffix("/models")
    return origin + (path if path.endswith("/v1") else path + "/v1")


def is_gpt(model):
    # Keep provider prefixes and context-size suffixes exactly as published.
    return (isinstance(model, str) and len(model) <= 180 and
            bool(re.fullmatch(r"(?:[a-z0-9_@.-]+/)*gpt-[0-9][a-z0-9_.:-]*(?:\[\d+[km]\])?", model, re.I))
            and not re.search(r"(?:audio|image|realtime|transcribe|tts|embedding|moderation)", model, re.I))


def router_key(value):
    key = value.strip()
    if len(key) > 1024 or not key.isascii() or any(not 33 <= ord(c) <= 126 for c in key):
        raise UserError("Key của 9Router không hợp lệ. Hãy kiểm tra lại ký tự hoặc khoảng trắng.")
    return key


def check_status(response):
    code = response.status_code
    if code == 200:
        return
    if code in (401, 403):
        raise UserError("9Router từ chối truy cập. Kiểm tra API key của router và quyền của nhà cung cấp.")
    if code == 429:
        raise UserError("9Router hoặc nhà cung cấp đã đạt hạn mức. Kiểm tra tài khoản trong Dashboard.")
    if code == 404:
        raise UserError("9Router không tìm thấy đường dẫn hoặc model. Kiểm tra URL và mã model đầy đủ.")
    if code in (400, 422):
        raise UserError("Model hoặc nhà cung cấp từ chối yêu cầu JSON. Hãy thử một model GPT hỗ trợ đầu ra có cấu trúc.")
    if code >= 500:
        raise UserError(f"9Router chưa xử lý được yêu cầu (HTTP {code}). Kiểm tra nguồn GPT trong Providers và thử model đã kết nối.")
    raise UserError(f"9Router phản hồi HTTP {code}. Kiểm tra URL, key và cấu hình máy chủ.")


@contextmanager
def router_errors():
    try:
        yield
    except httpx2.TimeoutException:
        raise UserError("9Router phản hồi quá lâu. Kiểm tra nhà cung cấp và thử lại.") from None
    except httpx2.HTTPError:
        raise UserError("Không kết nối được 9Router. Kiểm tra địa chỉ, chứng chỉ HTTPS và trạng thái máy chủ.") from None
    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
        raise UserError("Phản hồi 9Router không đúng định dạng. Kiểm tra địa chỉ API kết thúc bằng /v1.") from None


class Probe(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str


class RouterTutor(Tutor):
    def __init__(self, base, key="", model="", *, runtime=None, transport=None):
        self.base = endpoint(base)
        if runtime and self.base != LOCAL:
            raise UserError("Địa chỉ 9Router trên Mac không hợp lệ.")
        if model and not is_gpt(model):
            raise UserError("Hãy chọn mã model GPT do 9Router cung cấp.")
        self.runtime = runtime
        self.model = model
        self.key = router_key(key)
        self.transport = transport

    @contextmanager
    def connect(self, timeout):
        if self.runtime:
            self.runtime.start()
        headers = {"Authorization": "Bearer " + self.key} if self.key else {}
        with router_errors(), httpx2.Client(transport=self.transport, timeout=timeout, headers=headers,
                                             follow_redirects=False, trust_env=False) as client:
            yield client

    def models(self):
        with self.connect(15) as http:
            response = http.get(self.base + "/models")
            check_status(response)
            rows = response.json()["data"]
            ids = [r.get("id") for r in rows if isinstance(r, dict)]
            models = list(dict.fromkeys(model for model in ids if is_gpt(model)))
            if not models:
                raise UserError("9Router chưa liệt kê model GPT phù hợp. Kiểm tra Providers hoặc nhập mã GPT thủ công.")
            return models

    def probe(self):
        result = self.request(Probe, "Reply only with a JSON object containing the status string OK.",
                              {"request": "Return OK"}, 0)
        if result.status.strip().upper() != "OK":
            raise UserError("Model chưa trả đúng JSON kiểm tra. Hãy thử model GPT khác.")
        return True

    def request(self, schema, instructions, payload, limit):
        if not is_gpt(self.model):
            raise UserError("Chọn một model GPT trước khi gửi yêu cầu.")
        spec = schema.model_json_schema()
        # Some providers accept response_format but drop it on translation.
        # Include the contract in the trusted message too. Never replay an essay on failure.
        rules = (instructions + "\nReturn ONLY a JSON object matching this schema. No Markdown or commentary.\n"
                 + json.dumps(spec, ensure_ascii=False, separators=(",", ":")))
        body = {"model": self.model, "stream": False,
                "messages": [{"role": "system", "content": rules},
                             {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
                "response_format": {"type": "json_schema", "json_schema": {
                    "name": schema.__name__, "strict": True, "schema": spec}}}
        with self.connect(60 if schema is Probe else 240) as http:
            response = http.post(self.base + "/chat/completions", json=body)
            check_status(response)
            data = response.json()
            if data.get("error"):
                raise UserError("Nhà cung cấp báo lỗi. Kiểm tra nguồn GPT và model đã kết nối trong 9Router.")
            choice = data["choices"][0]
            if choice.get("finish_reason") not in (None, "stop"):
                raise UserError("9Router chưa trả đủ kết quả. Hãy chọn GPT khác hoặc rút ngắn yêu cầu.")
            content = choice["message"]["content"]
            if isinstance(content, list):
                content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
            if isinstance(content, str):
                text = content.strip()
                if text.startswith("```") and text.endswith("```"):
                    text = text[3:-3].removeprefix("json").strip()
                try:
                    return schema.model_validate_json(text)
                except ValidationError:
                    pass
            raise UserError("Model trả về dữ liệu thiếu hoặc sai cấu trúc JSON. Hãy chọn GPT khác. Yêu cầu không tự gửi lại.")
