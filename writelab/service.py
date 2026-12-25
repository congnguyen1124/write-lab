"""Application actions. Only network operations run off the Cocoa main thread."""
import hashlib
import secrets

from .ai import PlanTutor, Tutor
from .domain import INSTRUCTIONS, MODELS, ROOT, SECTIONS, Exam, UserError, preferences, words
from .plan import ChatGPT
from .router_settings import RouterSettings
from .storage import Store


class Workspace:
    def __init__(self, folder, vault, tutor_class=Tutor):
        self.store = Store(folder)
        self.router = RouterSettings(self.store)
        self.chat = ChatGPT(folder)
        self.vault = vault
        self.tutor_class = tutor_class
        self.template_path = folder / "exam_generation.md"
        self.default_path = ROOT / "prompts/exam_generation.md"
        self.files = {"exam": (self.template_path, self.default_path),
                      "teacher": (folder / "teacher_profile.md", ROOT / "prompts/teacher_profile.md")}
        legacy_templates = {
            "exam": ("tao_de.md", {
                "fde9b6c4e48e2b122e922f2a5ca5500ac28a485695e1cc24fbe139c8baef5bb0",
            }),
            "teacher": ("giao_vien.md", {
                "a48dd67d9cbfd54f23de4838b768dbd249329a1ade98943c060c65a8ed836bec",
                "2f4eac97f6d642fe99ee5264791e1a18a2ef8ad21fb7742deebb9665fa5838dd",
            }),
        }
        for kind, (path, default) in self.files.items():
            if path.exists():
                continue
            old_name, stock_digests = legacy_templates[kind]
            legacy_path = folder / old_name
            content = default.read_bytes()
            if legacy_path.is_file():
                legacy_content = legacy_path.read_bytes()
                if hashlib.sha256(legacy_content).hexdigest() not in stock_digests:
                    content = legacy_content
            path.write_bytes(content)

    def template(self, kind="exam"):
        path, default = self.files[kind]
        return (path if path.exists() else default).read_text(encoding="utf-8")

    def settings(self):
        config = self.store.config()
        source = self.vault.status()
        provider = self.store.pref("provider", "chatgpt")
        active = self.store.pref("profile", "")
        profiles = self.chat.profiles()
        for profile in profiles:
            allowed = [m["id"] for m in profile["models"]]
            saved = self.store.pref("model." + profile["id"])
            profile["selected"] = saved if saved in allowed else next(iter(allowed), "")
        account = next((p for p in profiles if p["id"] == active), None)
        model = config["model"]
        ready = bool(source)
        router = self.router.settings()
        if provider == "chatgpt":
            model = account["selected"] if account else ""
            ready = bool(account and account["connected"] and account["plan"] and model)
        elif provider == "9router":
            model, ready = router["model"], router["ready"]
        return {"target": config["target"], "model": model, "apiModel": config["model"],
                "models": MODELS, "keySource": source, "provider": provider, "ready": ready,
                "profile": active, "profiles": profiles, "router": router}

    def router_job(self, action, data):
        if action == "routerStart":
            return self.router.runtime.start, lambda _: True
        if action == "routerStop":
            return self.router.runtime.stop, lambda _: True
        if action == "routerModels":
            client = self.router.client({**data, "model": ""})
            return client.models, lambda models: models
        if action == "routerProbe":
            return self.router.client(data).probe, lambda ok: ok
        raise UserError("Thao tác 9Router không hợp lệ.")

    def connection(self, action, data, browser, cancelled):
        key = data.get("id", "")

        def run():
            if action == "login":
                return self.chat.login(key, browser, cancelled)
            if action == "logout":
                return self.chat.logout(key)
            return self.chat.catalog(key)

        def finish(result):
            selected, warning = result
            if action == "login":
                self.store.set_pref("profile", selected)
                self.store.set_pref("provider", "chatgpt")
            config = self.settings()
            welcome = (action == "login" and config["ready"] and not self.store.pref("welcomed", False))
            if welcome:
                self.store.set_pref("welcomed", True)
            return {"settings": config, "warning": warning, "welcome": welcome}
        return run, finish

    def action(self, action, data):
        if action == "init":
            return {"settings": self.settings(), "item": self.store.load(),
                    "sections": SECTIONS, "instructions": INSTRUCTIONS}
        if action == "getSettings":
            return self.settings()
        if action == "clearRouterKey":
            self.router.clear()
            return self.settings()
        if action == "settings":
            if data.get("targetOnly"):
                prefs = preferences(self.store.config()["model"], data["target"])
                self.store.set_pref("settings", prefs)
                return self.settings()
            provider = data.get("provider", "api")
            if provider == "chatgpt":
                key = data["profile"]
                account = self.chat.load(key)
                if not account.get("access_token") or not account["plan"]:
                    raise UserError("Vui lòng kết nối và cấp quyền sử dụng gói ChatGPT.")
                allowed = [m["id"] for m in account.get("models", [])]
                preferences(data["model"], data["target"], allowed)
                prefs = preferences(self.store.config()["model"], data["target"])
                self.store.set_pref("profile", key)
                self.store.set_pref("model." + key, data["model"])
            elif provider == "9router":
                prefs = preferences(self.store.config()["model"], data["target"])
                self.router.save(data)
            elif provider == "api":
                prefs = preferences(data["model"], data["target"])
                if data.get("key"):
                    self.vault.set(data["key"], data["persist"])
            else:
                raise UserError("Nguồn sử dụng GPT không hợp lệ.")
            self.store.set_pref("provider", provider)
            self.store.set_pref("settings", prefs)
            return self.settings()
        if action == "clearKey":
            self.vault.clear()
            return self.settings()
        if action == "template":
            kind = data.get("kind", "exam")
            path, default = self.files[kind]
            return {"text": self.template(kind), "default": default.read_text(encoding="utf-8"),
                    "path": str(path)}
        if action == "writeTemplate":
            path, _ = self.files[data.get("kind", "exam")]
            content = data["text"].strip()
            if not 1 <= len(content) <= 12000:
                raise UserError("Hướng dẫn cần từ 1 đến 12.000 ký tự.")
            tmp = path.with_suffix(".tmp")
            tmp.write_text(content + "\n", encoding="utf-8")
            tmp.replace(path)
            return True
        if action == "timer":
            return self.store.timer(data["id"], data["mode"])
        if action == "retake":
            original = self.store.load(data["id"])
            if not original["timer"] or not original["timer"]["submitted"]:
                raise UserError("Hãy kết thúc lượt thi hiện tại trước khi làm lại đề.")
            hints = {task: entry.get("original", entry) for task, entry in original["hints"].items()}
            return self.store.create(Exam.model_validate(original["exam"]), original["source"],
                                     original["topic"], hints)
        if action == "save":
            return self.store.save(**data)
        if action == "markNote":
            return self.store.mark_note(**data)
        if action == "load":
            return self.store.load(data["id"])
        if action == "history":
            return self.store.history(data["query"])
        if action == "demo":
            from .demo import example
            return example()
        raise UserError("Thao tác không được hỗ trợ.")

    def prepare(self, action, data):
        prefs = self.settings()
        model, target = prefs["model"], prefs["target"]
        if prefs["provider"] == "chatgpt":
            if not prefs["ready"]:
                raise UserError("Hãy đăng nhập ChatGPT và chọn model trong Cài đặt.")
            def tutor():
                return PlanTutor(self.chat, prefs["profile"], model)
        elif prefs["provider"] == "9router":
            client = self.router.client(prefs["router"])
            def tutor():
                return client
        elif prefs["provider"] == "api":
            key = self.vault.read()
            if not key:
                raise UserError("Bạn cần thêm API key trong Cài đặt.")
            def tutor():
                return self.tutor_class(key, model)
        else:
            raise UserError("Hãy chọn nguồn GPT trong Cài đặt.")
        teacher = self.template("teacher")
        if not 1 <= len(teacher.strip()) <= 12000:
            raise UserError("Hãy kiểm tra độ dài hồ sơ giáo viên trong Cài đặt.")
        if action == "generate":
            topic = data["topic"].strip()
            template = self.template()
            kind = data["kind"]
            if kind == "random":
                kind = secrets.choice(["line", "bar", "table"])
            if kind not in ("line", "bar", "table") or len(topic) > 800 or not 1 <= len(template.strip()) <= 12000:
                raise UserError("Kiểm tra chủ đề, dạng biểu đồ và độ dài tệp tạo đề.")
            recent = [x["title"] for x in self.store.history()[:8]]

            def generate():
                bundle = tutor().generate(template, topic, kind, recent, target, teacher)
                if bundle.exam.chart.kind != kind:
                    raise UserError("GPT trả về sai dạng biểu đồ đã chọn. Hãy thử tạo lại.")
                return bundle

            return generate, lambda bundle: self.store.create(
                bundle.exam, model, topic, bundle.entries(model, target))
        if action in ("grade", "hints"):
            item = self.store.load(data["id"])
            task = data["task"]
            if task not in SECTIONS:
                raise UserError("Hãy chọn Task 1 hoặc Task 2.")
            exam = Exam.model_validate(item["exam"])
            if action == "hints":
                question = data.get("question", "").strip()
                if len(question) > 500:
                    raise UserError("Câu hỏi gợi ý dài tối đa 500 ký tự.")

                def hints():
                    return tutor().hints(exam, task, question, target, teacher)

                return hints, lambda result: self.store.save_hints(
                    item["id"], task, result, question, model, target)

            source = item["answers"]
            if data.get("submitted"):
                if not item["timer"] or not item["timer"]["snapshot"]:
                    raise UserError("Bài thi chưa kết thúc.")
                source = item["timer"]["snapshot"]
            answers = source[task]
            if not words(answers):
                raise UserError("Hãy viết bài trước khi chấm.")
            if sum(map(len, answers)) > 30000:
                raise UserError("Bài viết quá dài. Hãy rút gọn xuống dưới 30.000 ký tự.")
            def grade():
                return tutor().grade(exam, task, answers, target, teacher)

            return grade, lambda result: self.store.add_grade(item["id"], task, answers, result, target, model)
        raise UserError("Không hỗ trợ tác vụ này.")
