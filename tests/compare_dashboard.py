"""Chạy khi dashboard đang phục vụ cùng bộ dữ liệu với HTML tham chiếu."""
from pathlib import Path
from playwright.sync_api import sync_playwright

REFERENCE = (Path(__file__).resolve().parents[1] / 'outputs/dashboard/olap/index.html').as_uri()
PAGES = "overview trend ts season fc ano geo olap recv stock alert eoq disc cap risk dyn".split()


def main():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge", args=["--disable-gpu", "--disable-lcd-text"])
        errors = []
        pages = [browser.new_page() for _ in range(2)]
        for page in pages:
            page.on("pageerror", lambda e: errors.append(str(e)))
        for width, height in [(1600, 900), (390, 844)]:
            for page in pages:
                page.set_viewport_size(dict(width=width, height=height))
            for name in PAGES:
                shots = []
                for page, base in zip(pages, [REFERENCE, "http://127.0.0.1:8765/"]):
                    page.goto(base + "#" + name)
                    page.wait_for_function("location.hash === '#' + '" + name + "' && document.querySelector('#main').childElementCount > 0", timeout=8000)
                    page.evaluate("document.fonts.ready")
                    page.wait_for_timeout(600)
                    shots.append(page.screenshot(animations="disabled",full_page=True))
                assert pages[1].evaluate("window.VPA_DAX.size") == 7
                print(width, name, shots[0] == shots[1], flush=True)
                if shots[0] != shots[1]:
                    a,b = [p.locator("#main").inner_html() for p in pages]
                    print('DOM', a==b,flush=True)
                    errors.append((width, name))
        browser.close()
        assert not errors, errors


if __name__ == "__main__":
    main()

