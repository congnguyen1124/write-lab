"""Personal API key. The UI receives only the source, never the stored secret."""
import os

import Security as sec
from Foundation import NSData

from .domain import UserError


class Vault:
    def __init__(self, service="local.writelab.ielts.openai", account="OpenAI API", *, router=False):
        self.session = ""
        self.router = router
        self.query = {
            sec.kSecClass: sec.kSecClassGenericPassword,
            sec.kSecAttrService: service,
            sec.kSecAttrAccount: account,
        }

    def status(self):
        if self.session:
            return "session"
        if not self.router and os.environ.get("OPENAI_API_KEY", "").strip():
            return "environment"
        code, _ = sec.SecItemCopyMatching({**self.query, sec.kSecReturnAttributes: True}, None)
        return "keychain" if code == sec.errSecSuccess else ""

    def read(self):
        key = self.session or ("" if self.router else os.environ.get("OPENAI_API_KEY", "").strip())
        if key:
            return key
        code, value = sec.SecItemCopyMatching({**self.query, sec.kSecReturnData: True}, None)
        if code == sec.errSecItemNotFound:
            return ""
        if code:
            raise UserError("Không đọc được Keychain. Mở khóa máy hoặc dùng key tạm thời trong Cài đặt.")
        return bytes(value).decode()

    def set(self, key, persist):
        key = key.strip()
        if not key.isascii() or len(key) < (1 if self.router else 12) or len(key) > 1024 or any(c.isspace() for c in key):
            raise UserError("Hãy kiểm tra lại API key. Key không được chứa khoảng trắng.")
        if not persist:
            self.session = key
            return
        raw = key.encode()
        data = {sec.kSecValueData: NSData.dataWithBytes_length_(raw, len(raw))}
        code, _ = sec.SecItemAdd({**self.query, **data}, None)
        if code == sec.errSecDuplicateItem:
            code = sec.SecItemUpdate(self.query, data)
        if code:
            raise UserError("Không lưu được vào Keychain. Bỏ chọn lưu key để dùng trong phiên này.")
        self.session = ""

    def clear(self):
        if self.session:
            self.session = ""
            return
        code = sec.SecItemDelete(self.query)
        if code not in (sec.errSecSuccess, sec.errSecItemNotFound):
            raise UserError("Không xóa được key trong Keychain.")
