"""Install a verified build in ~/Applications without interrupting a running exam."""
import os
import re
import select
import subprocess
import tempfile
from contextlib import closing
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
DEST = Path.home() / "Applications/WriteLab.app"
TEACHER = Path.home() / "Library/Application Support/WriteLab/teacher_profile.md"
DEFAULT = Path("Contents/Resources/prompts/teacher_profile.md")
PROGRAM = Path("Contents/MacOS/WriteLab")


def running_pid(app):
    result = subprocess.run(["/usr/bin/pgrep", "-fx", re.escape(str(app / PROGRAM))],
                            capture_output=True, text=True)
    if result.returncode == 1:
        return None
    result.check_returncode()
    return int(result.stdout.splitlines()[0])


def wait_for_exit(pid):
    event = select.kevent(pid, filter=select.KQ_FILTER_PROC, fflags=select.KQ_NOTE_EXIT,
                          flags=select.KQ_EV_ADD | select.KQ_EV_ONESHOT)
    with closing(select.kqueue()) as queue:
        try:
            queue.control([event], 1, None)
        except ProcessLookupError:
            pass  # Closed between checking the process list and registering the event.


def install(source, app, teacher, backup_root):
    app.parent.mkdir(parents=True, exist_ok=True)
    backup_root.mkdir(parents=True, exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix="backup-", dir=backup_root))
    staged = backup / "WriteLab.app"
    previous = backup / "previous.bundle"
    if app.parent.stat().st_dev != backup.stat().st_dev:
        raise RuntimeError("Hãy đặt thư mục dự án trên cùng ổ đĩa với Applications.")
    initial = app.stat().st_ino if app.exists() else None
    subprocess.run(["/usr/bin/ditto", source, staged], check=True)
    subprocess.run(["/usr/bin/codesign", "--verify", "--deep", "--strict", staged], check=True)
    subprocess.run([staged / PROGRAM, "--self-check"], check=True)
    while pid := running_pid(app):
        print(f"Bản mới đã sẵn sàng. Đang đợi WriteLab thoát (PID {pid}).", flush=True)
        wait_for_exit(pid)
    if initial != (app.stat().st_ino if app.exists() else None):
        raise RuntimeError("Ứng dụng đã được cập nhật từ nguồn khác. Giữ nguyên bản đang cài.")
    if initial is not None:
        app.rename(previous)
    try:
        staged.rename(app)
    except OSError:
        if previous.exists():
            previous.rename(app)
        raise
    # Keep personalised teaching profiles, including any edits made during the wait.
    if (previous / DEFAULT).exists() and teacher.exists() and not teacher.is_symlink():
        if teacher.read_bytes() == (previous / DEFAULT).read_bytes():
            (backup / "teacher_profile.md").write_bytes(teacher.read_bytes())
            tmp = backup / "new-teacher.md"
            tmp.write_bytes((app / DEFAULT).read_bytes())
            tmp.replace(teacher)
    print(f"Đã cài {app}. Thư mục dự phòng {backup}", flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    install(PROJECT / "dist/WriteLab.app", DEST, TEACHER, PROJECT / "build")
