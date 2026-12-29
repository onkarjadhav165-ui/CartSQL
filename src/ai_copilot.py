import re
import duckdb
from google import genai
from google.genai import types

# Fast, free-tier Gemini model optimized for low-latency apps
MODEL_NAME = "gemini-3.5-flash-lite"

# Semantic Layer: Tell the AI our exact tables, columns, and business formulas
SCHEMA_CONTEXT = """
You are an expert DuckDB SQL data analyst for an Indian e-commerce company.
Write ONLY valid DuckDB SQL queries using these 4 tables:

1. customers (customer_id VARCHAR, city VARCHAR, segment VARCHAR, signup_date DATE)
   - segment values: 'Regular', 'Prime', 'New'
2. products (product_id VARCHAR, product_name VARCHAR, category VARCHAR, cost_price DOUBLE, selling_price DOUBLE)
   - category values: 'Electronics', 'Fashion', 'Home & Kitchen', 'Beauty', 'Sports'
3. orders (order_id VARCHAR, customer_id VARCHAR, order_date DATE, delivery_date DATE, order_status VARCHAR, payment_method VARCHAR, customer_rating INTEGER, delivery_days INTEGER)
   - order_status values: 'Delivered', 'Returned', 'Cancelled'
   - payment_method values: 'UPI', 'Credit Card', 'COD', 'Debit Card'
   - All orders are in year 2026.
4. order_items (order_item_id VARCHAR, order_id VARCHAR, product_id VARCHAR, quantity INTEGER, discount_pct INTEGER)

Business Rules:
- Revenue of an item = oi.quantity * p.selling_price * (1 - oi.discount_pct / 100.0)
- Profit of an item = oi.quantity * (p.selling_price * (1 - oi.discount_pct / 100.0) - p.cost_price)
- Unless the user asks about returned/cancelled orders, calculate revenue/profit ONLY for order_status = 'Delivered'.
- Return ONLY the raw SQL query with no markdown, no explanation, and no backticks.
"""


def clean_sql(raw_text: str) -> str:
    """Remove markdown code fences if the AI adds them."""
    cleaned = re.sub(r"```sql|```", "", raw_text, flags=re.IGNORECASE).strip()
    return cleaned.rstrip(";")


def is_safe_sql(sql: str) -> bool:
    """Guardrail: Allow ONLY a single read-only SELECT or WITH query."""
    cleaned = sql.strip()
    if ";" in cleaned:
        return False

    upper_sql = cleaned.upper()
    if not (upper_sql.startswith("SELECT") or upper_sql.startswith("WITH")):
        return False

    forbidden = (
        r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|CREATE|TRUNCATE|ATTACH|DETACH|"
        r"COPY|EXPORT|IMPORT|PRAGMA|INSTALL|LOAD|CALL|READ_CSV|READ_PARQUET)\b"
    )
    if re.search(forbidden, upper_sql):
        return False
    return True


def ask_copilot(question: str, api_key: str, con: duckdb.DuckDBPyConnection) -> dict:
    """Convert English question -> Safe SQL -> Run on DuckDB -> Plain-English Answer."""
    client = genai.Client(
        api_key=api_key.strip(),
        http_options=types.HttpOptions(
            timeout=45_000,  # 45-second timeout (in milliseconds)
            retry_options=types.HttpRetryOptions(attempts=2),
        ),
    )

    fast_sql_config = types.GenerateContentConfig(
        system_instruction=SCHEMA_CONTEXT,
    )
    fast_summary_config = types.GenerateContentConfig()

    # 1. Generate SQL from the user's question
    print("[1/3] Calling Gemini to generate SQL...")
    sql_response = client.models.generate_content(
        model=MODEL_NAME,
        contents=f"User Question: {question}\nWrite the DuckDB SQL query:",
        config=fast_sql_config,
    )
    sql = clean_sql(sql_response.text)

    if not is_safe_sql(sql):
        raise ValueError(f"Blocked unsafe SQL query:\n{sql}")

    # 2. Execute SQL (with a 1-time self-correction loop if DuckDB gives an error)
    print("[2/3] Running SQL on DuckDB...")
    retried = False
    try:
        result_df = con.execute(sql).fetchdf()
    except duckdb.Error as err:
        print(f"SQL failed, self-correcting... ({err})")
        retried = True
        fix_prompt = (
            f"User Question: {question}\n"
            f"Your previous SQL failed:\n{sql}\n"
            f"DuckDB Error: {err}\n"
            f"Fix the SQL query and return ONLY valid DuckDB SQL."
        )
        retry_response = client.models.generate_content(
            model=MODEL_NAME,
            contents=fix_prompt,
            config=fast_sql_config,
        )
        sql = clean_sql(retry_response.text)
        if not is_safe_sql(sql):
            raise ValueError(f"Blocked unsafe SQL query on retry:\n{sql}")
        result_df = con.execute(sql).fetchdf()

    # 3. Summarize the real SQL output into plain English
    print("[3/3] Summarizing results...")
    preview = result_df.head(25).to_string(index=False) if not result_df.empty else "No rows returned."
    summary_prompt = (
        f"User Question: {question}\n"
        f"SQL Query Used:\n{sql}\n"
        f"Query Result:\n{preview}\n\n"
        "Give a clear, concise 2-4 sentence business answer based ONLY on the Query Result above. "
        "Format currency using Indian numbering with the ₹ symbol (e.g., ₹3,11,09,860)."
    )
    summary_response = client.models.generate_content(
        model=MODEL_NAME,
        contents=summary_prompt,
        config=fast_summary_config,
    )

    print("Done!")
    return {
        "sql": sql,
        "df": result_df,
        "answer": summary_response.text,
        "retried": retried,
    }