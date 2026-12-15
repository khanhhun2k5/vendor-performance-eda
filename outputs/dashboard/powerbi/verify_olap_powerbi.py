"""Check the compiled visual against the original HTML and package the validated project."""
import json
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
PROJECT = HERE / "olap_current"


def compare(browser):
    original, visual = [browser.new_page(viewport=dict(width=1440, height=900)) for _ in range(2)]
    errors = []
    for page in (original, visual):
        page.on("pageerror", lambda error: errors.append(str(error)))
    original.goto((HERE.parent / "olap/index.html").as_uri())
    resource, = PROJECT.rglob("*.pbiviz.json")
    with ZipFile(next(PROJECT.glob("*.pbiviz"))) as package:
        assert package.read("resources/" + resource.name) == resource.read_bytes()
    bundle = json.loads(resource.read_bytes())
    # Desktop shows its placeholder before calling update if landing is disabled.
    for flag in ("supportsLandingPage", "supportsEmptyDataView"):
        assert bundle["capabilities"].get(flag) is True, f"Missing {flag}"
    visual.set_content('<!doctype html><body style="margin:0"><div id="host" style="height:100vh"></div>')
    visual.add_script_tag(content=bundle["content"]["js"])
    visual.evaluate("""guid => {
        const eventService = {
            renderingStarted(){}, renderingFinished(){},
            renderingFailed(options, error){window.failure = String(error)}
        };
        window.visual = window[guid].default.create({
            element: document.querySelector('#host'), host: {eventService}
        });
        window.visual.update({viewport:{width:1440,height:900}, dataViews:[]});
    }""", bundle["visual"]["guid"])
    visual.wait_for_function("""() => window.failure ||
        document.querySelector('#host').shadowRoot?.querySelector('[data-selftest]')""")
    assert not visual.evaluate("window.failure"), visual.evaluate("window.failure")
    checks = json.loads(visual.locator(".vpa-root").get_attribute("data-selftest"))
    assert len(checks) == 5 and all(checks.values()), checks
    selectors = {"q": '[data-set=q][data-val="1"]', "theme": "#btnTheme"}
    for index, action in enumerate(("overview", "trend", "olap", "ops", "geo", "overview", "q", "theme")):
        for page in (original, visual):
            if index == 5:
                page.set_viewport_size(dict(width=1280, height=800))
            page.locator(selectors.get(action, f".mi[data-pg={action}]")).click()
            page.mouse.move(0, 0)
        visual.wait_for_timeout(500)
        images = [Image.open(BytesIO(p.screenshot(animations="disabled"))).convert("RGB")
                  for p in (original, visual)]
        diff = ImageChops.difference(*images).convert("L")
        changed = sum(diff.histogram()[10:]) / (diff.width * diff.height)
        print(f"{action}: {changed:.4%}", flush=True)
        assert changed < 0.005, f"Visual mismatch on {action}"
    assert not errors, errors


def archive():
    target = HERE / "VPA_OLAP_PowerBI.zip"
    with ZipFile(target, "w", ZIP_DEFLATED) as output:
        for file in sorted(PROJECT.rglob("*")):
            if file.is_file() and ".pbi" not in file.parts and file.suffix != ".lock":
                output.write(file, file.relative_to(HERE))
    with ZipFile(target) as output:
        assert output.testzip() is None
    print(target.name)


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge")
        compare(browser)
        browser.close()
    archive()
