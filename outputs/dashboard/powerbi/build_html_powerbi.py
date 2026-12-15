"""Package the current OLAP dashboard and generate a standalone Power BI project."""

from __future__ import annotations

import argparse
import base64
import gzip
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZipFile

from build_powerbi import SCHEMA, Page, VIS_SCHEMA, props, tag, wjson, write


HERE = Path(__file__).resolve().parent
OLAP = HERE.parent / "olap"
NAME = "VPA_Dashboard_HTML"
GUID = "VpaDashboardHtmlA8B18152E52D4DDB91B0E5B6EE51AE9F"
API = "5.11.0"
TOOLS = {"powerbi-visuals-tools": "7.2.2", "powerbi-visuals-api": "5.11.2",
         "@fontsource/be-vietnam-pro": "5.3.1"}
REPO = "https://github.com/khanhhun2k5/vendor-performance-eda"


def replace_once(source: str, old: str, new: str) -> str:
    if source.count(old) != 1:
        raise ValueError(f"OLAP source changed. Review the Power BI adapter for {old!r}")
    return source.replace(old, new, 1)


def dashboard_module(modules: Path | None = None) -> str:
    # Chromium does not register @font-face declarations inside a shadow root.
    fonts = []
    if modules is None:
        modules = npm_tools(Path(tempfile.gettempdir()) / "vpa-powerbi-visual-tools")
    package = modules / "@fontsource/be-vietnam-pro"
    license_text = (package / "LICENSE").read_text(encoding="utf-8")
    for weight in (400, 500, 600, 700):
        rules = (package / f"{weight}.css").read_text(encoding="utf-8")
        for path, unicode_range in re.findall(r"url\(([^)]+\.woff2)\).*?unicode-range: ([^;]+);", rules, re.S):
            fonts.append((str(weight), unicode_range, base64.b64encode((package / path).read_bytes()).decode("ascii")))
    if len(fonts) != 12:
        raise ValueError("Unexpected Be Vietnam Pro font package")

    html = (OLAP / "index.html").read_text(encoding="utf-8").split("<body>", 1)[1].split("<script ", 1)[0]
    css = (OLAP / "app.css").read_text(encoding="utf-8")
    css = css.replace(":root", ".vpa-root")
    css = replace_once(css, "html, body {", ".vpa-root {")
    css = replace_once(css, "\nbody {", "\n.vpa-root {")
    css += "\n:host{display:block;height:100%;width:100%}.vpa-root{overflow:hidden;outline:none}"
    data_js = (OLAP / "data.js").read_text(encoding="utf-8").strip()
    assignment = "window.VPA_DATA = "
    if not data_js.startswith(assignment) or not data_js.endswith(";"):
        raise ValueError("Expected a window.VPA_DATA assignment in olap/data.js")
    data = data_js[len(assignment):-1].encode("utf-8")
    json.loads(data)
    payload = base64.b64encode(gzip.compress(data, mtime=0)).decode("ascii")
    engine = (OLAP / "engine.js").read_text(encoding="utf-8")
    engine = replace_once(engine, "window.VPA_DATA", "data")
    icons = replace_once((OLAP / "icons.js").read_text(encoding="utf-8"), "window.ICONS", "const ICONS")
    charts = (OLAP / "viz.js").read_text(encoding="utf-8")
    app = (OLAP / "app.js").read_text(encoding="utf-8")
    app = replace_once(app, "window.VPA_PUBLIC_URL || ''", "''")
    app = replace_once(app, "if (location.hash !== '#' + id) history.replaceState(null, '', '#' + id); ", "")
    app = replace_once(app, "document.title = `${pg.title} · VPA 2024`;", "")
    app = replace_once(app, "addEventListener('hashchange', () => go(location.hash.slice(1)));", "")
    app = replace_once(app, "PAGES.some(p => p.id === location.hash.slice(1)) ? location.hash.slice(1) : 'overview'", "'overview'")
    app = replace_once(app, "let rt; new ResizeObserver", "let rt; const observer = new ResizeObserver")
    app = replace_once(app, "}).observe($('#main'));", """
  });
  observer.observe($('#main'));
  signal.addEventListener('abort', () => {
    observer.disconnect();
    clearTimeout(rt);
  }, { once: true });""")
    app = replace_once(app, "window.VPA_SELFTEST = ", "const checks = ")
    app = replace_once(app, "if (document.fonts) document.fonts.ready.then(render);",
                       "root.dataset.selftest = JSON.stringify(checks);")
    start = app.index("      const a = document.createElement('a'); a.href = URL.createObjectURL")
    app = app[:start] + """      exportCsv('pivot_vpa2024.csv', csv).catch(() => false).then(ok => {
        if (!ok && !signal.aborted) modal('Xuất CSV', '<p>Power BI chưa cho phép lưu tệp CSV hoặc thao tác đã bị hủy.</p>');
      });""" + app[app.index("\n", start):]

    return f"""// @ts-nocheck
// Generated from the original OLAP dashboard. Edit the HTML, CSS and JS in ../../olap.
const compressedData = {json.dumps(payload)};
const markup = {json.dumps(html, ensure_ascii=False)};
const css = {json.dumps(css, ensure_ascii=False)};

export async function mountDashboard(element, signal, exportCsv) {{
  const bytes = Uint8Array.from(atob(compressedData), c => c.charCodeAt(0));
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
  const data = await new Response(stream).json();
  if (signal.aborted) return;

  const doc = element.ownerDocument;
  const fonts = {json.dumps(fonts)}.map(([weight, unicodeRange, src]) =>
    new FontFace("Be Vietnam Pro", "url(data:font/woff2;base64," + src + ")", {{ weight, unicodeRange }}));
  await Promise.allSettled(fonts.map(font => font.load()));
  if (signal.aborted) return;
  for (const font of fonts) doc.fonts.add(font);
  signal.addEventListener("abort", () => fonts.forEach(font => doc.fonts.delete(font)), {{ once: true }});
  const shadow = element.attachShadow({{ mode: "open" }});
  const style = doc.createElement("style");
  style.textContent = css;
  const root = doc.createElement("div");
  root.className = "vpa-root";
  root.lang = "vi";
  root.dataset.fontLicense = {json.dumps(license_text)};
  root.tabIndex = 0;
  root.innerHTML = markup;
  shadow.append(style, root);
  signal.addEventListener("abort", () => shadow.replaceChildren(), {{ once: true }});

  // The existing selectors, document-level clicks and popups stay inside the visual.
  const document = {{
    body: root, documentElement: root,
    querySelector: root.querySelector.bind(root),
    querySelectorAll: root.querySelectorAll.bind(root),
    addEventListener: root.addEventListener.bind(root),
    createElement: doc.createElement.bind(doc),
    createElementNS: doc.createElementNS.bind(doc),
  }};
  const localStorage = new Map();
  localStorage.getItem = localStorage.get.bind(localStorage);
  localStorage.setItem = localStorage.set.bind(localStorage);
{icons}
{engine}
{charts}
{app}
}}
"""


def npm_tools(cache: Path) -> Path:
    modules = cache / "node_modules"
    if not all(
        (manifest := modules / name / "package.json").is_file()
        and json.loads(manifest.read_text(encoding="utf-8"))["version"] == version
        for name, version in TOOLS.items()
    ):
        cache.mkdir(parents=True, exist_ok=True)
        npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
        if not npm:
            raise SystemExit("Cài Node.js và npm trước khi sinh Power BI.")
        subprocess.run([npm, "install", "--prefix", str(cache), "--no-audit", "--no-fund",
                        *[f"{name}@{version}" for name, version in TOOLS.items()]], check=True)
    return modules


def build_visual(project: Path, modules: Path) -> bytes:
    wjson(project / "package.json", {"name": "vpa-dashboard-html", "version": "1.0.0", "private": True,
                                      "dependencies": {"powerbi-visuals-api": TOOLS["powerbi-visuals-api"]}})
    wjson(project / "pbiviz.json", {
        "visual": {"name": "VpaDashboardHtml", "displayName": "VPA Dashboard OLAP", "guid": GUID,
                   "visualClassName": "Visual", "version": "1.0.0.1",
                   "description": "Dashboard OLAP phân tích nhà cung cấp 2024",
                   "supportUrl": f"{REPO}/issues", "gitHubUrl": REPO},
        "apiVersion": API, "author": {"name": "VPA Dashboard", "email": "vpa@example.com"},
        "assets": {"icon": "assets/icon.png"}, "style": "style/visual.less", "capabilities": "capabilities.json",
        "dependencies": None, "stringResources": [], "version": "1.0.0.1",
    })
    wjson(project / "capabilities.json", {
        "dataRoles": [], "dataViewMappings": [],
        "supportsLandingPage": True, "supportsEmptyDataView": True,
        "privileges": [{"name": "ExportContent", "essential": False}],
    })
    wjson(project / "tsconfig.json", {
        "compilerOptions": {"target": "ES2021", "module": "ESNext", "moduleResolution": "bundler",
                            "lib": ["ES2021", "DOM"], "outDir": ".tmp/build", "sourceMap": False, "strict": True},
        "files": ["src/visual.ts"],
    })
    write(project / "style" / "visual.less", "")
    write(project / "generated" / "dashboard.ts", dashboard_module(modules))
    (project / "src").mkdir()
    shutil.copyfile(HERE / "html_visual" / "visual.ts", project / "src" / "visual.ts")
    (project / "assets").mkdir()
    (project / "assets" / "icon.png").write_bytes((HERE / "html_visual" / "icon.png").read_bytes())
    # The CLI resolves powerbi-visuals-api from the temporary project's node_modules.
    link = project / "node_modules"
    if os.name == "nt":
        subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(link), str(modules)],
                       check=True, stdout=subprocess.DEVNULL)
    else:
        link.symlink_to(modules, target_is_directory=True)
    try:
        cli = modules / "powerbi-visuals-tools" / "bin" / "pbiviz.js"
        subprocess.run(["node", str(cli), "package", "--no-stats"], cwd=project, check=True)
        package, = (project / "dist").glob("*.pbiviz")
        return package.read_bytes()
    finally:
        if os.name == "nt":
            link.rmdir()
        else:
            link.unlink()


def build_report(folder: Path, visual_package: Path) -> None:
    report_name, model_name = f"{NAME}.Report", f"{NAME}.SemanticModel"
    report, model = folder / report_name, folder / model_name
    definition = report / "definition"
    wjson(folder / f"{NAME}.pbip", {
        "$schema": f"{SCHEMA}/pbip/pbipProperties/1.0.0/schema.json", "version": "1.0",
        "artifacts": [{"report": {"path": report_name}}], "settings": {"enableAutoRecovery": True},
    })
    wjson(report / "definition.pbir", {
        "$schema": f"{SCHEMA}/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0", "datasetReference": {"byPath": {"path": f"../{model_name}"}},
    })
    wjson(model / "definition.pbism", {
        "$schema": f"{SCHEMA}/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2", "settings": {},
    })
    write(model / "definition" / "database.tmdl", "database\n\tcompatibilityLevel: 1600\n")
    write(model / "definition" / "model.tmdl", "model Model\n\tculture: vi-VN\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n")
    for item, kind in ((report, "Report"), (model, "SemanticModel")):
        wjson(item / ".platform", {
            "$schema": f"{SCHEMA}/gitIntegration/platformProperties/2.0.0/schema.json",
            "metadata": {"type": kind, "displayName": NAME},
            "config": {"version": "2.0", "logicalId": tag(NAME, kind)},
        })

    with ZipFile(visual_package) as package:
        manifest = json.loads(package.read("package.json"))
        assert manifest["visual"]["guid"] == GUID
        resource = f"{GUID}.pbiviz.json"
        visual_folder = report / "CustomVisuals" / GUID
        for name in ("package.json", f"resources/{resource}"):
            target = visual_folder / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(package.read(name))

    theme = "Fluent2-CY26SU10"
    theme_path = report / "StaticResources" / "SharedResources" / "BaseThemes" / f"{theme}.json"
    theme_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "template" / f"{theme}.json", theme_path)
    wjson(definition / "version.json", {
        "$schema": f"{SCHEMA}/item/report/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0",
    })
    wjson(definition / "report.json", {
        "$schema": f"{SCHEMA}/item/report/definition/report/3.3.0/schema.json",
        "themeCollection": {"baseTheme": {"name": theme, "type": "SharedResources",
                            "reportVersionAtImport": {"visual": "2.11.0", "report": "3.4.0", "page": "2.3.1"}}},
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources",
             "items": [{"name": theme, "path": f"BaseThemes/{theme}.json", "type": "BaseTheme"}]},
            {"name": GUID, "type": "CustomVisual",
             "items": [{"name": resource, "path": resource, "type": "CustomVisualMetadata"}]},
        ],
        "settings": {"useStylableVisualContainerHeader": True, "hideVisualContainerHeader": True},
    })
    page_id = tag(NAME, "page").replace("-", "")[:20]
    page = definition / "pages" / page_id
    width, height = 1440, 900
    wjson(page / "page.json", {
        "$schema": f"{SCHEMA}/item/report/definition/page/2.1.0/schema.json",
        "name": page_id, "displayName": "VPA Dashboard OLAP", "displayOption": "FitToPage",
        "width": width, "height": height,
    })
    wjson(page.parent / "pages.json", {
        "$schema": f"{SCHEMA}/item/report/definition/pagesMetadata/1.1.0/schema.json",
        "pageOrder": [page_id], "activePageName": page_id,
    })
    canvas = Page(page_id, "VPA Dashboard OLAP", "")
    visual = canvas.add(GUID, 0, 0, width, height, vco={
        "background": props(show=False), "border": props(show=False),
        "title": props(show=False), "visualHeader": props(show=False),
        "padding": props(top=0, bottom=0, left=0, right=0),
    })
    assert visual["$schema"] == VIS_SCHEMA
    wjson(page / "visuals" / visual["name"] / "visual.json", visual)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "html", help="Thư mục dự án Power BI")
    parser.add_argument("--tools", type=Path,
                        default=Path(tempfile.gettempdir()) / "vpa-powerbi-visual-tools")
    args = parser.parse_args()
    output, cache = args.out.resolve(), args.tools.resolve()
    modules = npm_tools(cache)
    with tempfile.TemporaryDirectory(prefix="build-", dir=cache) as temp:
        project = Path(temp)
        package_bytes = build_visual(project, modules)
        generated = project / "report"
        generated.mkdir()
        package = generated / f"{NAME}.pbiviz"
        package.write_bytes(package_bytes)
        build_report(generated, package)
        shutil.copytree(generated, output, dirs_exist_ok=True)
    print(output / f"{NAME}.pbip")


if __name__ == "__main__":
    main()
