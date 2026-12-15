"""Generate a fresh editable OLAP project without overwriting Desktop edits."""
from pathlib import Path
import argparse
from unittest.mock import patch

import build_powerbi as bi
from olap_frame import INK, PALETTE, map_measures


def add_analytics():
    bi.MEASURES.extend(map_measures())
    groups = """CALCULATETABLE(VALUES('Nhà cung cấp'[Nhà cung cấp]), KEEPFILTERS(LEFT('Nhà cung cấp'[Nhóm NCC], 1) IN {"A","B"}))"""
    for level, label in enumerate(["Ổn định", "Theo dõi"]):
        bi.MEASURES.append(('9 Cảnh báo', 'NCC ' + label,
                            f'COUNTROWS(FILTER({groups}, [Mức cảnh báo NCC] = {level})) + 0', '0'))
    bi.MEASURES.append(('9 Cảnh báo', 'NCC A–B', f'COUNTROWS({groups})', '0'))
    bi.MEASURES.append(('8 Tăng trưởng', 'Δ P90 theo quý',
                        "VAR k = [Khóa quý neo] VAR prevQ = IF(MOD(k,10)=1,k-7,k-1) "
                        "VAR a = CALCULATE([Lead time P90], REMOVEFILTERS('Lịch'), 'Lịch'[Khóa quý]=k) "
                        "VAR b = CALCULATE([Lead time P90], REMOVEFILTERS('Lịch'), 'Lịch'[Khóa quý]=prevQ) "
                        "RETURN IF(NOT ISBLANK(a) && NOT ISBLANK(b), a-b)", '+0.0;-0.0;0'))
    vendor = "'Nhà cung cấp'[Nhà cung cấp]"
    level = '[Mức cảnh báo NCC]'
    status = (f'IF(NOT ISBLANK({level}), SWITCH({level}, 2, "Cần xử lý", '
              '1, "Theo dõi", "Ổn định"))')
    visible = """VAR grp = LEFT(SELECTEDVALUE('Nhà cung cấp'[Nhóm NCC]), 1)
        VAR showAll = SELECTEDVALUE('Lọc cảnh báo'[Lọc cảnh báo]) = "Tất cả A–B"
        RETURN IF(grp IN {"A","B"} && (showAll || [Mức cảnh báo NCC] > 0), 1, 0)"""
    bi.MEASURES.extend([
        ('9 Cảnh báo', 'Trạng thái NCC', status, 'General'),
        ('9 Cảnh báo', 'Hiện NCC', ' '.join(visible.split()), '0'),
        ('9 Cảnh báo', 'Trạng thái Top 10',
         'IF(NOT ISBLANK([Doanh thu Top 10]), [Trạng thái NCC])', 'General'),
    ])
    for count in (5, 10):
        dax = (f"VAR selectedVendor = SELECTEDVALUE({vendor}) "
               f"VAR leaders = TOPN({count}, ALLSELECTED('Nhà cung cấp'), "
               f"[Doanh thu], DESC, {vendor}, ASC) "
               f"RETURN IF(CONTAINS(leaders, {vendor}, selectedVendor), [Doanh thu])")
        bi.MEASURES.append(('1 Bán hàng', f'Doanh thu Top {count}', dax, '#,0'))
    chosen = ("VAR focusStore = TOPN(1, VALUES('Cửa hàng'[Cửa hàng]), "
              "CALCULATE([Doanh thu], ALLSELECTED('Nhà cung cấp')), DESC, "
              "'Cửa hàng'[Cửa hàng], ASC) RETURN ")
    for _, name, _, fmt in bi.MEASURES.copy():
        if name in ('Doanh thu', 'Biên bán – mua', 'Vòng quay tồn (quy năm)', 'SL bán', 'Doanh thu Top 5'):
            bi.MEASURES.append(('Bản đồ', 'CH · ' + name, chosen + f'CALCULATE([{name}], focusStore)', fmt))
    bi.MEASURES.append(('Bản đồ', 'Tên cửa hàng', chosen +
                        """CALCULATE(SELECTEDVALUE('Cửa hàng'[Cửa hàng]) & " · " & SELECTEDVALUE('Cửa hàng'[Thành phố]), focusStore)""", 'General'))


def generate(directory: Path):
    directory.mkdir(parents=True, exist_ok=False)
    name = 'VPA_OLAP_2024'
    with patch.multiple(bi, OUT=directory, NAME=name,
                        C=dict(bi.C, page='#ECF0F2', ink=INK, line='#DDE5E9'),
                        SM=directory / f'{name}.SemanticModel',
                        RP=directory / f'{name}.Report', MEASURES=bi.MEASURES.copy()):
        _build()


def _build():
    add_analytics()
    bi.build_model()
    d = bi.SM / 'definition'
    name = 'Lọc cảnh báo'
    bi.write(d / 'tables' / f'{name}.tmdl', bi.table(name, [
        bi.col(name, name, 'string', source='[Value]'),
        f"\tpartition '{name}' = calculated\n\t\tmode: import\n"
        '\t\tsource = {"Cần chú ý", "Tất cả A–B"}\n'
    ]))
    with (d / 'model.tmdl').open('a', encoding='utf-8') as model:
        model.write(f"\nref table '{name}'\n")
    from olap_pages import build_pages
    bi.build_report(build_pages(), width=1440, height=900, palette=PALETTE)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, help='New output directory')
    generate(parser.parse_args().directory.resolve())
