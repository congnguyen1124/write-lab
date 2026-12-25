"""Scope a 9Router key to a single API address, separate from the OpenAI key."""
from .domain import UserError
from .router import RouterTutor, endpoint, is_gpt, router_key
from .router_runtime import LOCAL, RouterRuntime
from .vault import Vault


class RouterSettings:
    def __init__(self, store):
        self.store = store
        self.runtime = RouterRuntime()
        self.vaults = {}
        self.transport = None

    def _vault(self, scope):
        if scope not in self.vaults:
            self.vaults[scope] = Vault("local.writelab.ielts.9router", scope, router=True)
        return self.vaults[scope]

    def settings(self):
        config = self.store.pref("router", {"base": LOCAL, "local": self.runtime.installed,
                                            "model": "", "models": [], "keyMode": ""})
        mode = config["keyMode"]
        present = not mode or self._vault(self.scope(config)).status() == mode
        return {**config, "installed": self.runtime.installed, "running": self.runtime.running,
                "hasKey": bool(mode and present),
                "ready": bool(present and is_gpt(config["model"]) and (not config["local"] or self.runtime.installed))}

    @staticmethod
    def scope(config):
        return ("WriteLab " if config["local"] else "Server ") + endpoint(config["base"])

    def fields(self, values):
        base = endpoint(values["base"])
        local = values["local"] is True
        if local and (not self.runtime.installed or base != LOCAL):
            raise UserError("Kiểm tra cài đặt 9Router trên Mac.")
        model = values.get("model", "").strip()
        if model and not is_gpt(model):
            raise UserError("Nhập mã model GPT đầy đủ, gồm cả tiền tố của nhà cung cấp nếu có.")
        config = {"base": base, "local": local, "model": model, "keyMode": ""}
        previous = self.store.pref("router")
        if previous and self.scope(config) == self.scope(previous):
            config["keyMode"] = previous["keyMode"]
        return config

    def client(self, values):
        config = self.fields(values)
        key = router_key(values.get("key", ""))
        if not key and config["keyMode"]:
            vault = self._vault(self.scope(config))
            if vault.status() != config["keyMode"] or not (key := vault.read()):
                raise UserError("Hãy nhập lại key của 9Router trong Cài đặt.")
        return RouterTutor(config["base"], key, config["model"], transport=self.transport,
                           runtime=self.runtime if config["local"] else None)

    def save(self, values):
        config = self.fields(values)
        if not config["model"]:
            raise UserError("Hãy chọn hoặc nhập một model GPT.")
        key = router_key(values.get("key", ""))
        vault = self._vault(self.scope(config))
        if key:
            persist = bool(values.get("persist"))
            vault.set(key, persist)
            config["keyMode"] = "keychain" if persist else "session"
        elif config["keyMode"] and config["keyMode"] != vault.status():
            raise UserError("Hãy nhập lại key của 9Router hoặc gỡ key đã lưu.")
        config["models"] = list(dict.fromkeys(x for x in values.get("models", []) if is_gpt(x)))[:500]
        self.store.set_pref("router", config)

    def clear(self):
        config = self.store.pref("router")
        if config and config["keyMode"]:
            vault = self._vault(self.scope(config))
            if config["keyMode"] == vault.status():
                vault.clear()
            config["keyMode"] = ""
            self.store.set_pref("router", config)

