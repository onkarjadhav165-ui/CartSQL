import pandas as pd


def get_kpis(con) -> dict:
    query = """
    WITH order_totals AS (
        SELECT
            o.order_id,
            o.order_status,
            o.customer_rating,
            COALESCE(SUM(oi.quantity * p.selling_price * (1 - oi.discount_pct / 100.0)), 0) AS order_value
        FROM orders o
        LEFT JOIN order_items oi ON o.order_id = oi.order_id
        LEFT JOIN products p ON oi.product_id = p.product_id
        GROUP BY o.order_id, o.order_status, o.customer_rating
    )
    SELECT
        ROUND(SUM(CASE WHEN order_status = 'Delivered' THEN order_value ELSE 0 END), 2) AS total_revenue,
        COUNT(*) AS total_orders,
        ROUND(100.0 * SUM(CASE WHEN order_status = 'Returned' THEN 1 ELSE 0 END) / COUNT(*), 2) AS return_rate_pct,
        ROUND(AVG(CASE WHEN order_status = 'Delivered' THEN order_value END), 2) AS avg_order_value,
        ROUND(AVG(customer_rating), 2) AS avg_rating
    FROM order_totals
    """
    return con.execute(query).fetchdf().iloc[0].to_dict()


def get_monthly_revenue(con) -> pd.DataFrame:
    query = """
    SELECT
        DATE_TRUNC('month', o.order_date) AS month,
        ROUND(SUM(oi.quantity * p.selling_price * (1 - oi.discount_pct / 100.0)), 2) AS revenue,
        COUNT(DISTINCT o.order_id) AS orders
    FROM orders o
    JOIN order_items oi ON o.order_id = oi.order_id
    JOIN products p ON oi.product_id = p.product_id
    WHERE o.order_status = 'Delivered'
    GROUP BY 1
    ORDER BY 1
    """
    return con.execute(query).fetchdf()


def get_category_performance(con) -> pd.DataFrame:
    query = """
    SELECT
        p.category,
        ROUND(SUM(CASE WHEN o.order_status = 'Delivered'
            THEN oi.quantity * p.selling_price * (1 - oi.discount_pct / 100.0) ELSE 0 END), 2) AS revenue,
        ROUND(SUM(CASE WHEN o.order_status = 'Delivered'
            THEN oi.quantity * (p.selling_price * (1 - oi.discount_pct / 100.0) - p.cost_price) ELSE 0 END), 2) AS profit,
        ROUND(100.0 * COUNT(DISTINCT CASE WHEN o.order_status = 'Returned' THEN o.order_id END)
            / COUNT(DISTINCT o.order_id), 2) AS return_rate_pct
    FROM products p
    JOIN order_items oi ON p.product_id = oi.product_id
    JOIN orders o ON oi.order_id = o.order_id
    GROUP BY p.category
    ORDER BY revenue DESC
    """
    return con.execute(query).fetchdf()


def get_return_by_payment(con) -> pd.DataFrame:
    query = """
    SELECT
        payment_method,
        COUNT(*) AS total_orders,
        SUM(CASE WHEN order_status = 'Returned' THEN 1 ELSE 0 END) AS returned_orders,
        ROUND(100.0 * SUM(CASE WHEN order_status = 'Returned' THEN 1 ELSE 0 END) / COUNT(*), 2) AS return_rate_pct
    FROM orders
    GROUP BY payment_method
    ORDER BY return_rate_pct DESC
    """
    return con.execute(query).fetchdf()


def get_delivery_vs_rating(con) -> pd.DataFrame:
    query = """
    SELECT
        CASE
            WHEN delivery_days <= 3 THEN '1. Fast (1-3 days)'
            WHEN delivery_days <= 6 THEN '2. Normal (4-6 days)'
            ELSE '3. Late (7+ days)'
        END AS delivery_speed,
        COUNT(*) AS rated_orders,
        ROUND(AVG(customer_rating), 2) AS avg_rating
    FROM orders
    WHERE delivery_days IS NOT NULL AND customer_rating IS NOT NULL
    GROUP BY 1
    ORDER BY 1
    """
    return con.execute(query).fetchdf()


def get_top_cities(con) -> pd.DataFrame:
    query = """
    SELECT
        c.city,
        COUNT(DISTINCT o.order_id) AS delivered_orders,
        ROUND(SUM(oi.quantity * p.selling_price * (1 - oi.discount_pct / 100.0)), 2) AS revenue
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id
    JOIN order_items oi ON o.order_id = oi.order_id
    JOIN products p ON oi.product_id = p.product_id
    WHERE o.order_status = 'Delivered'
    GROUP BY c.city
    ORDER BY revenue DESC
    """
    return con.execute(query).fetchdf()