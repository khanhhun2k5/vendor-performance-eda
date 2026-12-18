"""Chạy các phép đo nguồn, không ghi dữ liệu vào kho."""
from pathlib import Path
import os

import duckdb

script = Path(__file__).resolve()
if __name__ == "__main__":
    os.chdir(script.parents[2])
    with duckdb.connect(":memory:") as db:
        for statement in db.extract_statements(script.with_name("doi_soat_nguon.sql").read_text(encoding="utf-8")):
            result = db.execute(statement)
            if statement.type == duckdb.StatementType.SELECT:
                print(" | ".join(column[0] for column in result.description))
                for row in result.fetchall():
                    print(" | ".join(map(str, row)))
