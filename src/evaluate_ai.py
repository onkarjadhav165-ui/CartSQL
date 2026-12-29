import os
import sys
import time
import duckdb

# Allow running directly with `python src\evaluate_ai.py`
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.ai_copilot import ask_copilot

TEST_CASES = [
    {
        "question": "What is the total delivered revenue?",
        "expected_sql": """
            SELECT ROUND(SUM(oi.quantity * p.selling_price * (1 - oi.discount_pct / 100.0)), 2)
            FROM orders o
            JOIN order_items oi ON o.order_id = oi.order_id
            JOIN products p ON oi.product_id = p.product_id
            WHERE o.order_status = 'Delivered'
        """,
        "type": "number",
    },
    {
        "question": "Which product category generated the highest net profit?",
        "expected_sql": """
            SELECT p.category
            FROM products p
            JOIN order_items oi ON p.product_id = oi.product_id
            JOIN orders o ON oi.order_id = o.order_id
            WHERE o.order_status = 'Delivered'
            GROUP BY p.category
            ORDER BY SUM(oi.quantity * (p.selling_price * (1 - oi.discount_pct / 100.0) - p.cost_price)) DESC
            LIMIT 1
        """,
        "type": "text",
    },
    {
        "question": "Which payment method has the highest return rate?",
        "expected_sql": """
            SELECT payment_method
            FROM orders
            GROUP BY payment_method
            ORDER BY 1.0 * SUM(CASE WHEN order_status = 'Returned' THEN 1 ELSE 0 END) / COUNT(*) DESC
            LIMIT 1
        """,
        "type": "text",
    },
    {
        "question": "Which city generated the highest delivered revenue?",
        "expected_sql": """
            SELECT c.city
            FROM customers c
            JOIN orders o ON c.customer_id = o.customer_id
            JOIN order_items oi ON o.order_id = oi.order_id
            JOIN products p ON oi.product_id = p.product_id
            WHERE o.order_status = 'Delivered'
            GROUP BY c.city
            ORDER BY SUM(oi.quantity * p.selling_price * (1 - oi.discount_pct / 100.0)) DESC
            LIMIT 1
        """,
        "type": "text",
    },
    {
        "question": "How many total orders are in the database?",
        "expected_sql": "SELECT COUNT(*) FROM orders",
        "type": "number",
    },
    {
        "question": "How many Prime customers do we have?",
        "expected_sql": "SELECT COUNT(*) FROM customers WHERE segment = 'Prime'",
        "type": "number",
    },
]


def match_result(expected_val, ai_df, check_type: str) -> bool:
    if ai_df.empty:
        return False
    first_row = ai_df.head(1).values.flatten()
    if check_type == "text":
        target = str(expected_val).strip().lower()
        return any(target in str(val).strip().lower() for val in first_row)
    else:
        target = float(expected_val)
        for val in first_row:
            try:
                num = float(val)
                if abs(num - target) <= max(1.0, abs(target) * 0.01):
                    return True
            except (ValueError, TypeError):
                continue
        return False


def main():
    api_key = os.environ.get("GEMINI_API_KEY") or input("Paste your Gemini API Key: ").strip()
    con = duckdb.connect("data/processed/ecommerce.duckdb", read_only=True)

    passed = 0
    print(f"\nRunning {len(TEST_CASES)} Text-to-SQL Evaluation Tests...\n")

    for idx, case in enumerate(TEST_CASES, 1):
        expected_val = con.execute(case["expected_sql"]).fetchone()[0]
        try:
            res = ask_copilot(case["question"], api_key, con)
            is_correct = match_result(expected_val, res["df"], case["type"])
            status = "PASS" if is_correct else "FAIL"
            if is_correct:
                passed += 1
            print(f"[{idx}/{len(TEST_CASES)}] {status} | Q: {case['question']} (Expected: {expected_val})")
        except Exception as e:
            print(f"[{idx}/{len(TEST_CASES)}] ERROR | Q: {case['question']} -> {e}")

        time.sleep(2)  # Small pause so we don't hit free-tier rate limits

    con.close()
    accuracy = round(100.0 * passed / len(TEST_CASES), 1)
    print(f"\nEvaluation Complete: {passed}/{len(TEST_CASES)} Passed ({accuracy}% Execution Accuracy)")


if __name__ == "__main__":
    main()