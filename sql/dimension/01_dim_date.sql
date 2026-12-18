CREATE TABLE dim_date (
 date_key INTEGER PRIMARY KEY,
 full_date TEXT NOT NULL UNIQUE,
 year INTEGER NOT NULL, quarter INTEGER NOT NULL,
 month INTEGER NOT NULL, year_month TEXT NOT NULL, day INTEGER NOT NULL
);
WITH RECURSIVE calendar(d) AS (
 VALUES('2023-12-01')
 UNION ALL SELECT date(d,'+1 day') FROM calendar WHERE d<'2025-02-28'
)
INSERT INTO dim_date
SELECT CAST(strftime('%Y%m%d',d) AS INTEGER), d, strftime('%Y',d),
 (CAST(strftime('%m',d) AS INTEGER)-1)/3+1, strftime('%m',d),
 substr(d,1,7),strftime('%d',d)
FROM calendar;
