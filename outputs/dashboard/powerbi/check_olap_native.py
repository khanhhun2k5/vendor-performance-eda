"""Offline checks for the native report and its 2024 source snapshot."""
import json
import sys
from pathlib import Path

import duckdb

import build_powerbi as bi
from olap_frame import ROWS


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def check(root):
    project, = root.glob('*.pbip')
    report = root / read(project)['artifacts'][0]['report']['path']
    model = report / read(report / 'definition.pbir')['datasetReference']['byPath']['path'] / 'definition'
    tables = {f.stem: f.read_text(encoding='utf-8-sig') for f in (model / 'tables').glob('*.tmdl')}
    pages = report / 'definition/pages'
    order = read(pages / 'pages.json')['pageOrder']
    assert len(set(order)) == 5
    for pid in order:
        page = read(pages / pid / 'page.json')
        assert (page['width'], page['height']) == (1440, 900)
        visuals = list((pages / pid).glob('visuals/*/visual.json'))
        sync = []
        for path in visuals:
            obj = read(path)
            v, pos = obj['visual'], obj['position']
            assert 'html' not in v['visualType'].lower()
            assert 0 <= pos['x'] < pos['x'] + pos['width'] <= 1440
            assert 0 <= pos['y'] < pos['y'] + pos['height'] <= 900
            if 'syncGroup' in v:
                sync.append(v['syncGroup']['groupName'])
            for state in v.get('query', {}).get('queryState', {}).values():
                for projection in state['projections']:
                    kind, field = next(iter(projection['field'].items()))
                    t = field['Expression']['SourceRef']['Entity']
                    assert f"\t{kind.lower()} {bi.q(field['Property'])}\n" in tables[t] or (
                        kind == 'Measure' and f"\tmeasure {bi.q(field['Property'])} =" in tables[t]), projection
        assert set(sync) == {'Quý', 'Nhóm hàng', 'Nhóm NCC', 'Nhà cung cấp'}
        print(page['displayName'], len(visuals))
    for file, columns in bi.TABLES.values():
        data = duckdb.read_parquet(str(bi.DATA / f'{file}.parquet'))
        assert {c[0] for c in columns} <= set(data.columns)
        duckdb.register(file, data)
    assert sorted(sum(ROWS, [])) == sorted(x[0] for x in duckdb.sql('SELECT "Mã cửa hàng" FROM dim_cua_hang').fetchall())
    result = duckdb.sql("""
        WITH sales AS (SELECT SUM("Doanh thu (USD)") rev, SUM("SL bán (chai)") units FROM fact_ban_hang),
        receipts AS (SELECT SUM("Tiền mua (USD)") cost FROM fact_nhan_hang),
        stock AS (SELECT SUM("Tồn (chai)") / 2 avgstock FROM fact_ton_kho),
        orders AS (SELECT quantile_cont("Lead (ngày)", 0.9) p90, COUNT(*) n FROM fact_don_mua)
        SELECT round(rev/1e6,1), round(100*(1-cost/rev),1), round(units/avgstock,1), p90, n
        FROM sales, receipts, stock, orders
    """).fetchall()[0]
    print(result)
    assert result == (452.1, 28.8, 7.2, 13, 5543)


if __name__ == '__main__':
    check(Path(sys.argv[1]) if len(sys.argv) > 1 else bi.OUT / 'olap_native')
