"""Shared local UI resources and actions for the macOS and browser transports."""
import sqlite3
from pathlib import Path

from .domain import ROOT, UserError
from .router_runtime import LOCAL

UI = ROOT / "ui"
HOME = Path.home() / "Library/Application Support/WriteLab"
JOBS = {"generate", "grade", "hints", "login", "logout", "refreshModels",
        "routerModels", "routerProbe", "routerStart", "routerStop"}
LINKS = {"keyPage": "https://platform.openai.com/api-keys", "usagePage": "https://chatgpt.com/settings/usage",
         "routerDashboard": LOCAL.removesuffix("/v1") + "/dashboard"}


def error_text(exc):
    if isinstance(exc, UserError):
        return str(exc)
    if isinstance(exc, (OSError, sqlite3.Error, UnicodeError)):
        return "Không đọc hoặc ghi được dữ liệu. Kiểm tra thư mục WriteLab và dung lượng máy."
    return f"Không hoàn thành được thao tác ({type(exc).__name__}). Hãy thử lại."


def prepare_job(workspace, action, data, browser, cancel):
    if action.startswith("router"):
        return workspace.router_job(action, data)
    if action in ("login", "logout", "refreshModels"):
        return workspace.connection(action, data, browser, cancel)
    return workspace.prepare(action, data)


def open_link(workspace, action, browser):
    runtime = workspace.router.runtime
    if action == "routerDashboard" and not (runtime.running or runtime.shared):
        raise UserError("Hãy bật 9Router trên Mac trước.")
    return bool(browser(LINKS[action]))
