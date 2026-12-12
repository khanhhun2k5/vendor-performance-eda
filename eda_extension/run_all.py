"""Chạy các nhóm kiểm tra của docs/CHECKLIST_EDA_400.md và cập nhật tiến độ.

    python eda_extension/run_all.py              # chạy mọi nhóm 01–20
    python eda_extension/run_all.py 3 4 5        # chỉ chạy nhóm 3, 4, 5
    python eda_extension/run_all.py --reload     # nạp lại CSV vào work/vpa.duckdb trước

Mỗi nhóm là eda_extension/groups/gNN.py với hàm run(ctx). Kết quả:
- evidence/NN/*  : bảng, biểu đồ, ghi chú, queries.sql
- progress.csv   : một dòng mỗi mã E001–E400
- docs/CHECKLIST_EDA_400.md : [x] chỉ cho DONE, kèm trạng thái và đường dẫn bằng chứng
"""
from __future__ import annotations

import csv
import importlib
import json
import re
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import load  # noqa: E402
from lib.common import CHECKLIST, EVID, EXT, PROGRESS, Ctx, Item, connect, write_progress  # noqa: E402

MARK = " ⟶ "


def run_groups(groups: list[int], run_id: str) -> list[Item]:
    allitems: list[Item] = []
    for g in groups:
        mod = importlib.import_module(f"groups.g{g:02d}")
        con = connect(read_only=getattr(mod, "WRITES", False) is False)
        ctx = Ctx(g, con, run_id)
        t0 = time.perf_counter()
        try:
            mod.run(ctx)
        except Exception:  # nhóm lỗi: ghi BLOCKED cho các mục chưa có kết quả, chạy tiếp nhóm khác
            err = traceback.format_exc()
            (ctx.dir / "error.log").write_text(err, encoding="utf-8")
            print(err, flush=True)
            done = {i.id for i in ctx.items}
            for n in range((g - 1) * 20 + 1, g * 20 + 1):
                k = f"E{n:03d}"
                if k not in done:
                    ctx.add(k, "BLOCKED", method="lỗi thực thi nhóm", observed=next((ln for ln in reversed(err.strip().splitlines()) if ("Error" in ln or "Exception" in ln) and not ln.startswith(" ")), err.strip().splitlines()[-1])[:200],
                            evidence=Ctx.rel(ctx.dir / "error.log"), next_action="sửa lỗi script rồi chạy lại nhóm")
        finally:
            if ctx.queries:
                ctx.flush_queries()
            if ctx.figures:
                (ctx.dir / "figures.json").write_text(json.dumps(ctx.figures, indent=2, ensure_ascii=False), encoding="utf-8")
            con.close()
        ids = [i.id for i in ctx.items]
        exp = [f"E{n:03d}" for n in range((g - 1) * 20 + 1, g * 20 + 1)]
        missing = sorted(set(exp) - set(ids))
        assert not missing, f"nhóm {g} thiếu {missing}"
        st = {s: sum(i.status == s for i in ctx.items) for s in ("DONE", "BLOCKED", "NA", "TODO")}
        print(f"[nhóm {g:02d}] {time.perf_counter() - t0:.1f}s {st}", flush=True)
        write_progress(ctx.items)
        allitems += ctx.items
    return allitems


def read_progress() -> dict[str, dict]:
    with open(PROGRESS, encoding="utf-8", newline="") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def first_evidence(ev: str) -> str:
    return ev.split(";")[0].strip()


def update_checklist() -> dict:
    prog = read_progress()
    text = CHECKLIST.read_text(encoding="utf-8")
    out = []
    pat = re.compile(r"^- \[( |x)\] (E\d{3}) · (.*)$")
    for line in text.splitlines():
        m = pat.match(line)
        if not m:
            out.append(line)
            continue
        k, body = m.group(2), m.group(3).split(MARK)[0]
        r = prog.get(k, {"status": "TODO"})
        st = r["status"]
        box = "x" if st == "DONE" else " "
        suffix = ""
        if st != "TODO":
            ev = first_evidence(r.get("evidence", ""))
            link = f" · [bằng chứng](../eda_extension/{ev})" if ev else ""
            why = ""
            if st in ("BLOCKED", "NA"):
                why = f": {r.get('next_action') or r.get('observed')}"[:220]
            suffix = f"{MARK}**{st}**{link}{why}"
        out.append(f"- [{box}] {k} · {body}{suffix}")
    text = "\n".join(out) + "\n"
    # khối tổng hợp tiến độ
    counts = {s: sum(1 for r in prog.values() if r["status"] == s) for s in ("DONE", "BLOCKED", "NA", "RUNNING", "TODO")}
    per = []
    for g in range(1, 21):
        ks = [f"E{n:03d}" for n in range((g - 1) * 20 + 1, g * 20 + 1)]
        d = sum(prog[k]["status"] == "DONE" for k in ks)
        b = [k for k in ks if prog[k]["status"] == "BLOCKED"]
        na = [k for k in ks if prog[k]["status"] == "NA"]
        nxt = next((k for k in ks if prog[k]["status"] in ("TODO", "RUNNING")), "—")
        per.append(f"| {g:02d} | {d}/20 | {', '.join(b) or '—'} | {', '.join(na) or '—'} | {nxt} |")
    block = (
        "<!-- PROGRESS:START -->\n## Tiến độ thực thi\n\n"
        f"Cập nhật tự động bởi `eda_extension/run_all.py` lúc {datetime.now():%Y-%m-%d %H:%M}. "
        f"Nhật ký chi tiết: [eda_extension/progress.csv](../eda_extension/progress.csv).\n\n"
        f"**DONE {counts['DONE']} · BLOCKED {counts['BLOCKED']} · NA {counts['NA']} · TODO {counts['TODO']}**\n\n"
        "| Nhóm | DONE | BLOCKED | NA | Mã tiếp theo |\n|---|---|---|---|---|\n" + "\n".join(per) +
        "\n<!-- PROGRESS:END -->"
    )
    if "<!-- PROGRESS:START -->" in text:
        text = re.sub(r"<!-- PROGRESS:START -->.*?<!-- PROGRESS:END -->", block, text, flags=re.S)
    else:
        text = text.replace("## Lệnh khởi động cho Claude", block + "\n\n## Lệnh khởi động cho Claude", 1)
    CHECKLIST.write_text(text, encoding="utf-8")
    return counts


def main(argv: list[str]) -> None:
    if "--reload" in argv:
        load.build(force=True)
    else:
        load.build()
    groups = [int(a) for a in argv if a.isdigit()] or list(range(1, 21))
    run_id = datetime.now().strftime("R%Y%m%d-%H%M%S")
    t0 = time.perf_counter()
    run_groups(groups, run_id)
    counts = update_checklist()
    manifest = EXT / "run_manifest.json"
    hist = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else []
    hist.append({"run_id": run_id, "groups": groups, "seconds": round(time.perf_counter() - t0, 1), "counts": counts})
    manifest.write_text(json.dumps(hist, indent=2, ensure_ascii=False), encoding="utf-8")
    print(counts)


if __name__ == "__main__":
    main(sys.argv[1:])
