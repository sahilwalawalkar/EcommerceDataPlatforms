-- ============================================================
-- OLIST E-COMMERCE BUSINESS ANALYTICS
-- PostgreSQL Data Warehouse Queries
--
-- GMV is defined as product price plus freight. It is not
-- accounting revenue.
-- ============================================================


-- ============================================================
-- QUERY 1: MONTHLY GMV TREND
-- ============================================================

SELECT
    d.year,
    d.month,
    TRIM(d.month_name) AS month_name,
    ROUND(SUM(f.total_item_value)::numeric, 2) AS total_gmv
FROM warehouse.fact_order_items AS f
JOIN warehouse.dim_date AS d
    ON f.date_key = d.date_key
WHERE f.order_status = 'delivered'
GROUP BY
    d.year,
    d.month,
    d.month_name
ORDER BY
    d.year,
    d.month;


-- ============================================================
-- QUERY 2: TOP 10 PRODUCT CATEGORIES BY GMV
-- ============================================================

SELECT
    p.product_category,
    ROUND(SUM(f.total_item_value)::numeric, 2) AS total_gmv,
    COUNT(*) AS items_sold
FROM warehouse.fact_order_items AS f
JOIN warehouse.dim_product AS p
    ON f.product_id = p.product_id
WHERE f.order_status = 'delivered'
GROUP BY
    p.product_category
ORDER BY
    total_gmv DESC
LIMIT 10;


-- ============================================================
-- QUERY 3: TOP 10 SELLERS BY GMV
-- ============================================================

SELECT
    s.seller_id,
    s.seller_city,
    s.seller_state,
    ROUND(SUM(f.total_item_value)::numeric, 2) AS total_gmv,
    COUNT(*) AS items_sold
FROM warehouse.fact_order_items AS f
JOIN warehouse.dim_seller AS s
    ON f.seller_id = s.seller_id
WHERE f.order_status = 'delivered'
GROUP BY
    s.seller_id,
    s.seller_city,
    s.seller_state
ORDER BY
    total_gmv DESC
LIMIT 10;


-- ============================================================
-- QUERY 4: OVERALL BUSINESS KPIs
-- ============================================================

SELECT
    COUNT(DISTINCT order_id) AS total_orders,
    COUNT(DISTINCT customer_unique_id) AS unique_customers,
    COUNT(*) AS total_items_sold,
    ROUND(SUM(total_item_value)::numeric, 2) AS total_gmv,
    ROUND(AVG(total_item_value)::numeric, 2) AS average_item_gmv
FROM warehouse.fact_order_items
WHERE order_status = 'delivered';
