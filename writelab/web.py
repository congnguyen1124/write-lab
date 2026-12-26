"""Loopback-only HTTP transport for the same WriteLab workspace as the Mac app."""
import json
import secrets
import threading
import webbrowser
from concurrent.futures import Future, ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import objc

from .bridge import HOME, JOBS, LINKS, UI, error_text, open_link, prepare_job
from .domain import UserError
from .service import Workspace
from .vault import Vault

TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml"}
ASSETS = {"/" + path.name: path for path in UI.iterdir()
          if path.is_file() and not path.is_symlink() and path.suffix in TYPES}
ASSETS["/"] = UI / "index.html"
MAX_BODY = 2 * 1024 * 1024


class BrowserBridge:
    """Own SQLite on one thread. Slow provider calls never block draft saves."""
    def __init__(self, folder, factory=Workspace):
        self.owner = ThreadPoolExecutor(max_workers=1, thread_name_prefix="WriteLab")
        self.workspace = self.owner.submit(factory, folder, Vault()).result()
        self.job = None

    def call(self, client, action, data):
        reply = Future()
        self.owner.submit(self.dispatch, client, action, data, reply)
        return reply.result()

    def dispatch(self, client, action, data, reply):
        with objc.autorelease_pool():
            try:
                if action == "cancel":
                    if self.job and self.job[0] == client:
                        _, cancel, pending = self.job
                        cancel.set()
                        self.job = None
                        pending.set_exception(UserError("Đã dừng chờ. Yêu cầu đã gửi vẫn có thể được tính vào mức sử dụng."))
                    reply.set_result(True)
                elif action in JOBS:
                    if self.job:
                        raise UserError("Hãy đợi yêu cầu hiện tại hoàn tất.")
                    cancel = threading.Event()
                    work, finish = prepare_job(self.workspace, action, data, webbrowser.open, cancel)
                    self.job = client, cancel, reply
                    threading.Thread(target=self.worker, args=(work, finish, cancel, reply), daemon=True).start()
                elif action in LINKS:
                    reply.set_result(open_link(self.workspace, action, webbrowser.open))
                else:
                    reply.set_result(self.workspace.action(action, data))
            except Exception as exc:
                reply.set_exception(exc)

    def worker(self, work, finish, cancel, reply):
        with objc.autorelease_pool():
            try:
                result, error = work(), None
            except Exception as exc:
                result, error = None, exc
            if not cancel.is_set():
                self.owner.submit(self.complete, reply, finish, result, error)

    def complete(self, reply, finish, result, error):
        if not self.job or self.job[2] is not reply:
            return
        self.job = None
        with objc.autorelease_pool():
            try:
                if error:
                    raise error
                reply.set_result(finish(result))
            except Exception as exc:
                reply.set_exception(exc)

    def close(self):
        def cleanup():
            if self.job:
                _, cancel, reply = self.job
                cancel.set()
                reply.set_exception(UserError("WriteLab đã dừng."))
                self.job = None
            self.workspace.router.runtime.stop()
            self.workspace.chat.http.close()
            self.workspace.store.db.close()
        self.owner.submit(cleanup).result()
        self.owner.shutdown()


class Handler(BaseHTTPRequestHandler):
    # Never log URLs, headers, prompts or essay text.
    def log_message(self, *args):
        pass

    def reply(self, code, body=b"", mime="text/plain"):
        try:
            self.send_response(code)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.send_header("Content-Security-Policy", "frame-ancestors 'none'; object-src 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        if self.headers.get("Host") != self.server.host:
            return self.reply(403)
        asset = ASSETS.get(self.path)
        if asset is None:
            return self.reply(404)
        self.reply(200, asset.read_bytes(), TYPES[asset.suffix])

    def do_POST(self):
        if (self.path != "/rpc" or self.headers.get("Host") != self.server.host
                or self.headers.get("Origin") != self.server.origin
                or not secrets.compare_digest(self.headers.get("Authorization", "").encode(),
                                              self.server.authorization)):
            return self.reply(403)
        if self.headers.get_content_type() != "application/json" or "Transfer-Encoding" in self.headers:
            return self.reply(415)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= MAX_BODY:
                return self.reply(413)
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload, list) or len(payload) != 3:
                return self.reply(400)
            client, action, data = payload
            if not isinstance(client, str) or not client or not isinstance(action, str) or not isinstance(data, dict):
                return self.reply(400)
        except (ValueError, RecursionError, TimeoutError):
            return self.reply(400)
        try:
            result = self.server.bridge.call(client, action, data)
            body = json.dumps({"result": result}, ensure_ascii=True, allow_nan=False)
        except Exception as exc:
            body = json.dumps({"error": error_text(exc)})
        self.reply(200, body.encode(), "application/json; charset=utf-8")


class LocalServer(ThreadingHTTPServer):
    def __init__(self, port=8765, folder=HOME, factory=Workspace):
        super().__init__(("127.0.0.1", port), Handler)
        self.host = "127.0.0.1:" + str(self.server_port)
        self.origin = "http://" + self.host
        # The fragment stays out of HTTP requests and referrers.
        token = secrets.token_urlsafe(32)
        self.url = self.origin + "/#" + token
        self.authorization = ("Bearer " + token).encode()
        self.bridge = BrowserBridge(folder, factory)

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(15)
        return connection, address

    def server_close(self):
        super().server_close()
        if getattr(self, "bridge", None):
            self.bridge.close()
            self.bridge = None
