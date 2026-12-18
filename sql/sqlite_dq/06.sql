BEGIN;
DROP TABLE IF EXISTS cua_hang;
CREATE TABLE cua_hang AS SELECT Store,min(SalesDate) ban_dau,max(SalesDate) ban_cuoi,
 Store NOT IN ('46','81') so_sanh_nam,sum(cast(SalesQuantity AS INTEGER)) luong_ban
FROM sales GROUP BY Store;
COMMIT;
SELECT count(*) so_ch,sum(so_sanh_nam) nhom_so_sanh,sum(luong_ban) tong_ban FROM cua_hang;
SELECT * FROM cua_hang WHERE NOT so_sanh_nam;
