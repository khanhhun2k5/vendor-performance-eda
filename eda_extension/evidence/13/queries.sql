-- Nhóm 13, run R20261213-031930. Mỗi khối là truy vấn tái lập cho mục ghi ở dòng tag.

-- [E241-E246]

    WITH ids AS (SELECT InventoryId FROM begin_inventory UNION SELECT InventoryId FROM end_inventory
                 UNION SELECT InventoryId FROM purchases UNION SELECT InventoryId FROM sales),
         b AS (SELECT InventoryId, onHand b_on FROM begin_inventory),
         e AS (SELECT InventoryId, onHand e_on FROM end_inventory),
         p AS (SELECT InventoryId, sum(Quantity) recv, sum(Quantity) FILTER (WHERE ReceivingDate='2024-01-01') recv_0101,
                      sum(Quantity) FILTER (WHERE ReceivingDate='2024-12-31') recv_1231, any_value(Store) p_store, any_value(Brand) p_brand FROM purchases GROUP BY 1),
         s AS (SELECT InventoryId, sum(SalesQuantity) sold, sum(SalesQuantity) FILTER (WHERE SalesDate='2024-01-01') sold_0101,
                      sum(SalesQuantity) FILTER (WHERE SalesDate='2024-12-31') sold_1231, any_value(Store) s_store, any_value(Brand) s_brand FROM sales GROUP BY 1)
    SELECT ids.InventoryId,
           try_cast(regexp_extract(ids.InventoryId,'^([0-9]+)_',1) AS BIGINT) Store,
           try_cast(regexp_extract(ids.InventoryId,'_([0-9]+)$',1) AS BIGINT) Brand,
           b.b_on, e.e_on, p.recv, p.recv_0101, p.recv_1231, s.sold, s.sold_0101, s.sold_1231,
           b.InventoryId IS NOT NULL in_begin, e.InventoryId IS NOT NULL in_end, p.InventoryId IS NOT NULL in_purch, s.InventoryId IS NOT NULL in_sales
    FROM ids LEFT JOIN b USING(InventoryId) LEFT JOIN e USING(InventoryId) LEFT JOIN p USING(InventoryId) LEFT JOIN s USING(InventoryId);
