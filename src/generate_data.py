import os
import random
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

# Set seeds so everyone gets the exact same reproducible dataset
random.seed(42)
np.random.seed(42)

os.makedirs("data/raw", exist_ok=True)

# ---------------------------------------------------------
# 1. Generate Customers Table (with messy cities & dupes)
# ---------------------------------------------------------
cities = [
    "Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Pune",
    "Chennai", "Kolkata", "Ahmedabad", "Jaipur", "Lucknow"
]
segments = ["Regular", "Prime", "New"]

customers = []
for i in range(1, 1501):
    city = random.choice(cities)
    # Inject messy whitespace / missing values
    r = random.random()
    if r < 0.04:
        city = None
    elif r < 0.12:
        city = f" {city.lower()} "

    signup_dt = datetime(2025, 1, 1) + timedelta(days=random.randint(0, 364))
    customers.append({
        "customer_id": f"CUST_{i:04d}",
        "city": city,
        "segment": random.choices(segments, weights=[0.55, 0.30, 0.15])[0],
        "signup_date": signup_dt.strftime("%Y-%m-%d")
    })

customers_df = pd.DataFrame(customers)
# Inject 30 duplicate customer rows
customers_df = pd.concat([customers_df, customers_df.sample(30, random_state=42)], ignore_index=True)
customers_df.to_csv("data/raw/customers.csv", index=False)

# ---------------------------------------------------------
# 2. Generate Products Table (with messy categories & bad prices)
# ---------------------------------------------------------
categories = {
    "Electronics": ["Wireless Earbuds", "Smartwatch", "USB-C Hub", "Bluetooth Speaker", "Power Bank"],
    "Fashion": ["Denim Jacket", "Running Shoes", "Cotton Kurta", "Backpack", "Sunglasses"],
    "Home & Kitchen": ["Air Fryer", "Coffee Maker", "Ceramic Mug Set", "Desk Lamp", "Water Bottle"],
    "Beauty": ["Face Serum", "Sunscreen SPF 50", "Hair Dryer", "Beard Trimmer", "Moisturizer"],
    "Sports": ["Yoga Mat", "Dumbbell Set", "Cricket Bat", "Resistance Bands", "Skipping Rope"]
}

products = []
prod_idx = 1
for cat, items in categories.items():
    for item in items:
        for variant in ["Standard", "Pro"]:
            cost = round(random.uniform(200, 3500), 2)
            price = round(cost * random.uniform(1.25, 1.85), 2)

            # Inject messy category casing/spaces
            cat_val = f" {cat.lower()} " if random.random() < 0.15 else cat

            products.append({
                "product_id": f"PROD_{prod_idx:03d}",
                "product_name": f"{item} ({variant})",
                "category": cat_val,
                "cost_price": cost,
                "selling_price": price
            })
            prod_idx += 1

products_df = pd.DataFrame(products)
# Inject 2 corrupted negative prices
products_df.loc[4, "selling_price"] = -499.0
products_df.loc[19, "selling_price"] = -120.0
products_df.to_csv("data/raw/products.csv", index=False)

# ---------------------------------------------------------
# 3. Generate Orders Table (with real business patterns + bugs)
# ---------------------------------------------------------
payment_methods = ["UPI", "Credit Card", "COD", "Debit Card"]
orders = []
start_2026 = datetime(2026, 1, 1)

for i in range(1, 8001):
    cust_id = f"CUST_{random.randint(1, 1500):04d}"
    order_dt = start_2026 + timedelta(days=random.randint(0, 360))
    payment = random.choices(payment_methods, weights=[0.45, 0.20, 0.25, 0.10])[0]

    # Realistic business pattern: COD has a higher return rate than prepaid
    if payment == "COD":
        status = random.choices(["Delivered", "Returned", "Cancelled"], weights=[0.64, 0.24, 0.12])[0]
    else:
        status = random.choices(["Delivered", "Returned", "Cancelled"], weights=[0.85, 0.08, 0.07])[0]

    delivery_days = random.randint(2, 10)
    delivery_dt = order_dt + timedelta(days=delivery_days)

    # Inject mixed date formats (12% DD/MM/YYYY instead of YYYY-MM-DD)
    order_date_str = order_dt.strftime("%d/%m/%Y") if random.random() < 0.12 else order_dt.strftime("%Y-%m-%d")

    # Cancelled orders have no delivery date; 3% missing randomly
    if status == "Cancelled" or random.random() < 0.03:
        delivery_date_str = None
    else:
        delivery_date_str = delivery_dt.strftime("%Y-%m-%d")

    # Realistic business pattern: Late deliveries (>6 days) cause lower ratings
    if status == "Cancelled" or random.random() < 0.15:
        rating = None
    elif delivery_days > 6:
        rating = random.choices([1, 2, 3, 4, 5], weights=[0.30, 0.30, 0.20, 0.15, 0.05])[0]
    else:
        rating = random.choices([1, 2, 3, 4, 5], weights=[0.03, 0.05, 0.12, 0.35, 0.45])[0]

    orders.append({
        "order_id": f"ORD_{i:05d}",
        "customer_id": cust_id,
        "order_date": order_date_str,
        "delivery_date": delivery_date_str,
        "order_status": status,
        "payment_method": payment,
        "customer_rating": rating
    })

orders_df = pd.DataFrame(orders)
# Inject 60 duplicate order rows
orders_df = pd.concat([orders_df, orders_df.sample(60, random_state=42)], ignore_index=True)
orders_df.to_csv("data/raw/orders.csv", index=False)

# ---------------------------------------------------------
# 4. Generate Order Items Table (with bad quantities & dupes)
# ---------------------------------------------------------
order_items = []
item_idx = 1
total_products = len(products_df)

for i in range(1, 8001):
    order_id = f"ORD_{i:05d}"
    num_items = random.choices([1, 2, 3], weights=[0.65, 0.25, 0.10])[0]
    chosen_prods = random.sample(range(1, total_products + 1), num_items)

    for p_id in chosen_prods:
        qty = random.choices([1, 2, 3], weights=[0.75, 0.20, 0.05])[0]
        discount = random.choices([0, 5, 10, 15, 20], weights=[0.50, 0.20, 0.15, 0.10, 0.05])[0]
        order_items.append({
            "order_item_id": f"ITEM_{item_idx:05d}",
            "order_id": order_id,
            "product_id": f"PROD_{p_id:03d}",
            "quantity": qty,
            "discount_pct": discount
        })
        item_idx += 1

items_df = pd.DataFrame(order_items)
# Inject bad quantities (0 or negative)
items_df.loc[10, "quantity"] = 0
items_df.loc[55, "quantity"] = -2
items_df.loc[120, "quantity"] = 0

# Inject 80 duplicate rows
items_df = pd.concat([items_df, items_df.sample(80, random_state=42)], ignore_index=True)
items_df.to_csv("data/raw/order_items.csv", index=False)

print("Data generated successfully in data/raw/!")
print(f"Customers: {len(customers_df)} rows")
print(f"Products: {len(products_df)} rows")
print(f"Orders: {len(orders_df)} rows")
print(f"Order Items: {len(items_df)} rows")