"""Sinh bố cục điện thoại (mobile.json) cho các trang menu của KhoDuLieu.pbix.

Chạy từ thư mục dashboard:
    python -m build.mobile_layout KhoDuLieu.pbix KhoDuLieu.moi.pbix
Ghi visuals/<id>/mobile.json cho 5 trang menu và 5 trang nền tối, giữ nguyên phần còn lại của PBIX.
"""
import json, sys, zipfile, re

SRC, DST = sys.argv[1:3]
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainerMobileState/2.11.0/schema.json"
PW = 324                 # bề rộng khung điện thoại của Power BI Desktop
M = 8                    # lề
W = PW - 2 * M           # bề rộng khối nội dung
GAP = 10
P = "Report/definition/pages/"
DATA_SKIP = {"shape", "image", "textbox", "actionButton"}

z = zipfile.ZipFile(SRC)
names = z.namelist()
order = json.loads(z.read(P + "pages.json"))["pageOrder"]


def load_page(pid):
    page = json.loads(z.read(f"{P}{pid}/page.json"))
    vs = {}
    for n in names:
        m = re.match(rf"{P}{pid}/visuals/([^/]+)/visual\.json$", n)
        if m:
            v = json.loads(z.read(n))
            vs[v["name"]] = v
    return page, vs


def vtype(v):
    return v["visual"]["visualType"] if "visual" in v else "group"


def rect(v):
    p = v["position"]
    return p["x"], p["y"], p["width"], p["height"]


def inside(c, a, tol=6):
    cx, cy, cw, ch = rect(c); ax, ay, aw, ah = rect(a)
    return cx >= ax - tol and cy >= ay - tol and cx + cw <= ax + aw + tol and cy + ch <= ay + ah + tol


def fit_child(c, a, X, Y, Wn):
    """Đặt visual con theo visual chứa nó: giữ khoảng cách dọc và kích thước nhỏ,
    kéo giãn phần tử rộng, dịch phần tử bám mép phải."""
    cx, cy, cw, ch = rect(c); ax, ay, aw, ah = rect(a)
    d = Wn - aw
    rx = cx - ax
    if cw > 0.4 * aw:
        nw = max(20, cw + d); nx = X + rx
    elif rx + cw / 2 > aw / 2:
        nw = cw; nx = X + rx + d
    else:
        nw = cw; nx = X + rx
    nx = min(max(nx, 0), PW - nw)
    return dict(x=nx, y=Y + (cy - ay), width=nw, height=ch)


SCOPE = []
DRAWER = set()


def layout(vs):
    pos = {}
    top = {k: v for k, v in vs.items() if not v.get("parentGroupName")}
    groups = {k for k, v in vs.items() if "visualGroup" in v}

    # ---- đầu trang
    head = {k: v for k, v in top.items() if rect(v)[1] < 56 and k not in groups}
    navs = sorted([v for v in head.values() if vtype(v) == "actionButton" and rect(v)[1] > 30 and rect(v)[2] < 120],
                  key=lambda v: rect(v)[0])
    SW = (PW - 12) / len(navs)
    slot = {}
    for i, v in enumerate(navs):
        slot[v["name"]] = 6 + i * SW
        pos[v["name"]] = dict(x=6 + i * SW, y=84, width=SW, height=18)

    def nearest_slot(v):
        x, _, w, _ = rect(v); c = x + w / 2
        b = min(navs, key=lambda n: abs(rect(n)[0] + rect(n)[2] / 2 - c))
        return slot[b["name"]], abs(rect(b)[0] + rect(b)[2] / 2 - c)

    for k, v in head.items():
        x, y, w, h = rect(v); t = vtype(v)
        if k in pos:
            continue
        if t == "shape" and w >= 1000:
            pos[k] = dict(x=0, y=0, width=PW, height=106)
        elif t == "textbox":
            pos[k] = dict(x=42, y=0, width=242, height=56)
        elif t == "image" and x < 30:
            pos[k] = dict(x=8, y=12, width=28, height=28)
        elif t == "image" and x > 1200:
            pos[k] = dict(x=PW - 34, y=14, width=24, height=24)
        elif t == "image":
            sx, dist = nearest_slot(v)
            if dist < 60:
                pos[k] = dict(x=sx + (SW - 22) / 2, y=60, width=22, height=22)
        elif t == "shape" and h >= 40:            # nền ô trang đang mở
            sx, _ = nearest_slot(v)
            pos[k] = dict(x=sx, y=56, width=SW, height=50)
        elif t == "shape" and h <= 4:             # gạch chân ô trang đang mở
            sx, _ = nearest_slot(v)
            pos[k] = dict(x=sx, y=103, width=SW, height=3)
        elif t == "shape" and w <= 2:             # vạch ngăn Quay lại và các trang
            pos[k] = dict(x=6 + SW, y=62, width=1, height=36)
        # nút nhãn đầu trang (rộng) không đưa lên điện thoại

    # ---- dải lọc: phễu, xóa lọc, nhãn phạm vi
    Y = 106
    strip = [v for v in top.values() if rect(v)[0] < 40 and 56 <= rect(v)[1] < 700 and v["name"] not in groups]
    for v in strip:
        x, y, w, h = rect(v)
        if vtype(v) == "shape":
            pos[v["name"]] = dict(x=0, y=Y, width=PW, height=40)
    icons = sorted([v for v in strip if vtype(v) == "image"], key=lambda v: rect(v)[1])
    for i, v in enumerate(icons):
        pos[v["name"]] = dict(x=8 + i * 30, y=Y + 9, width=22, height=22)
    foot = {k: v for k, v in top.items() if rect(v)[1] >= 700}
    scope = [v for v in foot.values() if vtype(v) == "actionButton" and rect(v)[2] > 400]
    SCOPE[:] = [v["name"] for v in scope]
    for v in scope:
        pos[v["name"]] = dict(x=8 + len(icons) * 30, y=Y, width=PW - 12 - len(icons) * 30, height=40)

    # ---- menu bộ lọc (nhóm ẩn, bật bằng bookmark)
    for g in groups:
        if vs[g].get("parentGroupName"):
            continue
        gx, gy, gw, gh = rect(vs[g])
        pos[g] = dict(x=0, y=Y, width=PW, height=gh)
        DRAWER.add(g)
        for k, v in vs.items():
            if v.get("parentGroupName") == g:
                DRAWER.add(k)
                cx, cy, cw, ch = rect(v)
                d = PW - gw
                if cw > 0.4 * gw:
                    pos[k] = dict(x=cx, y=cy, width=cw + d, height=ch)
                elif cx + cw / 2 > gw / 2:
                    pos[k] = dict(x=cx + d, y=cy, width=cw, height=ch)
                else:
                    pos[k] = dict(x=cx, y=cy, width=cw, height=ch)

    # ---- nội dung
    Y += 40 + GAP
    content = {k: v for k, v in top.items() if 56 <= rect(v)[1] < 700 and k not in pos and k not in groups
               and not (rect(v)[0] < 40)}
    containers = [v for v in content.values() if vtype(v) == "shape" and rect(v)[2] >= 200 and rect(v)[3] >= 200]
    anchors = [v for v in content.values() if vtype(v) not in DATA_SKIP]
    anchors = [a for a in anchors if not any(inside(a, c) for c in containers)] + containers
    anchors.sort(key=lambda v: (rect(v)[1], rect(v)[0]))
    kids = {a["name"]: [] for a in anchors}
    for k, v in content.items():
        if k in kids:
            continue
        own = [a for a in anchors if inside(v, a)]
        if own:
            own.sort(key=lambda a: rect(a)[2] * rect(a)[3])
            kids[own[0]["name"]].append(v)

    for a in anchors:
        t = vtype(a); ax, ay, aw, ah = rect(a)
        ch = kids[a["name"]]
        piv = [c for c in ch if vtype(c) in ("pivotTable", "tableEx")]
        if t == "shape" and piv:                 # khối bảng pivot tự chọn chiều (D4)
            sl = sorted([c for c in ch if vtype(c) == "slicer"], key=lambda c: rect(c)[0])
            btn = sorted([c for c in ch if vtype(c) == "actionButton"], key=lambda c: rect(c)[1])
            yy = Y + 6
            for b in btn:
                pos[b["name"]] = dict(x=M + 6, y=yy, width=W - 12, height=rect(b)[3]); yy += rect(b)[3] + 2
            yy += 4
            sw = (W - 12 - 2 * 6) / max(1, len(sl))
            for i, s in enumerate(sl):
                pos[s["name"]] = dict(x=M + 6 + i * (sw + 6), y=yy, width=sw, height=rect(s)[3])
            yy += (rect(sl[0])[3] if sl else 0) + 6
            for p_ in piv:
                pos[p_["name"]] = dict(x=M + 2, y=yy, width=W - 4, height=320); yy += 320
            H = yy - Y + 6
            pos[a["name"]] = dict(x=M, y=Y, width=W, height=H)
            Y += H + GAP
            continue
        if t == "cardVisual":
            H = ah
        elif t in ("pivotTable", "tableEx"):
            H = ah + 50
        elif t == "decompositionTreeVisual":
            H = 380
        elif t == "shape":
            H = ah
        else:
            H = max(ah, 280)
        pos[a["name"]] = dict(x=M, y=Y, width=W, height=H)
        for c in ch:
            pos[c["name"]] = fit_child(c, a, M, Y, W)
        Y += H + GAP

    # ---- chân trang: nguồn, biểu tượng, ngày cập nhật
    row = sorted([v for v in foot.values() if v["name"] not in pos and rect(v)[2] < 150], key=lambda v: rect(v)[0])
    x = M
    for v in row:
        w = rect(v)[2]
        pos[v["name"]] = dict(x=x, y=Y, width=w, height=18); x += w + 4
    for v in foot.values():
        if v["name"] not in pos and rect(v)[2] >= 150:
            pos[v["name"]] = dict(x=M, y=Y + 20, width=W, height=18)
    return pos


def sig(v, vs):
    p = v["position"]
    g = v.get("parentGroupName")
    gt = vtype(vs[g]) if g else ""
    return (vtype(v), round(p["x"]), round(p["y"]), round(p["width"]), round(p["height"]), bool(g))


new = {}
menu = [pid for pid in order if json.loads(z.read(f"{P}{pid}/page.json")).get("type") != "Tooltip"]
light = [pid for pid in menu if json.loads(z.read(f"{P}{pid}/page.json")).get("visibility") != "HiddenInViewMode"]
dark = [pid for pid in menu if pid not in light]
report = []
for i, lp in enumerate(light):
    _, lvs = load_page(lp)
    pos = layout(lvs)
    ontop = set(SCOPE)
    targets = [(lp, lvs, {k: k for k in lvs})]
    if i < len(dark):
        dp = dark[i]; _, dvs = load_page(dp)
        bysig = {}
        for k, v in lvs.items():
            bysig.setdefault(sig(v, lvs), []).append(k)
        mp = {}
        for k, v in dvs.items():
            cand = bysig.get(sig(v, dvs), [])
            if cand:
                mp[k] = cand.pop(0)
        targets.append((dp, dvs, mp))
    for pid, vs, mp in targets:
        n = 0
        maxz = max(v["position"].get("z", 0) for v in vs.values())
        for k, v in vs.items():
            src = mp.get(k)
            if src is None or src not in pos:
                continue
            p = dict(pos[src]); p = {kk: round(vv, 2) for kk, vv in p.items()}
            p["z"] = v["position"].get("z", 0)
            if src in ontop:
                p["z"] = maxz + 1
            elif src in DRAWER:
                p["z"] = maxz + 2 + p["z"]
            if "tabOrder" in v["position"]:
                p["tabOrder"] = v["position"]["tabOrder"]
            new[f"{P}{pid}/visuals/{k}/mobile.json"] = json.dumps({"$schema": SCHEMA, "position": p}, ensure_ascii=False, indent=2).encode("utf-8")
            n += 1
        report.append((pid, len(vs), n, max(pp["y"] + pp["height"] for pp in pos.values())))

for r in report:
    print(*r)

with zipfile.ZipFile(DST, "w", zipfile.ZIP_DEFLATED) as out:
    for info in z.infolist():
        if info.filename in new:
            continue
        b = z.read(info.filename)
        out.writestr(info.filename, b, zipfile.ZIP_STORED if info.filename == "DataModel" else zipfile.ZIP_DEFLATED)
    for n, b in new.items():
        out.writestr(n, b)
print("mobile.json:", len(new))
