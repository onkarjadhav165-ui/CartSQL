# CartSQL — E-Commerce Analytics & Text-to-SQL AI Copilot

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![DuckDB](https://img.shields.io/badge/Database-DuckDB-yellow.svg)
![Streamlit](https://img.shields.io/badge/Frontend-Streamlit-red.svg)
![Gemini](https://img.shields.io/badge/AI-Google%20Gemini-green.svg)

An end-to-end **Data Analytics & AI Engineering** project that transforms raw, messy e-commerce data into a clean **DuckDB SQL warehouse**, an interactive **executive KPI dashboard**, and a guarded **Text-to-SQL AI Copilot** evaluated against ground-truth SQL queries.

---

## System Architecture

```text
Raw Messy CSVs (data/raw/)
        │
        ▼
[1] ETL Pipeline (src/etl_pipeline.py)
    • Deduplication, mixed date parsing, text normalization, referential integrity
        │
        ▼
DuckDB SQL Warehouse (data/processed/ecommerce.duckdb)
        │
        ├──► [2] BI Dashboard (app.py + src/analytics_queries.py)
        │        • Interactive Plotly KPIs, trends, return & delivery analysis
        │
        └──► [3] Text-to-SQL AI Copilot (src/ai_copilot.py)
                 • Schema Injection -> Safe SQL Guardrail -> Self-Correction -> Summary
        │
        ▼
[4] Automated Eval Suite (src/evaluate_ai.py)
    • 100% Execution Accuracy (6/6 core business KPI benchmarks)
```

---

## Key Features

- **Realistic Messy-Data ETL (`src/generate_data.py`, `src/etl_pipeline.py`)**
  - Reproducible synthetic Indian e-commerce dataset (`customers`, `products`, `orders`, `order_items`) for **2026**.
  - Cleans duplicate records, missing/unnormalized city and category strings, mixed `DD/MM/YYYY` vs. `YYYY-MM-DD` dates, negative product prices, bad quantities, and orphan order items.
  - Loads standardized, typed tables into `data/processed/ecommerce.duckdb`.
- **Executive BI Dashboard (`app.py`, `src/analytics_queries.py`)**
  - Top-line KPI cards: **Delivered Revenue**, **Total Orders**, **Avg Order Value (AOV)**, **Return Rate**, and **Avg Rating**.
  - Interactive Plotly charts: Monthly delivered revenue trend, Revenue vs. Net Profit by category, Return rate by payment method (highlighting higher COD returns), and Delivery speed vs. Customer rating.
  - City-level delivered revenue breakdown table.
- **Guarded Text-to-SQL AI Copilot (`src/ai_copilot.py`)**
  - Uses a semantic schema layer (`SCHEMA_CONTEXT`) with explicit table definitions, enum values, and revenue/profit formulas.
  - Validates generated SQL before execution and automatically runs a 1-time self-correction loop if DuckDB raises an error.
  - Summarizes the actual query result into a concise business answer formatted in INR, with an expandable view of the generated SQL and dataframe.
- **Execution-Based Evaluation (`src/evaluate_ai.py`)**
  - Tests natural-language questions against ground-truth SQL results in DuckDB rather than fragile string matching.

---

## AI Safety & Reliability

- **Read-only database connection:** `app.py` opens DuckDB with `read_only=True` inside a `try ... finally: con.close()` block.
- **Strict SQL guardrail (`is_safe_sql`):** Allows only a single `SELECT` or `WITH` statement (no `;` multi-statement queries) and blocks destructive or privileged keywords (`DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `CREATE`, `TRUNCATE`, `ATTACH`, `DETACH`, `COPY`, `EXPORT`, `IMPORT`, `PRAGMA`, `INSTALL`, `LOAD`, `CALL`, `READ_CSV`, `READ_PARQUET`).
- **Grounded responses:** The summarization step instructs Gemini to answer strictly from the returned SQL preview rows.
- **No hardcoded secrets:** API keys are read from `GEMINI_API_KEY` or entered at runtime in the Streamlit sidebar.

---

## Project Structure

```text
.
├── app.py                     # Streamlit UI (Dashboard + AI Copilot tabs)
├── requirements.txt           # Python dependencies
├── data/
│   ├── raw/                   # Messy generated source CSVs
│   └── processed/             # Cleaned CSVs + ecommerce.duckdb warehouse
└── src/
    ├── generate_data.py       # Reproducible messy dataset generator
    ├── etl_pipeline.py        # Extract-Transform-Load into DuckDB
    ├── analytics_queries.py   # SQL queries powering the BI dashboard
    ├── ai_copilot.py          # Gemini Text-to-SQL + guardrails + retry loop
    └── evaluate_ai.py         # Automated execution-accuracy benchmark
```

---

## Quickstart

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Generate data & build the DuckDB warehouse

```bash
python src/generate_data.py
python src/etl_pipeline.py
```

### 3. Set your Gemini API key (optional — or paste it in the sidebar)

Get a free key from [Google AI Studio](https://aistudio.google.com).

```powershell
# PowerShell
$env:GEMINI_API_KEY="your_api_key_here"
```

```bash
# macOS / Linux
export GEMINI_API_KEY="your_api_key_here"
```

### 4. Launch the dashboard

```bash
streamlit run app.py
```

### 5. Run the Text-to-SQL evaluation suite

```bash
python src/evaluate_ai.py
```

---

## Evaluation Benchmarks

`src/evaluate_ai.py` checks execution accuracy across 6 core business questions:

| # | Question | Check Type |
|---|----------|------------|
| 1 | What is the total delivered revenue? | Number |
| 2 | Which product category generated the highest net profit? | Text |
| 3 | Which payment method has the highest return rate? | Text |
| 4 | Which city generated the highest delivered revenue? | Text |
| 5 | How many total orders are in the database? | Number |
| 6 | How many Prime customers do we have? | Number |

Current result: **6/6 passed (100% execution accuracy)**.

---

## Roadmap

- Add interactive dashboard filters (date range, city, category, payment method).
- Upgrade Tab 2 to multi-turn chat (`st.chat_message` + `st.session_state`) with auto-generated charts.
- Expand `evaluate_ai.py` with multi-hop joins, time-series comparisons, unanswerable questions, and guardrail tests, logging first-pass vs. self-corrected accuracy.
- Add app screenshots below.
