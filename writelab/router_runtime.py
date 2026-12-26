"""Lifecycle of the optional, isolated 9Router server installed for this user."""
import fcntl
import os
import socket
import subprocess
import threading
import time
from pathlib import Path

from .domain import UserError

LOCAL = "http://127.0.0.1:20128/v1"
DATA_ROOT = Path.home() / "Library/Application Support/WriteLab-9Router"


class RouterRuntime:
    def __init__(self, root=DATA_ROOT):
        self.root = root
        self.server = root / "engine-0.6.5/node_modules/9router/app/custom-server.js"
        self.process = None
        self.lock = threading.Lock()
        self.lease = None
        self.shared = False

    @property
    def installed(self):
        return self.server.is_file() and (self.root / "node-path").is_file()

    @property
    def running(self):
        proc = self.process
        return proc is not None and proc.poll() is None

    def start(self):
        with self.lock:
            if not self.installed:
                raise UserError("Chưa cài 9Router riêng. Chạy scripts/install_9router.py hoặc chọn 9Router có sẵn.")
            if self.running:
                return
            self._release()
            # Only the launcher can stop the managed router. A second WriteLab
            # may use that exact listener while its owner holds the lease.
            lease = (self.root / ".router-owner").open("a+")
            try:
                fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                with lease:
                    for _ in range(70):
                        lease.seek(0)
                        pid = lease.read(20).strip()
                        if pid.isdecimal() and self._owns_listener(pid):
                            self.shared = True
                            return
                        time.sleep(.12)
                raise UserError("9Router đang khởi động ở cửa sổ khác. Hãy thử lại.")
            self.lease = lease
            try:
                lease.truncate(0)
                self._launch()
                lease.write(str(self.process.pid))
                lease.flush()
            except Exception:
                self._terminate()
                raise

    @staticmethod
    def _owns_listener(pid):
        # A different service on port 20128 must never receive a provider key.
        try:
            result = subprocess.run(
                ["/usr/sbin/lsof", "-nP", "-t", "-a", "-p", pid, "-iTCP@127.0.0.1:20128", "-sTCP:LISTEN"],
                capture_output=True, text=True, timeout=2, check=False)
            return result.returncode == 0 and result.stdout.strip() == pid
        except (OSError, subprocess.TimeoutExpired):
            return False

    def _launch(self):
        try:
            with socket.socket() as sock:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                sock.bind(("127.0.0.1", 20128))
        except OSError:
            raise UserError("Cổng 20128 đang được dùng. Nếu bạn đã chạy 9Router, chọn 9Router có sẵn và nhập địa chỉ của nó.") from None
        node = Path((self.root / "node-path").read_text().strip())
        if not node.is_absolute() or not node.is_file():
            raise UserError("Không tìm thấy Node.js. Hãy chạy lại scripts/install_9router.py.")
        for sub in ("home", "data"):
            (self.root / sub).mkdir(exist_ok=True, mode=0o700)
        # Do not pass the user's environment, OpenAI key or ChatGPT credentials.
        env = {"HOME": str(self.root / "home"), "DATA_DIR": str(self.root / "data"),
               "PATH": str(node.parent) + ":/usr/bin:/bin:/usr/sbin:/sbin",
               "NODE_ENV": "production", "NEXT_TELEMETRY_DISABLED": "1",
               "HOSTNAME": "127.0.0.1", "PORT": "20128",
               "NODE_PATH": os.pathsep.join(map(str, (self.server.parent / "node_modules",
                                                     self.server.parents[2])))}
        self.process = subprocess.Popen([str(node), str(self.server)], cwd=self.server.parent,
            env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, start_new_session=True)
        for _ in range(70):
            if not self.running:
                break
            try:
                with socket.create_connection(("127.0.0.1", 20128), timeout=0.25):
                    return
            except OSError:
                time.sleep(0.12)
        raise UserError("Không khởi động được 9Router trên Mac. Kiểm tra Node.js và cổng 20128.")

    def _release(self):
        self.shared = False
        if self.lease:
            self.lease.close()
            self.lease = None

    def _terminate(self):
        if self.running:
            self.process.terminate()
            try:
                self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=2)
        self.process = None
        self._release()

    def stop(self):
        with self.lock:
            self._terminate()
