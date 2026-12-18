CREATE TEMP TABLE ket_qua(kiem_tra TEXT,thuc_te INTEGER NOT NULL,moc INTEGER);
INSERT INTO ket_qua VALUES
('DQ01 city',(SELECT count(*) FROM ton_sach WHERE da_bo_sung AND city_sach='TYWARDREATH'),1284),
('DQ01 ma',(SELECT sum(ma_loi) FROM kq04)+1284,4785),
('DQ02 approval',(SELECT count(*) FROM hoa_don WHERE NOT co_ten_duyet),5169),
('DQ02 4202',(SELECT count(*) FROM san_pham WHERE Brand='4202' AND gia_ban IS NULL AND gia_mua='11.19'),1),
('DQ03 truc tiep',(SELECT count(*) FROM ap WHERE trang_thai='TRUC_TIEP'),4207),
('DQ03 bo sung',(SELECT count(*) FROM ap WHERE trang_thai='BO_SUNG'),197),
('DQ03 cho',(SELECT count(*) FROM ap WHERE po_nhap IS NULL),1139),
('DQ03 cent',(SELECT sum(tien) FROM don),32190076553),
('DQ03 HD',(SELECT sum(tien) FROM hoa_don),32190076553),
('DQ04 lech',(SELECT sum(lech) FROM kq04),45813),
('DQ04 dong',(SELECT sum(dong) FROM kq04),15197837),
('DQ05 NCC',(SELECT count(*) FROM ncc),132),
('DQ06 CH',(SELECT sum(so_sanh_nam) FROM cua_hang),78),
('DQ07 dong',(SELECT count(*) FROM dq07),55),
('DQ07 luong',(SELECT sum(SalesQuantity) FROM dq07),123),
('DQ08 cent',(SELECT sum(cuoc_cent) FROM cuoc_ncc),164047469),
('Ton cuoi',(SELECT sum(so_du) FROM ton_sach WHERE moc='CUOI'),4885776),
('Can doi',(SELECT sum(so_du) FROM ton_sach WHERE moc='DAU')+(SELECT sum(sl) FROM don)-(SELECT sum(luong_ban) FROM cua_hang),4885776);
SELECT *,iif(thuc_te=moc,'DAT','LECH') ket_luan FROM ket_qua;
CREATE TEMP TABLE gate(n INTEGER CHECK(n=0));
INSERT INTO gate SELECT count(*) FROM ket_qua WHERE thuc_te<>moc;
