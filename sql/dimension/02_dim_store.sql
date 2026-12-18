CREATE TABLE dim_store (
 store_key INTEGER PRIMARY KEY, Store INTEGER NOT NULL UNIQUE,
 city TEXT NOT NULL, ban_dau TEXT NOT NULL, ban_cuoi TEXT NOT NULL,
 so_sanh_nam INTEGER NOT NULL CHECK(so_sanh_nam IN (0,1))
);
INSERT INTO dim_store
SELECT row_number() OVER (ORDER BY c.Store), c.Store, l.city,
 c.ban_dau,c.ban_cuoi,c.so_sanh_nam
FROM stg.cua_hang c LEFT JOIN stg.city_lookup l USING(Store);
