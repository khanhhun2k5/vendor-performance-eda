"""Sơ đồ quy trình mục 3–5 của notebook: đủ hình, đúng kích thước, chú thích đánh số đúng mục."""
import json
import re

from PIL import Image

from eda.config import ROOT
from eda.diagrams import DIAGRAMS, render_all


def test_render_all_writes_png(tmp_path):
    paths = render_all(tmp_path)
    assert len(paths) == len(DIAGRAMS) == 13
    for p in paths:
        with Image.open(p) as im:
            w, h = im.size
            assert w >= 1500 and h >= 800  # 300 dpi như các hình đã có


def test_captions_numbered():
    caps = [spec[-1] for spec in DIAGRAMS.values()]
    assert all(re.match(r"^Hình [678](\.\d)?\. ", c) for c in caps)
    assert len(set(caps)) == len(caps)


def test_notebook_links_existing_figures():
    nb = json.loads((ROOT / "notebooks" / "EDA.ipynb").read_text(encoding="utf-8"))
    text = "\n".join("".join(c["source"]) for c in nb["cells"])
    for name in DIAGRAMS:
        assert f"figure/{name}.png" in text
        assert (ROOT / "notebooks" / "figure" / f"{name}.png").exists()
    for head in ("## **3.", "### 3.1.", "### 3.2.", "## **4.", "### 4.4.", "## **5.", "### 5.4."):
        assert head in text
