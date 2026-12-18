BEGIN;
DROP TABLE IF EXISTS don;
DROP TABLE IF EXISTS ung_vien;
DROP TABLE IF EXISTS ghep;
DROP VIEW IF EXISTS ap;
CREATE TABLE don AS
SELECT PONumber po, VendorNumber ncc,min(PODate) ngay,count(distinct PODate) so_ngay,
 sum(cast(Quantity AS INTEGER)) sl,
 sum(cast(Dollars AS INTEGER)*100+cast(substr(substr(Dollars,instr(Dollars||'.','.')+1)||'00',1,2) AS INTEGER)) tien
FROM purchases GROUP BY PONumber,VendorNumber;
CREATE UNIQUE INDEX po_id ON don(po);
CREATE INDEX sig ON don(ncc,sl,tien);
CREATE TABLE ung_vien AS
SELECT d.po,h.PONumber hd,d.ngay ngay_dat,h.PODate ngay_ap FROM hoa_don h JOIN don d
 ON d.ncc=h.VendorNumber AND d.sl=h.sl AND d.tien=h.tien WHERE d.so_ngay=1;
CREATE TABLE ghep(po TEXT PRIMARY KEY,hd TEXT UNIQUE,cach TEXT);
INSERT INTO ghep SELECT po,hd,'TRUC_TIEP' FROM ung_vien WHERE po=hd AND ngay_dat=ngay_ap;
INSERT INTO ghep
SELECT po,hd,'BO_SUNG' FROM (
 SELECT *,count(*) OVER(PARTITION BY po) a,count(*) OVER(PARTITION BY hd) b
 FROM ung_vien WHERE ngay_dat=ngay_ap AND po NOT IN (SELECT po FROM ghep)
 AND hd NOT IN (SELECT hd FROM ghep)
) WHERE a=1 AND b=1;
CREATE VIEW ap AS SELECT h.*,g.po po_nhap,coalesce(g.cach,'CHO_XAC_MINH') trang_thai
FROM hoa_don h LEFT JOIN ghep g ON g.hd=h.PONumber;
COMMIT;
SELECT trang_thai,count(*) so_hd,sum(cuoc) cuoc_cent FROM ap GROUP BY 1;
SELECT * FROM ung_vien WHERE po='12311';
