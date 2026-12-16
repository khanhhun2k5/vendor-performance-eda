"""Đồng bộ các phiên bản đã đối soát lên dịch vụ hosting."""
import argparse
import json
import logging
import re
import shutil
import subprocess
import time
from pathlib import Path
from urllib.request import urlopen

from dashboard import ASSETS, CACHE, ROOT, UI, URL

CHECKOUT = CACHE / "pages-checkout"
STATE = CACHE / "pages-published.json"
BRANCH = "gh-pages"


def git(*args, cwd=CHECKOUT):
    return subprocess.check_output(
        ["git", "-C", str(cwd), *args], text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    ).strip()


def route(name):
    with urlopen(URL + name, timeout=15) as response:
        return response.read()


def publish(project=None):
    status = json.loads(route("status"))
    version = status.get("version")
    if not version or not re.fullmatch("[0-9a-f]{32}", version):
        return
    state = CACHE / f"cloudflare-{project}.version" if project else STATE
    if state.is_file() and state.read_text("utf8").strip() == version:
        return
    files = static_files(status, version)
    if project:
        deploy_cloudflare(project, files)
    else:
        deploy_github(files, version)
    state.write_text(version, "utf8")
    logging.info("Đã đồng bộ dashboard %s", version)


def static_files(status, version):
    snapshot = route("data.js")
    if f'window.VPA_VERSION="{version}";'.encode() not in snapshot:
        raise RuntimeError("Phiên bản vừa thay đổi, chờ lần đồng bộ kế tiếp")
    page = (UI / "index.html").read_text("utf8")
    page = page.replace(
        '<script src="data.js"></script>',
        f'<script src="data.js?v={version}"></script><script src="source.js?v={version}"></script>'
        f'<script src="dax.js?v={version}"></script>',
    ).replace("</body>", '<script src="pages-live.js"></script>\n</body>')
    live = """async function checkDashboardVersion() {
  try {
    const response = await fetch('version.json?t=' + Date.now(), {cache: 'no-store'});
    if (!response.ok) return;
    const {version} = await response.json();
    if (!version || version === window.VPA_VERSION) return;
    const url = new URL(location.href);
    if (url.searchParams.get('v') === version) return;
    url.searchParams.set('v', version);
    location.replace(url);
  } catch { /* Giữ trang hiện tại và kiểm tra lại. */ }
}
setInterval(checkDashboardVersion, 60000);
"""
    files = {
        "index.html": page.encode(),
        "data.js": snapshot,
        "source.js": route("source.js"),
        "pages-live.js": live.encode(),
        "version.json": json.dumps({"version": version, "published": status["published"]}).encode(),
    }
    files.update({name: path.read_bytes() for name, path in ASSETS.items()})
    return files


def write_files(folder, files):
    for name, body in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)


def deploy_cloudflare(project, files):
    folder = CACHE / "cloudflare-site"
    write_files(folder, files)
    npx = shutil.which("npx.cmd") or shutil.which("npx")
    if not npx:
        raise RuntimeError("Cần Node.js và npx để đồng bộ Cloudflare Pages")
    result = subprocess.run(
        [npx, "--yes", "wrangler@4.174.0", "pages", "deploy", str(folder),
         "--project-name", project, "--branch", "main"],
        cwd=CACHE, capture_output=True, encoding="utf8", errors="replace",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=300,
    )
    if result.returncode:
        raise RuntimeError((result.stdout + result.stderr)[-4000:])
    logging.info("%s", result.stdout)


def deploy_github(files, version):
    if not CHECKOUT.exists():
        origin = git("remote", "get-url", "origin", cwd=ROOT)
        git("clone", "--single-branch", "--branch", BRANCH, "--", origin, str(CHECKOUT), cwd=ROOT)
    else:
        git("pull", "--rebase", "origin", BRANCH)
    write_files(CHECKOUT, files)
    git("add", "--", *files)
    if git("diff", "--cached", "--name-only"):
        git("-c", "user.name=Vendor Performance Dashboard", "-c",
            "user.email=dashboard@users.noreply.github.com", "commit", "-m", f"Publish dashboard {version}")
    git("push", "origin", f"HEAD:{BRANCH}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--watch", action="store_true")
    parser.add_argument("--cloudflare", metavar="PROJECT")
    args = parser.parse_args()
    if args.cloudflare and not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,57}[a-z0-9]", args.cloudflare):
        parser.error("Tên dự án Cloudflare phải gồm chữ thường, số hoặc dấu gạch ngang")
    CACHE.mkdir(parents=True, exist_ok=True)
    if args.watch:
        logging.basicConfig(filename=CACHE / "pages.log", encoding="utf8",
                            level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
        while True:
            try:
                publish(args.cloudflare)
            except Exception:
                logging.exception("Không thể đồng bộ dashboard")
            time.sleep(60)
    else:
        logging.basicConfig(level=logging.INFO)
        publish(args.cloudflare)


if __name__ == "__main__":
    main()
