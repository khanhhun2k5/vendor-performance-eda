"""Ứng dụng Vendor Performance trên một máy Windows."""
import json
import logging
import os
import shutil
import subprocess
import sys
import threading
import time
import uuid
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from logging.handlers import RotatingFileHandler
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
UI = ROOT / "outputs/dashboard/olap"
CACHE = ROOT / "data/processed/dashboard"
ADDRESS = ("127.0.0.1", 8765)
URL = "http://%s:%d/" % ADDRESS
ASSETS = {p.name: p for p in UI.iterdir()
          if p.suffix in (".js", ".css") and p.name != "data.js"}
ASSETS.update({p.relative_to(UI).as_posix(): p for p in (UI / "vendor").rglob("*")
               if p.suffix in (".js", ".css", ".woff2")})


def fingerprint(paths):
    result = {}
    for p in paths:
        s = p.stat()
        if not s.st_size:
            raise ValueError(f"Tệp rỗng {p.name}")
        result[p.name] = [s.st_size, s.st_mtime_ns, s.st_ino]
    return result


class Dashboard:
    def __init__(self, folder, paths, build):
        self.folder, self.paths, self.build = folder, paths, build
        self.pointer = folder / "current.json"
        self.current = {}
        self.phase = "checking"
        self.pending = None
        try:
            meta = json.loads(self.pointer.read_text("utf8"))
            target = folder / meta["version"]
            if all((target / name).is_file() for name in ("analytics.db", "data.js")):
                self.current = meta
        except FileNotFoundError:
            pass
        except (ValueError, KeyError, TypeError):
            logging.exception("Lỗi metadata")

    def tick(self):
        signature = fingerprint(self.paths)
        if self.current.get("sources") == signature:
            self.pending = None
            self.phase = "ready"
            return
        if signature != self.pending:
            self.pending, self.phase = signature, "settling"
            return
        version = uuid.uuid4().hex
        target = self.folder / version
        target.mkdir()
        self.phase = "building"
        logging.info("Dựng phiên bản %s", version)
        try:
            self.build(target)
            if fingerprint(self.paths) != signature:
                raise RuntimeError("Nguồn đã thay đổi khi dựng kho")
            meta = dict(version=version, sources=signature,
                        published=datetime.now().astimezone().isoformat(timespec="seconds"))
            tmp = self.pointer.with_suffix(".tmp")
            tmp.write_text(json.dumps(meta), "utf8")
            tmp.replace(self.pointer)
        except Exception:
            shutil.rmtree(target, ignore_errors=True)
            raise
        previous = self.current.get("version")
        self.current, self.phase = meta, "ready"
        logging.info("Đã công bố %s", version)
        for path in self.folder.iterdir():
            if (len(path.name) == 32 and all(c in "0123456789abcdef" for c in path.name)
                    and path.name not in (version, previous) and path.is_dir()):
                shutil.rmtree(path, ignore_errors=True)

    def watch(self):
        while True:
            try:
                self.tick()
            except Exception:
                logging.exception("Không thể cập nhật kho")
                self.phase, self.pending = "error", None
            time.sleep(5 if self.phase == "settling" else 30)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.headers.get("Host") not in ("127.0.0.1:8765", "localhost:8765"):
            return self.send_error(403)
        path = urlsplit(self.path).path
        app = self.server.app
        meta = app.current
        version = meta.get("version")
        mime = "text/javascript"
        if path == "/status":
            mime = "application/json"
            body = json.dumps(dict(app="VPA", phase=app.phase, version=version,
                                   published=meta.get("published"))).encode()
        elif path in ("/", "/index.html"):
            mime = "text/html; charset=utf-8"
            if version:
                page = (UI / "index.html").read_text("utf8")
                page = page.replace('<script src="data.js"></script>',
                                    '<script src="/data.js"></script><script src="/source.js"></script>'
                                    '<script src="/dax.js"></script>')
            else:
                page = '<!doctype html><meta charset="utf-8"><title>VPA</title><p id="wait">Đang dựng kho dữ liệu…</p>'
            body = page.replace("</body>", "").replace("</html>", "").encode() + b'<script src="/live.js"></script></body></html>'
        elif path == "/live.js":
            body = (ROOT / "src/live.js").read_bytes()
        elif path == "/source.js":
            body = ("window.VPA_DAX_SOURCE=" + json.dumps((UI / "measures.dax").read_text("utf8")) + ";").encode()
        elif path == "/data.js" and version:
            body = (app.folder / version / "data.js").read_bytes()
            body += f'\nwindow.VPA_VERSION="{version}";'.encode()
        elif path[1:] in ASSETS:
            file = ASSETS[path[1:]]
            mime = {".js": "text/javascript", ".css": "text/css", ".woff2": "font/woff2"}[file.suffix]
            body = file.read_bytes()
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(body)


def open_app():
    edge = Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft/Edge/Application/msedge.exe"
    if edge.exists():
        subprocess.Popen([str(edge), "--app=" + URL])
    else:
        webbrowser.open(URL)


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[RotatingFileHandler(CACHE / "pipeline.log", maxBytes=1000000,
                                                      backupCount=2, encoding="utf8")])
    show = "--background" not in sys.argv and "--seed" not in sys.argv
    try:
        server = ThreadingHTTPServer(ADDRESS, Handler)
    except OSError:
        with urlopen(URL + "status", timeout=15) as r:
            if json.load(r).get("app") != "VPA":
                raise
        if show:
            open_app()
        return
    from src.dashboard_pipeline import SOURCES, build_snapshot, seed_snapshot
    paths = [*SOURCES, *sorted((ROOT / "sql/build").glob("*.sql")),
             *sorted((ROOT / "sql/staging").glob("*.sql")), ROOT / "src/data_loader.py",
             ROOT / "src/dashboard_pipeline.py", UI / "build_cube.py"]
    server.app = Dashboard(CACHE, paths, build_snapshot)
    if "--seed" in sys.argv:
        if server.app.current.get("sources") == fingerprint(paths):
            return
        server.app.build = seed_snapshot
        server.app.tick()
        time.sleep(5)
        server.app.tick()
        return
    threading.Thread(target=server.app.watch, daemon=True).start()
    if show:
        open_app()
    server.serve_forever()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        logging.exception("Lỗi khởi động")
        raise
