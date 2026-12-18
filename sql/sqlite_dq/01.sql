BEGIN;
DROP VIEW IF EXISTS ton_sach;
DROP TABLE IF EXISTS city_lookup;
CREATE TABLE city_lookup AS
WITH cities AS (
 SELECT Store, upper(trim(City)) city FROM begin_inventory
 UNION SELECT Store, upper(trim(City)) FROM end_inventory
)
SELECT Store,min(city) city FROM cities WHERE city<>'' GROUP BY Store HAVING count(*)=1;
CREATE UNIQUE INDEX city_id ON city_lookup(Store);
CREATE VIEW ton_sach AS
WITH t AS (
 SELECT rowid row_no,*,startDate ngay,'DAU' moc FROM begin_inventory
 UNION ALL SELECT rowid,*,endDate,'CUOI' FROM end_inventory
)
SELECT row_no,moc,ngay,t.Store,Brand,InventoryId,t.City AS city_goc,
 coalesce(nullif(upper(trim(t.City)),''),c.city) AS city_sach,
 trim(t.City)='' AND c.city IS NOT NULL AS da_bo_sung,cast(onHand AS INTEGER) so_du
FROM t LEFT JOIN city_lookup c USING(Store);
COMMIT;
SELECT Store,city_sach,count(*) so_dong FROM ton_sach WHERE da_bo_sung GROUP BY 1,2;
SELECT count(*) cap_khop, sum(b.InventoryId<>e.InventoryId) doi_ma
FROM begin_inventory b JOIN end_inventory e USING(Store,Brand);
