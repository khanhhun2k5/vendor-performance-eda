"""Chạy schema pandera theo lô trên CSV và gom vi phạm.

Kimball (2013, ch. 19, Subsystem 4–5): mỗi screen thất bại ghi một sự kiện lỗi
(nguồn, cột, quy tắc, giá trị, dòng). Ở đây pandera thực hiện screen; hàm này chỉ
gom ``failure_cases`` của từng lô thành bảng tóm tắt + bảng sự kiện mẫu.
"""
from __future__ import annotations

from collections import defaultdict

import duckdb
import pandas as pd
import pandera.pandas as pa

from ..io import iter_batches

ROW_LEVEL = "(dòng)"   # quy tắc xét nhiều cột trên cùng một dòng
HEADER_LINES = 1   # số dòng tiêu đề CSV: dòng dữ liệu i (0-based) nằm ở dòng tệp i + 2


def run_schema(con: duckdb.DuckDBPyConnection, sql: str, schema: pa.DataFrameSchema, *,
               source: str, stage: str, batch_rows: int = 500_000,
               max_examples: int = 5) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Validate ``sql`` theo lô với ``schema`` (lazy) → (tóm tắt, sự kiện lỗi mẫu).

    Tóm tắt: số dòng vi phạm theo (cột, quy tắc). Sự kiện: tối đa ``max_examples``
    dòng mỗi quy tắc, kèm số dòng trong tệp CSV để truy vết.
    """
    n_rows = 0
    fails: dict[tuple[str, str], int] = defaultdict(int)
    events: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for batch in iter_batches(con, sql, batch_rows):
        n_rows += len(batch)
        try:
            schema.validate(batch, lazy=True)
            continue
        except pa.errors.SchemaErrors as err:
            fc = err.failure_cases
        row_level = fc["schema_context"].astype(str).eq("DataFrameSchema")
        col = fc["column"].astype("object").where(~row_level, ROW_LEVEL)
        fc = fc.assign(column=col.fillna(ROW_LEVEL).astype(str), check=fc["check"].astype(str))
        for (col, check), grp in fc.groupby(["column", "check"], sort=False):
            rows = grp["index"].dropna()
            fails[(col, check)] += int(rows.nunique()) if len(rows) else len(grp)
            room = max_examples - len(events[(col, check)])
            if room > 0:
                for _, r in grp.drop_duplicates("index").head(room).iterrows():
                    idx = r["index"]
                    events[(col, check)].append({
                        "value": None if pd.isna(r["failure_case"]) else str(r["failure_case"]),
                        "csv_line": None if pd.isna(idx) else int(idx) + HEADER_LINES + 1,
                    })
    summary = pd.DataFrame(
        [{"source": source, "stage": stage, "column": c, "check": k, "n_fail": n,
          "n_rows": n_rows, "fail_rate": n / n_rows if n_rows else float("nan")}
         for (c, k), n in fails.items()],
        columns=["source", "stage", "column", "check", "n_fail", "n_rows", "fail_rate"],
    ).sort_values("n_fail", ascending=False, ignore_index=True)
    event_rows = [{"source": source, "stage": stage, "column": c, "check": k, **e}
                  for (c, k), lst in events.items() for e in lst]
    event_df = pd.DataFrame(event_rows,
                            columns=["source", "stage", "column", "check", "value", "csv_line"])
    return summary, event_df
