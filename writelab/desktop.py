"""Native macOS window, local WebKit view and a small allowlisted JSON bridge."""
import fcntl
import json
import os
import sqlite3
import threading
from pathlib import Path

import AppKit as A
import objc
import WebKit as W
from Foundation import NSObject, NSURL
from PyObjCTools import AppHelper

from .domain import ROOT, UserError
from .router_runtime import LOCAL
from .service import Workspace
from .vault import Vault

UI = ROOT / "ui"
HOME = Path.home() / "Library/Application Support/WriteLab"


def error_text(exc):
    if isinstance(exc, UserError):
        return str(exc)
    if isinstance(exc, (OSError, sqlite3.Error, UnicodeError)):
        return "Không đọc hoặc ghi được dữ liệu. Kiểm tra thư mục WriteLab và dung lượng máy."
    return f"Không hoàn thành được thao tác ({type(exc).__name__}). Hãy thử lại."


def menu(app, delegate):
    main = A.NSMenu.new()
    groups = [
        ("WriteLab", [
            ("Cài đặt…", "preferences:", ","),
            None, ("Ẩn WriteLab", "hide:", "h"),
            ("Thoát WriteLab", "terminate:", "q"),
        ]),
        ("Bài viết", [("Tạo đề mới…", "createExam:", "n"), ("Lưu bài", "saveDraft:", "s"),
                     ("Lịch sử", "showHistory:", "y"), None, ("Đóng cửa sổ", "performClose:", "w")]),
        ("Chỉnh sửa", [("Hoàn tác", "undo:", "z"), ("Làm lại", "redo:", "Z"), None,
                       ("Cắt", "cut:", "x"), ("Sao chép", "copy:", "c"),
                       ("Dán", "paste:", "v"), ("Chọn tất cả", "selectAll:", "a")]),
        ("Cửa sổ", [("Thu nhỏ", "performMiniaturize:", "m"), ("Thu phóng", "performZoom:", "")]),
    ]
    for title, entries in groups:
        group = main.addItemWithTitle_action_keyEquivalent_(title, None, "")
        sub = A.NSMenu.alloc().initWithTitle_(title)
        group.setSubmenu_(sub)
        for entry in entries:
            if entry is None:
                sub.addItem_(A.NSMenuItem.separatorItem())
                continue
            name, selector, key = entry
            item = sub.addItemWithTitle_action_keyEquivalent_(name, selector, key)
            if selector in ("preferences:", "createExam:", "saveDraft:", "showHistory:"):
                item.setTarget_(delegate)
    app.setMainMenu_(main)


class Desktop(NSObject):
    workspace = None
    closing = False
    job = None
    login_cancel = None
    ready = False

    def applicationDidFinishLaunching_(self, notification):
        self.workspace = Workspace(getattr(self, "folder", HOME), Vault())
        screen = A.NSScreen.mainScreen().visibleFrame().size
        size = min(1440, screen.width - 36), min(930, screen.height - 60)
        style = (A.NSWindowStyleMaskTitled | A.NSWindowStyleMaskClosable |
                 A.NSWindowStyleMaskMiniaturizable | A.NSWindowStyleMaskResizable)
        self.window = A.NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            ((0, 0), size), style, A.NSBackingStoreBuffered, False)
        self.window.setTitle_("WriteLab — IELTS Academic")
        self.window.setMinSize_((860, 600))
        self.window.setReleasedWhenClosed_(False)
        self.window.setDelegate_(self)
        self.window.center()
        config = W.WKWebViewConfiguration.new()
        if hasattr(config, "setAllowsInlinePredictions_"):
            config.setAllowsInlinePredictions_(False)
        config.setWebsiteDataStore_(W.WKWebsiteDataStore.nonPersistentDataStore())
        config.userContentController().addScriptMessageHandler_name_(self, "writing")
        self.web = W.WKWebView.alloc().initWithFrame_configuration_(self.window.contentView().bounds(), config)
        self.web.setNavigationDelegate_(self)
        self.window.setContentView_(self.web)
        self.web.loadFileURL_allowingReadAccessToURL_(
            NSURL.fileURLWithPath_(str(UI / "index.html")), NSURL.fileURLWithPath_(str(UI)))
        if not getattr(self, "background_test", False):
            self.window.makeKeyAndOrderFront_(None)
            A.NSApp.activateIgnoringOtherApps_(True)

    def webView_decidePolicyForNavigationAction_decisionHandler_(self, view, action, callback):
        url = action.request().URL()
        allowed = url and url.isFileURL() and Path(url.path()).resolve() == (UI / "index.html").resolve()
        callback(W.WKNavigationActionPolicyAllow if allowed else W.WKNavigationActionPolicyCancel)

    def webView_didFinishNavigation_(self, view, navigation):
        self.ready = True

    @objc.python_method
    def send(self, ident, value=None, error=None):
        args = json.dumps([ident, value, error], ensure_ascii=True, allow_nan=False)
        self.web.evaluateJavaScript_completionHandler_("window.receive(..."+args+")", None)

    @objc.python_method
    def open_authorization(self, url):
        return A.NSWorkspace.sharedWorkspace().openURL_(NSURL.URLWithString_(url))

    @objc.python_method
    def run_job(self, ident, work, finish):
        def done(result, error):
            if self.job != ident:
                return
            self.job = None
            self.login_cancel = None
            try:
                if error:
                    self.send(ident, error=error)
                else:
                    self.send(ident, finish(result))
            except Exception as exc:
                self.send(ident, error=error_text(exc))

        def worker():
            with objc.autorelease_pool():
                try:
                    result = work()
                except Exception as exc:
                    AppHelper.callAfter(done, None, error_text(exc))
                else:
                    AppHelper.callAfter(done, result, None)

        self.job = ident
        threading.Thread(target=worker, daemon=True).start()

    def userContentController_didReceiveScriptMessage_(self, controller, message):
        if not message.frameInfo().isMainFrame():
            return
        ident = None
        try:
            ident, action, data = json.loads(message.body())
            if action in ("generate", "grade", "hints", "login", "logout", "refreshModels",
                          "routerModels", "routerProbe", "routerStart", "routerStop"):
                if self.job is not None:
                    raise UserError("Hãy đợi yêu cầu hiện tại hoàn tất.")
                if action.startswith("router"):
                    self.run_job(ident, *self.workspace.router_job(action, data))
                elif action in ("login", "logout", "refreshModels"):
                    cancel = threading.Event()
                    self.login_cancel = cancel if action == "login" else None
                    self.run_job(ident, *self.workspace.connection(action, data, self.open_authorization, cancel))
                else:
                    self.run_job(ident, *self.workspace.prepare(action, data))
            elif action == "cancel":
                if self.job is not None:
                    if self.login_cancel is not None:
                        self.login_cancel.set()
                    else:
                        self.send(self.job, error="Đã dừng chờ. Yêu cầu đã gửi vẫn có thể được tính vào mức sử dụng.")
                        self.job = None
                self.send(ident, True)
            elif action == "routerDashboard":
                if not self.workspace.router.runtime.running:
                    raise UserError("Hãy bật 9Router trên Mac trước.")
                url = NSURL.URLWithString_(LOCAL.removesuffix("/v1") + "/dashboard")
                self.send(ident, A.NSWorkspace.sharedWorkspace().openURL_(url))
            elif action in ("keyPage", "usagePage"):
                url = NSURL.URLWithString_("https://platform.openai.com/api-keys" if action == "keyPage"
                                           else "https://chatgpt.com/settings/usage")
                self.send(ident, A.NSWorkspace.sharedWorkspace().openURL_(url))
            elif action == "copy":
                board = A.NSPasteboard.generalPasteboard()
                board.clearContents()
                self.send(ident, board.setString_forType_(data["text"], A.NSPasteboardTypeString))
            elif action == "quitAnswer":
                self.closing = False
                A.NSApp.replyToApplicationShouldTerminate_(bool(data["ok"]))
            else:
                self.send(ident, self.workspace.action(action, data))
        except Exception as exc:
            self.send(ident, error=error_text(exc))

    def windowShouldClose_(self, sender):
        A.NSApp.terminate_(None)
        return False

    def applicationWillTerminate_(self, notification):
        self.workspace.router.runtime.stop()

    def applicationShouldTerminate_(self, sender):
        if not self.ready:
            return A.NSTerminateNow
        if not self.closing:
            self.closing = True
            def evaluated(value, error):
                if error and self.closing:
                    self.closing = False
                    A.NSApp.replyToApplicationShouldTerminate_(True)
            self.web.evaluateJavaScript_completionHandler_("window.beforeQuit();void 0", evaluated)
        return A.NSTerminateLater

    @objc.python_method
    def shortcut(self, name):
        self.web.evaluateJavaScript_completionHandler_(f"window.shortcut('{name}')", None)

    def preferences_(self, sender):
        self.shortcut("settings")

    def createExam_(self, sender):
        self.shortcut("new")

    def saveDraft_(self, sender):
        self.shortcut("save")

    def showHistory_(self, sender):
        self.shortcut("history")


def claim_window(folder):
    """The development build and installed app share the same drafts and local router."""
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    lock = (folder / ".writelab-window").open("a+")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        lock.seek(0)
        pid = lock.read(20).strip()
        lock.close()
        if pid.isdecimal():
            owner = A.NSRunningApplication.runningApplicationWithProcessIdentifier_(int(pid))
            if owner:
                owner.unhide()
                owner.activateWithOptions_(A.NSApplicationActivateIgnoringOtherApps)
        return None
    lock.seek(0)
    lock.truncate()
    lock.write(str(os.getpid()))
    lock.flush()
    return lock


def run(delegate_class=Desktop, folder=None):
    os.umask(0o077)
    window_lock = claim_window(folder or HOME)
    if window_lock is None:
        return
    app = A.NSApplication.sharedApplication()
    app.setActivationPolicy_(A.NSApplicationActivationPolicyAccessory if getattr(delegate_class, "background_test", False)
                             else A.NSApplicationActivationPolicyRegular)
    delegate = delegate_class.alloc().init()
    if folder:
        delegate.folder = folder
    menu(app, delegate)
    app.setDelegate_(delegate)
    try:
        AppHelper.runEventLoop()
    finally:
        window_lock.close()
