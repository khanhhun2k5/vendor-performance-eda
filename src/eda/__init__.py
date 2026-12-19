"""Khám phá dữ liệu (EDA) cho kho dữ liệu bán hàng và tồn kho.

Trình tự bám theo notebooks/EDA.ipynb (các hình quy trình đã chốt):

1. Chất lượng dữ liệu
   1.1 Dữ liệu thiếu ............ :mod:`eda.quality.missing`
   1.2 Kiểu dữ liệu ............. :mod:`eda.quality.types`
   1.3 Định dạng ................ :mod:`eda.quality.formats`
   1.4 Giá trị hợp lệ ........... :mod:`eda.quality.rules` (column screens)
   1.5 Tính nhất quán ........... :mod:`eda.quality.rules` (business rule screens)
   1.6 Liên kết và đối soát ..... :mod:`eda.quality.linkage` (structure screens)
   1.7 Giá trị bất thường ....... :mod:`eda.quality.outliers`
2. Phân phối ..................... :mod:`eda.distribution`
   Hình 3 đơn biến, Hình 4 nhóm/cặp biến, Hình 5 vòng đánh giá tính chuẩn.

Hình vẽ: :mod:`eda.figures`. Chạy trọn bộ: ``python -m eda``.
"""

__version__ = "0.1.0"
