-- ==========================================
-- Q1: Collected orders and revenue per parlour
-- ==========================================

SELECT
    p.id,
    p.name,
    COUNT(o.id) AS collected_orders,
    SUM(o.total_inr) AS collected_revenue
FROM parlours p
INNER JOIN orders o
    ON p.id = o.parlour_id
WHERE o.status = 'collected'
GROUP BY p.id, p.name
ORDER BY collected_revenue DESC;


-- ==========================================
-- Q2: Parlours with revenue greater than 20000
-- ==========================================

SELECT
    p.id,
    p.name,
    COUNT(o.id) AS collected_orders,
    SUM(o.total_inr) AS collected_revenue
FROM parlours p
INNER JOIN orders o
    ON p.id = o.parlour_id
WHERE o.status = 'collected'
GROUP BY p.id, p.name
HAVING SUM(o.total_inr) > 20000
ORDER BY collected_revenue DESC;


-- ==========================================
-- Q3a: Parlours without any orders
-- ==========================================

SELECT
    p.id,
    p.name,
    COUNT(o.id) AS order_count,
    COUNT(*) AS total_rows
FROM parlours p
LEFT JOIN orders o
    ON p.id = o.parlour_id
WHERE o.id IS NULL
GROUP BY p.id, p.name;


-- ==========================================
-- Q3b: Products never ordered
-- ==========================================

SELECT
    p.id,
    p.name
FROM products p
LEFT JOIN order_items oi
    ON p.id = oi.product_id
WHERE oi.product_id IS NULL
ORDER BY p.id;


-- ==========================================
-- Q4: Top five customers by total spending
-- ==========================================

SELECT
    u.id,
    u.full_name,
    COUNT(o.id) AS total_orders,
    SUM(o.total_inr) AS total_spent,
    ROUND(AVG(o.total_inr), 1) AS average_order_value
FROM users u
INNER JOIN orders o
    ON u.id = o.customer_id
WHERE o.status = 'collected'
GROUP BY u.id, u.full_name
ORDER BY total_spent DESC, u.id
LIMIT 5;


-- ==========================================
-- Q5: Top three products by units sold
-- ==========================================

SELECT
    p.id,
    p.name,
    SUM(oi.quantity) AS units_sold
FROM products p
INNER JOIN order_items oi
    ON p.id = oi.product_id
INNER JOIN orders o
    ON oi.order_id = o.id
WHERE o.status = 'collected'
GROUP BY p.id, p.name
ORDER BY units_sold DESC, p.id
LIMIT 3;