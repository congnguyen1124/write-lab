"""Public-client OpenID Connect for the locally installed WriteLab app."""
import base64
import hashlib
import secrets
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode, urlsplit

import jwt

from .domain import UserError

ISSUER = "https://auth.openai.com"
AUTH = ISSUER + "/api/accounts/authorize"
TOKEN = ISSUER + "/api/accounts/oauth/token"
JWKS = ISSUER + "/.well-known/jwks.json"
DISCOVERY = ISSUER + "/.well-known/openid-configuration"
RESOURCE = "https://api.openai.com/v1"
DYNAMIC = "dynamic_agent_client"
PLAN = "chatgpt.tokens.use.direct"
SCOPES = "openid profile email offline_access resource.invoke " + PLAN
PATH = "/auth/callback"


def authenticate(http, host, account, open_browser, cancelled, timeout=300):
    """Bind only the loopback interface. Ignore unrelated callbacks and never log URLs."""
    state, nonce, verifier = (secrets.token_urlsafe(48) for _ in range(3))
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    received = {}
    # macOS monotonic time can stop when the laptop sleeps. Keep a wall deadline too.
    monotonic_end = time.monotonic() + timeout
    wall_end = time.time() + timeout

    def expired():
        return time.monotonic() >= monotonic_end or time.time() >= wall_end

    class Callback(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def setup(self):
            self.request.settimeout(1)
            super().setup()

        def do_GET(self):
            parsed = urlsplit(self.path)
            if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}" or parsed.path != PATH:
                self.send_error(404)
                return
            try:
                params = parse_qs(parsed.query, max_num_fields=20)
                ok = all(len(x) == 1 for x in params.values()) and secrets.compare_digest(
                    params.get("state", [""])[0].encode(), state.encode())
            except ValueError:
                ok = False
            if not ok or expired() or cancelled.is_set():
                self.send_error(400)
                return
            received.update({k: v[0] for k, v in params.items()})
            title = "Đã nhận phản hồi từ OpenAI" if "code" in received else "Chưa kết nối ChatGPT"
            body = f"""<!doctype html><html lang="vi"><meta charset="utf-8">
            <title>WriteLab</title><style>body{{background:#f3f7f8;color:#15364a;font:17px -apple-system,sans-serif}}
            main{{background:white;margin:16vh auto;padding:42px;max-width:520px;border-radius:22px}}
            b{{color:#087e75}}h1{{font-size:26px}}</style>
            <main><b>WriteLab</b><h1>{title}</h1><p>Bạn có thể đóng thẻ này và quay lại WriteLab
            để xem kết quả kết nối.</p></main><script>history.replaceState(null,'','/done')</script></html>""".encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)

    with HTTPServer(("127.0.0.1", 0), Callback) as server:
        server.timeout = 0.25
        redirect = f"http://127.0.0.1:{server.server_port}{PATH}"
        fields = dict(client_id=account["client_id"] if account else DYNAMIC,
                      ext_agent_host_id=host, response_type="code", redirect_uri=redirect,
                      scope=SCOPES, resource=RESOURCE, state=state, nonce=nonce,
                      code_challenge_method="S256", code_challenge=challenge)
        if not account:
            fields["agent_name_hint"] = "WriteLab"
        else:
            if account.get("email"):
                fields["login_hint"] = account["email"]
            if account.get("id_token"):
                fields["id_token_hint"] = account["id_token"]
            if not account.get("plan"):
                fields["prompt"] = "consent"
        if not open_browser(AUTH + "?" + urlencode(fields)):
            raise UserError("Không mở được trình duyệt mặc định. Hãy kiểm tra cài đặt macOS.")
        while not received:
            if cancelled.is_set():
                raise UserError("Đã hủy đăng nhập.")
            if expired():
                raise UserError("Đã hết 5 phút chờ. Hãy đăng nhập lại từ WriteLab.")
            server.handle_request()

    if "error" in received:
        if received["error"] == "access_denied":
            raise UserError("Bạn chưa cấp quyền. Có thể kết nối lại bất cứ lúc nào trong Cài đặt.")
        raise UserError("OpenAI chưa cho phép đăng nhập. Kiểm tra tài khoản và thử lại.")
    issued = received.get("client_id", account["client_id"] if account else "")
    if not issued or issued == DYNAMIC or not received.get("code") or (account and issued != account["client_id"]):
        raise UserError("Phản hồi đăng nhập không khớp với lần kết nối này. Hãy thử lại.")
    if cancelled.is_set():
        raise UserError("Đã hủy đăng nhập.")
    response = http.post(TOKEN, data=dict(grant_type="authorization_code", client_id=issued,
                         code=received["code"], code_verifier=verifier, redirect_uri=redirect, resource=RESOURCE))
    if response.status_code != 200:
        raise UserError("Không đổi được mã đăng nhập. Hãy đóng trang cũ rồi kết nối lại từ WriteLab.")
    tokens = response.json()
    identity = validate_identity(http, tokens.get("id_token"), issued, nonce)
    if account and identity["sub"] != account["subject"]:
        raise UserError("Tài khoản vừa đăng nhập khác với tài khoản đã chọn. Hãy chọn Thêm tài khoản.")
    return issued, identity, tokens


def validate_identity(http, token, issued, nonce):
    try:
        if not isinstance(token, str):
            raise ValueError()
        kid = jwt.get_unverified_header(token).get("kid")
        keys = http.get(JWKS).raise_for_status().json()["keys"]
        key = next(j for j in keys if kid and j["kid"] == kid and j["kty"] == "RSA"
                   and j.get("use", "sig") == "sig" and j.get("alg", "RS256") == "RS256")
        claims = jwt.decode(token, jwt.PyJWK.from_dict(key, algorithm="RS256").key,
                            algorithms=["RS256"], audience=issued, issuer=ISSUER,
                            options={"require": ["sub", "exp", "nonce", "iss", "aud"]})
        if not secrets.compare_digest(claims["nonce"], nonce) or claims.get("azp", issued) != issued:
            raise ValueError()
        return claims
    except (jwt.PyJWTError, KeyError, TypeError, ValueError, StopIteration):
        raise UserError("Không xác thực được danh tính từ OpenAI. Hãy kiểm tra giờ trên Mac rồi đăng nhập lại.") from None
