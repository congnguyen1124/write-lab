"""Native macOS window, local WebKit view and a small allowlisted JSON bridge."""
import fcntl
import json
import os
import threading
from pathlib import Path

import AppKit as A
import objc
import WebKit as W
from Foundation import NSObject, NSURL
from PyObjCTools import AppHelper

from .bridge import HOME, JOBS, LINKS, UI, error_text, open_link, prepare_job
from .domain import UserError
from .service import Workspace
from .vault import Vault


def menu(app, delegate):
    strings = delegate.workspace.strings()
    main = A.NSMenu.new()
    groups = [
        ("WriteLab", [
            (strings["menuSettings"], "preferences:", ","),
            None, (strings["menuHide"], "hide:", "h"),
            (strings["menuQuit"], "terminate:", "q"),
        ]),
        (strings["menuEssay"], [(strings["menuCreate"], "createExam:", "n"), (strings["saveEssay"], "saveDraft:", "s"),
                     (strings["history"], "showHistory:", "y"), None, (strings["menuClose"], "performClose:", "w")]),
        (strings["menuEdit"], [(strings["menuUndo"], "undo:", "z"), (strings["menuRedo"], "redo:", "Z"), None,
                       (strings["menuCut"], "cut:", "x"), (strings["copy"], "copy:", "c"),
                       (strings["menuPaste"], "paste:", "v"), (strings["menuAll"], "selectAll:", "a"), None,
                       (strings["menuFind"], "findPage:", "f"), (strings["menuNext"], "findNext:", "g"),
                       (strings["menuPrev"], "findPrevious:", "G")]),
        (strings["menuWindow"], [(strings["menuMin"], "performMiniaturize:", "m"), (strings["menuZoom"], "performZoom:", "")]),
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
            if selector in ("preferences:", "createExam:", "saveDraft:", "showHistory:", "findPage:", "findNext:", "findPrevious:"):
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
        self.apply_display()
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

    @objc.python_method
    def apply_display(self):
        menu(A.NSApp, self)
        name = {"dark": A.NSAppearanceNameDarkAqua, "light": A.NSAppearanceNameAqua}.get(
            self.workspace.appearance()["theme"])
        A.NSApp.setAppearance_(A.NSAppearance.appearanceNamed_(name) if name else None)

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
            if action in JOBS:
                if self.job is not None:
                    raise UserError("Hãy đợi yêu cầu hiện tại hoàn tất.")
                self.login_cancel = threading.Event() if action == "login" else None
                self.run_job(ident, *prepare_job(self.workspace, action, data, self.open_authorization, self.login_cancel))
            elif action == "cancel":
                if self.job is not None:
                    if self.login_cancel is not None:
                        self.login_cancel.set()
                    else:
                        self.send(self.job, error="Đã dừng chờ. Yêu cầu đã gửi vẫn có thể được tính vào mức sử dụng.")
                        self.job = None
                self.send(ident, True)
            elif action in LINKS:
                self.send(ident, open_link(self.workspace, action, self.open_authorization))
            elif action == "copy":
                board = A.NSPasteboard.generalPasteboard()
                board.clearContents()
                self.send(ident, board.setString_forType_(data["text"], A.NSPasteboardTypeString))
            elif action == "quitAnswer":
                self.closing = False
                A.NSApp.replyToApplicationShouldTerminate_(bool(data["ok"]))
            else:
                result = self.workspace.action(action, data)
                if action == "appearance":
                    self.apply_display()
                self.send(ident, result)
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

    def findPage_(self, sender):
        self.shortcut("find")

    def findNext_(self, sender):
        self.shortcut("findNext")

    def findPrevious_(self, sender):
        self.shortcut("findPrevious")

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
    app.setDelegate_(delegate)
    try:
        AppHelper.runEventLoop()
    finally:
        window_lock.close()
