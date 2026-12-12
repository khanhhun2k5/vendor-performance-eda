"""Phân tích chuỗi Size → (mL mỗi chai, số chai mỗi đơn vị bán, mức tin cậy).

Quy tắc (E102–E106, E110):
- Chuẩn hóa: bỏ khoảng trắng thừa, so đơn vị không phân biệt hoa thường; luôn giữ Size gốc.
- 'Liter' = 1 000 mL (trường hợp riêng, E104).
- 'N L' ×1 000; 'N oz' ×29,5735; 'N Gal' ×3 785,41.
- 'N mL k Pk' / 'N mL k P' = lốc k chai N mL; 1 đơn vị bán = 1 lốc (§1 quy ước).
- 'k/N mL' = lốc k chai N mL (định dạng khác, tin cậy trung bình).
- 'N mL + k/' và 'N mL  k' (thiếu Pk): cấu trúc không rõ → 'verify', chỉ lấy dung tích chai chính.
- Số trơn ('25'), 'Unknown', NULL → không quy đổi.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

ML_PER = {"ml": 1.0, "l": 1000.0, "oz": 29.5735, "gal": 3785.41}
_NUM = r"(\d+(?:\.\d+)?)"


@dataclass(frozen=True)
class ParsedSize:
    raw: str | None
    norm: str | None
    ml_per_bottle: float | None
    pack: int | None
    confidence: str  # ok | special | medium | verify | missing

    @property
    def ml_per_unit(self) -> float | None:
        if self.ml_per_bottle is None or self.pack is None:
            return None
        return self.ml_per_bottle * self.pack


def normalize(raw: str | None) -> str | None:
    if raw is None or not isinstance(raw, str):  # NULL/NaN/pd.NA từ pandas
        return None
    return re.sub(r"\s+", " ", raw.strip())


def parse_size(raw: str | None) -> ParsedSize:
    n = normalize(raw)
    if n is None or n == "" or n.lower() == "unknown":
        return ParsedSize(raw if isinstance(raw, str) else None, n, None, None, "missing")
    low = n.lower()
    if low == "liter":
        return ParsedSize(raw, n, 1000.0, 1, "special")
    m = re.fullmatch(_NUM + r" ?(ml|l|oz|gal)", low)
    if m:
        return ParsedSize(raw, n, round(float(m.group(1)) * ML_PER[m.group(2)], 3), 1, "ok")
    m = re.fullmatch(_NUM + r" ?(ml|l) (\d+) ?pk?", low)
    if m:
        return ParsedSize(raw, n, round(float(m.group(1)) * ML_PER[m.group(2)], 3), int(m.group(3)), "ok")
    m = re.fullmatch(r"(\d+)/" + _NUM + r" ?(ml|l|oz)", low)
    if m:
        return ParsedSize(raw, n, round(float(m.group(2)) * ML_PER[m.group(3)], 3), int(m.group(1)), "medium")
    m = re.fullmatch(_NUM + r" ?(ml|l) (?:\+ ?\d+/|\d+)", low)
    if m:
        return ParsedSize(raw, n, round(float(m.group(1)) * ML_PER[m.group(2)], 3), None, "verify")
    return ParsedSize(raw, n, None, None, "verify")
