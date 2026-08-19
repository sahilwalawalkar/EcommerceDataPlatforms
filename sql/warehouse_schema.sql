-- ============================================================
-- OLIST E-COMMERCE DATA WAREHOUSE
-- Star Schema Creation
-- ============================================================


-- ============================================================
-- 1. CREATE WAREHOUSE SCHEMA
-- ============================================================

CREATE SCHEMA IF NOT EXISTS warehouse;


-- ============================================================
-- 2. CUSTOMER DIMENSION
-- ============================================================

DROP TABLE IF EXISTS warehouse.dim_customer;

CREATE TABLE warehouse.dim_customer AS
SELECT DISTINCT
    customer_unique_id,
    customer_zip_code_prefix,
    customer_city,
    customer_state
FROM public.customers;


-- ============================================================
-- 3. PRODUCT DIMENSION
-- ============================================================

DROP TABLE IF EXISTS warehouse.dim_product;

CREATE TABLE warehouse.dim_product AS
SELECT
    p.product_id,

    COALESCE(
        ct.product_category_name_english,
        p.product_category_name,
        'unknown'
    ) AS product_category,

    p.product_name_lenght,
    p.product_description_lenght,
    p.product_photos_qty,
    p.product_weight_g,
    p.product_length_cm,
    p.product_height_cm,
    p.product_width_cm

FROM public.products p

LEFT JOIN public.category_translation ct
    ON p.product_category_name =
       ct.product_category_name;


-- ============================================================
-- 4. SELLER DIMENSION
-- ============================================================

DROP TABLE IF EXISTS warehouse.dim_seller;

CREATE TABLE warehouse.dim_seller AS
SELECT DISTINCT
    seller_id,
    seller_zip_code_prefix,
    seller_city,
    seller_state
FROM public.sellers;


-- ============================================================
-- 5. DATE DIMENSION
-- ============================================================

DROP TABLE IF EXISTS warehouse.dim_date;

CREATE TABLE warehouse.dim_date AS
SELECT
    d::date AS date_key,

    EXTRACT(YEAR FROM d)::int AS year,

    EXTRACT(QUARTER FROM d)::int AS quarter,

    EXTRACT(MONTH FROM d)::int AS month,

    TO_CHAR(d, 'Month') AS month_name,

    EXTRACT(DAY FROM d)::int AS day,

    EXTRACT(DOW FROM d)::int AS day_of_week,

    TO_CHAR(d, 'Day') AS day_name,

    CASE
        WHEN EXTRACT(DOW FROM d) IN (0, 6)
        THEN TRUE
        ELSE FALSE
    END AS is_weekend

FROM generate_series(

    (
        SELECT MIN(order_purchase_timestamp)::date
        FROM public.orders
    ),

    (
        SELECT MAX(order_purchase_timestamp)::date
        FROM public.orders
    ),

    interval '1 day'

) AS d;


-- ============================================================
-- 6. ORDER ITEM FACT TABLE
-- ============================================================

DROP TABLE IF EXISTS warehouse.fact_order_items;

CREATE TABLE warehouse.fact_order_items AS
SELECT
    oi.order_id,
    oi.order_item_id,

    o.customer_id,
    c.customer_unique_id,

    oi.product_id,
    oi.seller_id,

    o.order_purchase_timestamp::date AS date_key,

    o.order_status,

    oi.price,
    oi.freight_value,

    (oi.price + oi.freight_value) AS total_item_value

FROM public.order_items oi

INNER JOIN public.orders o
    ON oi.order_id = o.order_id

INNER JOIN public.customers c
    ON o.customer_id = c.customer_id;


-- ============================================================
-- 7. VALIDATE WAREHOUSE TABLES
-- ============================================================

SELECT
    'dim_customer' AS table_name,
    COUNT(*) AS row_count
FROM warehouse.dim_customer

UNION ALL

SELECT
    'dim_product',
    COUNT(*)
FROM warehouse.dim_product

UNION ALL

SELECT
    'dim_seller',
    COUNT(*)
FROM warehouse.dim_seller

UNION ALL

SELECT
    'dim_date',
    COUNT(*)
FROM warehouse.dim_date

UNION ALL

SELECT
    'fact_order_items',
    COUNT(*)
FROM warehouse.fact_order_items

ORDER BY table_name;