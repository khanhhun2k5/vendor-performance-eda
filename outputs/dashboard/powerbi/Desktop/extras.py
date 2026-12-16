"""Import default OLAP table views as self-contained M partitions."""
import base64
import json
import re
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
EXTRACT = r"""cards => {
    function row(tr) {
        return Array.from(tr.cells).flatMap(cell => {
            const c = cell.cloneNode(true);
            c.querySelectorAll('.katex-mathml,script,style').forEach(x => x.remove());
            c.querySelectorAll('small,br').forEach(x => x.before(' '));
            const text = c.textContent.replace(/[\u200b\u2061]/g,'').replace(/\s+/g,' ').trim();
            return [text, ...Array(cell.colSpan-1).fill('')];
        });
    }
    return cards.map(card => {
        const t = card.querySelector('table');
        if (!t) return null;
        return {head:t.tHead ? row(t.tHead.rows[0]) : [],
                data:Array.from(t.rows).filter(r => r.parentNode !== t.tHead).map(row)};
    });
}"""


def spec(pg, idx, item):
    name = f"Chi tiết {pg} {idx+1}"
    rows = item["data"]
    head = item["head"] or ["Ký hiệu", "Chỉ tiêu", "Giá trị"]
    cols = ["STT"]
    for i, val in enumerate(head):
        val = val.replace("Số POPO", "Số PO").replace("/", "∕").replace(" ▼","")
        val = re.sub(r"(?<=\S)(USD.*|chai.*|ngày|lần|điểm %|vòng∕năm|%.*|liên tiếp)$", r" (\1)", val)
        val = re.sub(r'[.\[\]<>/:*?"|,;\\=▼▲]', '', val.replace('*', '∗')).strip()
        val = val or f"Cột {i+1}"
        if val.casefold() in {c.casefold() for c in cols}:
            val += f" {i+1}"
        cols.append(val)
    if pg == 'olap':
        for i, r in enumerate(rows):
            if i and len(r) == len(head) - 1:
                r.insert(0, rows[i-1][0])
    data = [[i, *r] for i, r in enumerate(rows, 1)]
    assert data and all(len(r) == len(cols) for r in data), (pg, idx, cols, [r for r in data if len(r)!=len(cols)][:1])
    payload = base64.b64encode(json.dumps(data, ensure_ascii=False).encode()).decode()
    source = 'Json.Document(Binary.FromText("' + payload + '", BinaryEncoding.Base64))'
    headers = '{' + ', '.join('"' + c + '"' for c in cols) + '}'
    types = '{' + ', '.join('{"' + c + '", ' + ('type text' if i else 'Int64.Type') + '}' for i,c in enumerate(cols)) + '}'
    expr = f"Table.TransformColumnTypes(Table.FromRows({source}, {headers}), {types})"
    print(pg, idx, len(rows))
    return dict(name=name, columns=[dict(name=c, sourceColumn=c, dataType="string" if i else "int64",
                summarizeBy="none") for i,c in enumerate(cols)],
                partitions=[dict(name=name, mode="import", source=dict(type="m", expression=expr))])


def main():
    result = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        page = browser.new_page(viewport={"width":1600, "height":900})
        page.goto((ROOT.parent.parent / "olap/index.html").as_uri())
        for pg in page.locator("#dd [data-pg]").evaluate_all("es=>es.map(e=>e.dataset.pg)"):
            page.locator(f'#dd [data-pg="{pg}"]').first.evaluate("e=>e.click()")
            page.wait_for_timeout(130)
            cards = page.locator("main .card").evaluate_all(EXTRACT)
            result[pg] = {i:spec(pg, i, item) for i,item in enumerate(cards) if item}
        browser.close()
    (ROOT / "extras.json").write_text(json.dumps(result,ensure_ascii=False),encoding="utf-8")


if __name__ == "__main__":
    main()


