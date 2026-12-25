"""Install only the loopback dashboard/server, separate from global npm and ~/.9router."""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

MANIFEST = Path(__file__).parent / "router"
ROOT = Path.home() / "Library/Application Support/WriteLab-9Router"


def install():
    node = shutil.which("node")
    npm = shutil.which("npm")
    if not node or not npm:
        raise SystemExit("Cần Node.js và npm để cài 9Router.")
    version = subprocess.check_output([node, "-p", "process.versions.node"], text=True).strip()
    if tuple(map(int, version.split("."))) < (20, 18, 1):
        raise SystemExit("9Router cần Node.js từ 20.18.1 trở lên.")
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = ROOT / "engine-0.6.5"
    if not target.exists():
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            dest = Path(folder) / "engine"
            shutil.copytree(MANIFEST, dest, ignore=shutil.ignore_patterns("node_modules"))
            subprocess.run([npm, "ci", "--ignore-scripts", "--no-audit", "--no-fund"],
                           check=True, cwd=dest)
            modules = dest / "node_modules"
            # The standalone npm distribution contains the JS loader but omits the
            # matching SQLite WebAssembly asset. Use the same pinned SQL.js release.
            driver = modules / "9router/app/node_modules/sql.js/dist"
            shutil.copy2(modules / "sql.js/dist/sql-wasm.wasm", driver / "sql-wasm.wasm")
            if not (modules / "9router/app/custom-server.js").is_file():
                raise SystemExit("Gói 9Router thiếu máy chủ.")
            dest.rename(target)
    (ROOT / "node-path").write_text(node, encoding="utf-8")
    print("Đã cài 9Router riêng cho WriteLab tại", target)


if __name__ == "__main__":
    os.umask(0o077)
    install()
