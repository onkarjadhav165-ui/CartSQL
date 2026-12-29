import os
import duckdb
import pandas as pd

os.makedirs("data/processed", exist_ok=True)
print("Starting ETL Pipeline...\n")

# ---------------------------------------------------------
# 1. EXTRACT: Load raw messy CSV files
# ---------------------------------------------------------
customers = pd.read_csv("data/raw/customers.csv")
products = pd.read_csv("data/raw/products.csv")
orders = pd.read_csv("data/raw/orders.csv")
order_items = pd.read_csv("data/raw/order_items.csv")

# ---------------------------------------------------------
# 2. TRANSFORM: Clean and standardize each table
# ---------------------------------------------------------

# Clean Customers
raw_cust = len(customers)
customers = customers.drop_duplicates(subset=["customer_id"]).copy()
customers["city"] = customers["city"].fillna("Unknown").str.strip().str.title()
customers["signup_date"] = pd.to_datetime(customers["signup_date"])
print(f"Customers:   {raw_cust} -> {len(customers)} rows (removed duplicates, fixed cities)")

# Clean Products
raw_prod = len(products)
products["category"] = products["category"].str.strip().str.title()
products = products[products["selling_price"] > 0].copy()
print(f"Products:    {raw_prod} -> {len(products)} rows (fixed categories, dropped negative prices)")

# Clean Orders
raw_ord = len(orders)
orders = orders.drop_duplicates(subset=["order_id"]).copy()
orders["order_date"] = pd.to_datetime(orders["order_date"], format="mixed", dayfirst=True)
orders["delivery_date"] = pd.to_datetime(orders["delivery_date"], errors="coerce")
orders["delivery_days"] = (orders["delivery_date"] - orders["order_date"]).dt.days
print(f"Orders:      {raw_ord} -> {len(orders)} rows (removed duplicates, standardized dates)")

# Clean Order Items (and enforce referential integrity)
raw_items = len(order_items)
order_items = order_items.drop_duplicates(subset=["order_item_id"]).copy()
order_items = order_items[order_items["quantity"] > 0].copy()
order_items = order_items[
    order_items["product_id"].isin(products["product_id"]) &
    order_items["order_id"].isin(orders["order_id"])
].copy()
print(f"Order Items: {raw_items} -> {len(order_items)} rows (removed duplicates, bad quantities & orphan items)")

# ---------------------------------------------------------
# 3. LOAD: Save clean CSVs & load into DuckDB SQL Database
# ---------------------------------------------------------
customers.to_csv("data/processed/customers.csv", index=False)
products.to_csv("data/processed/products.csv", index=False)
orders.to_csv("data/processed/orders.csv", index=False)
order_items.to_csv("data/processed/order_items.csv", index=False)

db_path = "data/processed/ecommerce.duckdb"
con = duckdb.connect(db_path)

con.execute("""
    CREATE OR REPLACE TABLE customers AS
    SELECT customer_id, city, segment, CAST(signup_date AS DATE) AS signup_date
    FROM customers
""")

con.execute("""
    CREATE OR REPLACE TABLE products AS
    SELECT product_id, product_name, category, cost_price, selling_price
    FROM products
""")

con.execute("""
    CREATE OR REPLACE TABLE orders AS
    SELECT
        order_id,
        customer_id,
        CAST(order_date AS DATE) AS order_date,
        CAST(delivery_date AS DATE) AS delivery_date,
        order_status,
        payment_method,
        CAST(customer_rating AS INTEGER) AS customer_rating,
        CAST(delivery_days AS INTEGER) AS delivery_days
    FROM orders
""")

con.execute("""
    CREATE OR REPLACE TABLE order_items AS
    SELECT order_item_id, order_id, product_id, quantity, discount_pct
    FROM order_items
""")

# Quick SQL test query to verify the database works
check = con.execute("""
    SELECT
        COUNT(DISTINCT o.order_id) AS delivered_orders,
        ROUND(SUM(oi.quantity * p.selling_price * (1 - oi.discount_pct / 100.0)), 2) AS total_revenue
    FROM orders o
    JOIN order_items oi ON o.order_id = oi.order_id
    JOIN products p ON oi.product_id = p.product_id
    WHERE o.order_status = 'Delivered'
""").fetchone()

con.close()

print(f"\nSQL Database created at: {db_path}")
print(f"SQL Check -> Delivered Orders: {check[0]} | Revenue: INR {check[1]:,.2f}")