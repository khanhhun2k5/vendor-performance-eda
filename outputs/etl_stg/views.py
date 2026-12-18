"""Mỗi view chỉ đọc bảng CSV trong cùng tệp SQLite."""
FLAGS = {
    'begin_inventory': "trim(City)='' AS thieu_city, instr(InventoryId,'__')>0 AS loi_ma",
    'end_inventory': "trim(City)='' AS thieu_city, instr(InventoryId,'__')>0 AS loi_ma",
    'purchase_prices': """(trim(Description)='' OR trim(Size)='' OR upper(trim(Volume)) IN ('','UNKNOWN'))
        AS thieu_thuoc_tinh, trim(Price)<>'' AND CAST(Price AS NUMERIC)=0 AS gia_0""",
    'vendor_invoice': "trim(Approval)<>'' AS co_ten_duyet",
    'purchases': """instr(InventoryId,'__')>0 AS loi_ma,
        PODate>='2024-09-25' AS ky_can_doi_soat""",
    'sales': """instr(InventoryId,'__')>0 AS loi_ma,
        CAST(SalesQuantity AS INTEGER)>0 AND trim(SalesDollars)<>''
        AND CAST(SalesDollars AS NUMERIC)=0 AS ban_0""",
    'vendor_sales_summary': '1 AS chi_doi_chieu',
}

def setup(db, name, cols):
    fields = ['rowid AS row_no', 'rowid+1 AS dong_csv']
    for col in cols:
        alias = 'VendorNumber' if col == 'VendorNo' else col
        value = f"""NULLIF(trim("{col}"),'')"""
        if col == 'Volume':
            value = f"""CASE WHEN upper(trim(Volume))<>'UNKNOWN' THEN {value} END"""
        fields.append(f'{value} AS "{alias}"')
    fields.append(FLAGS[name])
    db.execute(f'CREATE VIEW stg AS SELECT {", ".join(fields)} FROM "{name}"')
    db.execute('SELECT * FROM stg LIMIT 1').fetchone()
