"""Compare actual Edge screenshots of the original and the local visual preview."""
import argparse
import io
from pathlib import Path
from time import monotonic

from PIL import Image, ImageChops, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent.parent / "olap/index.html"


def open_app(browser, path, errors):
    page = browser.new_page(viewport={"width": 1600, "height": 900}, device_scale_factor=1)
    page.set_default_timeout(10000)
    page.on("pageerror", lambda exc: errors.append(f"{path.name}: {exc}"))
    page.goto(path.resolve().as_uri())
    end = monotonic() + 25
    while monotonic() < end:
        for frame in page.frames:
            if frame.locator("#dd [data-pg]").count() and frame.locator("main .card").count():
                return page, frame
        page.wait_for_timeout(150)
    raise RuntimeError(f"Dashboard not loaded in {path}: {errors}")


def capture(page, frame):
    page.bring_to_front()
    page.mouse.move(0, 0)
    frame.evaluate("""async () => {
        await document.fonts.ready;
        await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    }""")
    # Locate only the two minute digits, leaving the date and hour intact.
    footer = frame.locator("#ftr span:last-child")
    box = footer.bounding_box()
    minutes = footer.evaluate(r"""e => {
        const t = e.firstChild, m = /\d{2}:(\d{2})/.exec(t.textContent);
        if (!m) return null;
        const r = document.createRange();
        r.setStart(t,m.index+3); r.setEnd(t,m.index+5);
        const b=r.getBoundingClientRect(), p=e.getBoundingClientRect();
        return [b.left-p.left,b.top-p.top,b.width,b.height];
    }""")
    img = Image.open(io.BytesIO(page.screenshot(animations="disabled", full_page=True))).convert("RGB")
    if box and minutes:
        dx, dy, w, h = minutes
        x, y = box["x"] + dx, box["y"] + dy
        ImageDraw.Draw(img).rectangle((x, y, x+w, y+h), fill="black")
    font = frame.evaluate("""() => [getComputedStyle(document.body).fontFamily,
        Array.from(document.fonts).filter(f=>f.status==='loaded' && f.family.includes('Be Vietnam Pro'))
        .map(f=>[f.family,f.weight,f.style]).sort()]""")
    assert "Be Vietnam Pro" in font[0] and font[1], font
    return img, font


def run(preview):
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", args=["--disable-gpu","--disable-skia-runtime-opts","--disable-threaded-animation"])
        apps = [open_app(browser, path, errors) for path in (SOURCE, preview)]
        frames = [f for _, f in apps]
        menus = [f.locator("#dd [data-pg]").evaluate_all("es=>es.map(e=>e.dataset.pg)") for f in frames]
        assert menus[0] == menus[1] and len(set(menus[0])) == 16, menus

        def navigate(pg):
            for f in frames:
                f.locator(f'#dd [data-pg="{pg}"]').evaluate("e=>e.click()")
                f.locator(f'#dd [data-pg="{pg}"].on').wait_for(state="attached")

        def compare(label):
            apps[0][0].wait_for_timeout(400)
            (a, fa), (b, fb) = [capture(*app) for app in apps]
            assert fa == fb, (label, fa, fb)
            if a.size != b.size:
                errors.append(f"{label}: {a.size} != {b.size}")
                return
            diff = ImageChops.difference(a, b)
            count = diff.convert("L", (1, 1, 1, 0)).histogram()[0]
            n = a.width*a.height - count
            print(f"{label}: {n} differing pixels, bounds={diff.getbbox()}", flush=True)
            if n:
                errors.append(f"{label}: {n} px")

        for pg in menus[0]:
            navigate(pg)
            compare(pg)
            if pg == "eoq":
                counts = [f.locator(".katex .katex-html:visible").count() for f in frames]
                assert counts[0] == counts[1] > 0, counts
                for f in frames:
                    assert not f.locator(".katex-error").count()
                    assert f.evaluate("()=>Array.from(document.fonts).some(f=>f.family.includes('KaTeX')&&f.status==='loaded')")
                print("KaTeX", counts, flush=True)
        navigate("overview")
        for f in frames:
            before = f.locator("#kpis").inner_text()
            f.locator('#slicers [data-set="q"][data-val="1"]').click()
            assert before != f.locator("#kpis").inner_text()
        compare("Q1")
        for f in frames:
            f.locator("#btnReset").click()
            f.locator("#ddTheme").evaluate("e=>e.click()")
            assert f.locator("html").get_attribute("data-theme") == "dark"
        compare("dark")
        for f in frames:
            f.locator("#ddTheme").evaluate("e=>e.click()")
        navigate("olap")
        for f in frames:
            before = f.locator("main table").first.inner_text()
            f.locator('#oSwap').click()
            assert before != f.locator("main table").first.inner_text()
        compare("pivot")
        navigate("eoq")
        for f in frames:
            assert all(f.evaluate("window.VPA_SELFTEST").values())
            before = f.locator("#oKpis").inner_text()
            f.locator('[data-set="optS"][data-val="200"]').click()
            assert before != f.locator("#oKpis").inner_text()
        compare("Wilson-200")
        for f in frames:
            f.locator('[data-set="optS"][data-val="100"]').click()
        navigate("overview")
        for page,_ in apps:
            page.bring_to_front()
            page.keyboard.press("3")
        compare("keyboard-OLAP")
        for f in frames:
            assert f.locator("#oSwap").is_visible()
        browser.close()
    assert not errors, errors
    print("16 pages, Be Vietnam Pro, KaTeX, Q1, dark theme and pivot passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("preview", nargs="?", type=Path, default=ROOT / "preview.html")
    run(parser.parse_args().preview)

