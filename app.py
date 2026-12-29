import os
import duckdb
import plotly.express as px
import streamlit as st
from src.ai_copilot import ask_copilot
from src.analytics_queries import (
    get_category_performance,
    get_delivery_vs_rating,
    get_kpis,
    get_monthly_revenue,
    get_return_by_payment,
    get_top_cities,
)

st.set_page_config(page_title="CartSQL — E-Commerce Analytics & AI Copilot", layout="wide")

st.title("CartSQL")
st.caption("E-Commerce Business Analytics & AI Copilot · Powered by DuckDB SQL + Python + Plotly + Gemini AI")

def format_inr(amount: float) -> str:
    """Format a number in Indian numbering style, e.g. 31109860 -> ₹3,11,09,860."""
    n = int(round(amount))
    sign = "-" if n < 0 else ""
    s = str(abs(n))
    if len(s) > 3:
        last3 = s[-3:]
        rest = s[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        formatted = ",".join(groups) + "," + last3
    else:
        formatted = s
    return f"{sign}₹{formatted}"


def get_configured_api_key() -> str:
    """Load GEMINI_API_KEY from Streamlit secrets or environment variables."""
    try:
        secret_key = st.secrets.get("GEMINI_API_KEY", "")
        if secret_key:
            return str(secret_key).strip()
    except Exception:
        pass
    return os.environ.get("GEMINI_API_KEY", "").strip()


# Sidebar for API Key (never hardcoded!)
with st.sidebar:
    st.header("AI Settings")
    configured_key = get_configured_api_key()
    if configured_key:
        api_key = configured_key
        st.success("Gemini API key loaded automatically.")
    else:
        api_key = st.text_input(
            "Gemini API Key",
            type="password",
            value="",
            help="Get a free key at aistudio.google.com",
        )
        st.markdown("Get a free key at [Google AI Studio](https://aistudio.google.com)")

con = duckdb.connect("data/processed/ecommerce.duckdb", read_only=True)

try:
    tab1, tab2 = st.tabs(["Business Dashboard", "AI Data Copilot (Text-to-SQL)"])

    # =========================================================
    # TAB 1: BUSINESS ANALYTICS DASHBOARD
    # =========================================================
    with tab1:
        kpis = get_kpis(con)
        col1, col2, col3, col4, col5 = st.columns([1.6, 0.9, 1.15, 0.9, 0.9])
        col1.metric("Delivered Revenue", format_inr(kpis["total_revenue"]))
        col2.metric("Total Orders", f"{int(kpis['total_orders']):,}")
        col3.metric("Avg Order Value (AOV)", format_inr(kpis["avg_order_value"]))
        col4.metric("Return Rate", f"{kpis['return_rate_pct']}%")
        col5.metric("Avg Rating", f"{kpis['avg_rating']} / 5")

        st.divider()

        c1, c2 = st.columns(2)
        with c1:
            monthly_df = get_monthly_revenue(con)
            fig_month = px.line(
                monthly_df,
                x="month",
                y="revenue",
                markers=True,
                title="Monthly Delivered Revenue Trend (2026)",
                labels={"month": "Month", "revenue": "Revenue (INR)"},
            )
            st.plotly_chart(fig_month, width="stretch")

        with c2:
            cat_df = get_category_performance(con)
            fig_cat = px.bar(
                cat_df,
                x="category",
                y=["revenue", "profit"],
                barmode="group",
                title="Revenue vs. Net Profit by Category",
                labels={"value": "Amount (INR)", "category": "Category", "variable": "Metric"},
            )
            st.plotly_chart(fig_cat, width="stretch")

        c3, c4 = st.columns(2)
        with c3:
            pay_df = get_return_by_payment(con)
            fig_pay = px.bar(
                pay_df,
                x="payment_method",
                y="return_rate_pct",
                text="return_rate_pct",
                color="return_rate_pct",
                color_continuous_scale="Reds",
                title="Return Rate (%) by Payment Method",
                labels={"payment_method": "Payment Method", "return_rate_pct": "Return Rate (%)"},
            )
            fig_pay.update_traces(texttemplate="%{text}%", textposition="inside")
            st.plotly_chart(fig_pay, width="stretch")

        with c4:
            del_df = get_delivery_vs_rating(con)
            fig_del = px.bar(
                del_df,
                x="delivery_speed",
                y="avg_rating",
                text="avg_rating",
                color="avg_rating",
                color_continuous_scale="RdYlGn",
                title="Delivery Speed vs. Average Customer Rating",
                labels={"delivery_speed": "Delivery Speed", "avg_rating": "Avg Rating (1-5)"},
            )
            fig_del.update_traces(textposition="inside")
            fig_del.update_yaxes(range=[0, 5.5])
            st.plotly_chart(fig_del, width="stretch")

        st.subheader("Revenue Breakdown by City")
        city_df = get_top_cities(con).copy()
        city_df["revenue"] = city_df["revenue"].apply(format_inr)
        st.dataframe(
            city_df,
            width="stretch",
            hide_index=True,
            column_config={
                "city": st.column_config.TextColumn("City", alignment="left"),
                "delivered_orders": st.column_config.NumberColumn(
                    "Delivered Orders",
                    format="%d",
                    alignment="left",
                ),
                "revenue": st.column_config.TextColumn("Revenue", alignment="left"),
            },
        )

    # =========================================================
    # TAB 2: AI DATA COPILOT (TEXT-TO-SQL)
    # =========================================================
    with tab2:
        st.subheader("Ask Any Business Question in Plain English")
        st.write("The AI writes verified DuckDB SQL, runs it on your database, and explains the real numbers.")

        sample_questions = [
            "Which product category generated the highest net profit in 2026?",
            "What is the return rate and delivered revenue for each city?",
            "Which top 5 products have the highest number of returned orders?",
            "Compare delivered revenue between Prime and Regular customers.",
        ]

        selected_sample = st.selectbox("Try a sample question (or type your own below):", [""] + sample_questions)
        user_question = st.text_input("Your Question:", value=selected_sample, placeholder="e.g. Which city had the lowest average rating?")

        if st.button("Ask AI Copilot", type="primary"):
            if not api_key:
                st.warning("Please paste your Gemini API key in the left sidebar first.")
            elif not user_question.strip():
                st.warning("Please enter a question.")
            else:
                with st.spinner("Generating SQL and querying DuckDB..."):
                    try:
                        output = ask_copilot(user_question, api_key, con)
                        st.success(output["answer"])

                        if output["retried"]:
                            st.info("Note: The AI self-corrected a SQL syntax error automatically.")

                        with st.expander("View Generated SQL Query"):
                            st.code(output["sql"], language="sql")

                        st.subheader("Query Data Result")
                        st.dataframe(output["df"], width="stretch", hide_index=True)

                    except Exception as e:
                        st.error(f"Error: {e}")

finally:
    con.close()