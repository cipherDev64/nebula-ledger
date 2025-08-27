# Nebula Ledger — a tiny, beautiful finance tracker
# SQLite persistence • Add/Edit/Delete • CSV import/export • Filters • KPIs • Charts • Budgets
# Font: Inter • Theme: soft-dark with teal accents

import os
import sqlite3
from contextlib import closing
from datetime import date
from typing import Optional

import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px

DB_PATH = os.path.join(os.path.dirname(__file__), "finance.db")

DEFAULT_CATEGORIES = [
    "Food", "Transport", "Groceries", "Rent", "Utilities",
    "Shopping", "Health", "Entertainment", "Education", "Travel", "Other"
]

# ---------------------------- Styling / Page ---------------------------- #

def style_app():
    st.set_page_config(page_title="Nebula Ledger", page_icon="🪐", layout="wide")

    # Load Inter font and global styles
    st.markdown(
        """
        <link rel="preconnect" href="https://fonts.googleapis.com">
        <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
        <style>
            :root {
                --bg: #0b0f13;
                --bg-soft: #111827;
                --card: #0f1420;
                --card-2: #0e1522;
                --text: #e5e7eb;
                --muted: #9aa4b2;
                --accent: #2dd4bf;  /* teal-400 */
                --accent-2: #22c55e; /* green-500 */
                --ring: rgba(45, 212, 191, 0.35);
            }

            html, body, [class*="css"]  {
                font-family: 'Inter', system-ui, -apple-system, Segoe UI, Roboto, "Helvetica Neue", Arial, "Noto Sans", "Apple Color Emoji", "Segoe UI Emoji";
                color: var(--text);
                background-color: var(--bg);
            }

            /* Header band */
            .nebula-hero {
                background: radial-gradient(1000px 300px at 10% -20%, rgba(34,197,94,0.18), transparent 60%),
                            radial-gradient(900px 300px at 90% -30%, rgba(45,212,191,0.14), transparent 60%),
                            linear-gradient(180deg, rgba(255,255,255,0.02), rgba(255,255,255,0));
                border: 1px solid rgba(255,255,255,0.04);
                box-shadow: 0 10px 30px rgba(0,0,0,0.25), inset 0 0 0 1px rgba(255,255,255,0.02);
                border-radius: 18px;
                padding: 22px 22px 14px 22px;
                margin-bottom: 16px;
            }

            .nebula-title {
                font-weight: 800;
                letter-spacing: -0.02em;
                font-size: 28px;
                margin: 0;
            }

            .nebula-sub {
                color: var(--muted);
                margin-top: 4px;
                margin-bottom: 0;
                font-size: 13.5px;
            }

            /* Metric cards */
            .kpi-wrap .stMetric {
                background: linear-gradient(180deg, rgba(255,255,255,0.03), rgba(255,255,255,0.01));
                border: 1px solid rgba(255,255,255,0.06);
                border-radius: 14px;
                padding: 12px;
            }

            /* Buttons */
            .stButton>button {
                border-radius: 10px;
                border: 1px solid rgba(255,255,255,0.06);
                background: linear-gradient(180deg, #151b22, #0e1420);
                color: var(--text);
                transition: all 120ms ease;
            }
            .stButton>button:hover {
                border-color: var(--ring);
                box-shadow: 0 0 0 3px var(--ring);
            }

            /* Tables */
            .stDataFrame, .stTable {
                background: var(--card);
                border-radius: 12px;
                border: 1px solid rgba(255,255,255,0.05);
            }

            /* Inputs */
            .stNumberInput>div>div>input, .stTextInput>div>div>input, .stSelectbox>div>div>div, .stDateInput>div>div>input {
                border-radius: 10px !important;
            }

            .section-card {
                background: linear-gradient(180deg, rgba(255,255,255,0.02), rgba(255,255,255,0.01));
                border: 1px solid rgba(255,255,255,0.05);
                border-radius: 16px;
                padding: 16px;
            }

            .section-title {
                font-size: 16px; font-weight: 700; letter-spacing: -0.01em; margin-bottom: 10px;
            }
        </style>
        """,
        unsafe_allow_html=True
    )

# ---------------------------- DB + Helpers ---------------------------- #

@st.cache_resource
def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    with closing(conn.cursor()) as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                t_date TEXT NOT NULL,
                description TEXT,
                category TEXT,
                amount REAL NOT NULL,
                t_type TEXT NOT NULL CHECK(t_type IN ('Income','Expense'))
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS budgets (
                category TEXT PRIMARY KEY,
                monthly_limit REAL
            )
            """
        )
        conn.commit()
    return conn

def load_df(conn: sqlite3.Connection) -> pd.DataFrame:
    return pd.read_sql_query(
        "SELECT * FROM transactions ORDER BY t_date DESC, id DESC",
        conn,
        parse_dates=['t_date']
    )

def upsert_transaction(conn, row: dict, row_id: Optional[int] = None):
    with closing(conn.cursor()) as cur:
        if row_id is None:
            cur.execute(
                "INSERT INTO transactions (t_date, description, category, amount, t_type) VALUES (?, ?, ?, ?, ?)",
                (row["t_date"], row["description"], row["category"], float(row["amount"]), row["t_type"]))
        else:
            cur.execute(
                "UPDATE transactions SET t_date=?, description=?, category=?, amount=?, t_type=? WHERE id=?",
                (row["t_date"], row["description"], row["category"], float(row["amount"]), row["t_type"], row_id))
        conn.commit()

def delete_transaction(conn, row_id: int):
    with closing(conn.cursor()) as cur:
        cur.execute("DELETE FROM transactions WHERE id=?", (row_id,))
        conn.commit()

def get_budgets(conn) -> pd.DataFrame:
    return pd.read_sql_query("SELECT * FROM budgets", conn)

def set_budget(conn, category: str, monthly_limit: Optional[float]):
    with closing(conn.cursor()) as cur:
        if monthly_limit is None:
            cur.execute("DELETE FROM budgets WHERE category=?", (category,))
        else:
            cur.execute(
                "INSERT INTO budgets (category, monthly_limit) VALUES (?, ?) "
                "ON CONFLICT(category) DO UPDATE SET monthly_limit=excluded.monthly_limit",
                (category, float(monthly_limit))
            )
        conn.commit()

def kpi_row(df: pd.DataFrame, start: Optional[pd.Timestamp] = None, end: Optional[pd.Timestamp] = None):
    with st.container():
        st.markdown('<div class="kpi-wrap">', unsafe_allow_html=True)
        if df.empty:
            c1, c2, c3 = st.columns(3)
            c1.metric("Income", "₹0")
            c2.metric("Expenses", "₹0")
            c3.metric("Net", "₹0")
            st.markdown('</div>', unsafe_allow_html=True)
            return

        dff = df.copy()
        if start is not None:
            dff = dff[dff["t_date"] >= pd.to_datetime(start)]
        if end is not None:
            dff = dff[dff["t_date"] <= pd.to_datetime(end)]

        income = dff.query("t_type == 'Income'")["amount"].sum()
        expense = dff.query("t_type == 'Expense'")["amount"].sum()
        net = income - expense

        c1, c2, c3 = st.columns(3)
        c1.metric("Income", f"₹{income:,.0f}")
        c2.metric("Expenses", f"₹{expense:,.0f}")
        c3.metric("Net", f"₹{net:,.0f}")
        st.markdown('</div>', unsafe_allow_html=True)

def monthly_summary(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["month","Income","Expense","Net"])
    g = df.copy()
    g["month"] = g["t_date"].dt.to_period("M").astype(str)
    income = g[g.t_type=="Income"].groupby("month")["amount"].sum().rename("Income")
    expense = g[g.t_type=="Expense"].groupby("month")["amount"].sum().rename("Expense")
    out = pd.concat([income, expense], axis=1).fillna(0)
    out["Net"] = out["Income"] - out["Expense"]
    out = out.reset_index()
    return out.sort_values("month")

def category_summary(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["category","Expense"])
    g = df[df.t_type=="Expense"].groupby("category")["amount"].sum().rename("Expense").reset_index()
    return g.sort_values("Expense", ascending=False)

# ---------------------------- UI Blocks ---------------------------- #

def hero():
    st.markdown(
        """
        <div class="nebula-hero">
            <h1 class="nebula-title">🪐 Nebula Ledger</h1>
            <p class="nebula-sub">A tiny, fast personal finance tracker. Beautiful in dark mode. Yours forever—stored locally in SQLite.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

def transaction_form(conn, row: Optional[pd.Series] = None):
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">➕ Add / Edit Transaction</div>', unsafe_allow_html=True)
    with st.form("tx_form", clear_on_submit=(row is None)):
        c1, c2 = st.columns([1,1])
        t_date = c1.date_input("Date", value=(row["t_date"].date() if row is not None else date.today()))
        t_type = c2.selectbox("Type", ["Expense", "Income"], index=(["Expense","Income"].index(row["t_type"]) if row is not None else 0))

        c3, c4 = st.columns([1,1])
        category = c3.selectbox("Category", options=sorted(set(DEFAULT_CATEGORIES + ([] if row is None else [row.get("category") or "Other"]))), index=0)
        amount = c4.number_input("Amount (₹)", min_value=0.0, step=100.0, value=(float(row["amount"]) if row is not None else 0.0), format="%.2f")

        description = st.text_input("Description", value=(row["description"] if row is not None else ""))

        submitted = st.form_submit_button("Save")
        if submitted:
            payload = {
                "t_date": pd.to_datetime(t_date).strftime("%Y-%m-%d"),
                "t_type": t_type,
                "category": category or "Other",
                "amount": float(amount),
                "description": description.strip(),
            }
            upsert_transaction(conn, payload, row_id=(int(row["id"]) if row is not None else None))
            st.success("Saved ✅")
            st.experimental_rerun()
    st.markdown('</div>', unsafe_allow_html=True)

def transactions_table(conn, df: pd.DataFrame):
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">📒 Transactions</div>', unsafe_allow_html=True)
    if df.empty:
        st.info("No transactions yet. Add your first one above.")
        st.markdown('</div>', unsafe_allow_html=True)
        return

    fc1, fc2, fc3, fc4 = st.columns([1,1,1,1])
    min_date = df["t_date"].min().date()
    max_date = df["t_date"].max().date()
    d_from = fc1.date_input("From", value=min_date, min_value=min_date, max_value=max_date)
    d_to = fc2.date_input("To", value=max_date, min_value=min_date, max_value=max_date)
    cat_filter = fc3.multiselect("Category", sorted(df["category"].dropna().unique().tolist()))
    type_filter = fc4.multiselect("Type", ["Income","Expense"])

    q = df.copy()
    q = q[(q["t_date"].dt.date >= d_from) & (q["t_date"].dt.date <= d_to)]
    if cat_filter:
        q = q[q["category"].isin(cat_filter)]
    if type_filter:
        q = q[q["t_type"].isin(type_filter)]

    show_cols = ["id","t_date","t_type","category","amount","description"]
    st.dataframe(q[show_cols].rename(columns={"t_date":"date","t_type":"type"}), use_container_width=True, height=320)

    c1, c2, c3, c4 = st.columns([1,1,1,1])
    with c1:
        row_id = st.number_input("Row ID", min_value=int(df["id"].min()), max_value=int(df["id"].max()), step=1, value=int(df["id"].max()))
    with c2:
        if st.button("✏️ Edit Selected"):
            row = df[df["id"] == int(row_id)]
            if row.empty:
                st.warning("Invalid row id.")
            else:
                st.session_state["edit_row"] = row.iloc[0].to_dict()
                st.experimental_rerun()
    with c3:
        if st.button("🗑️ Delete Selected"):
            delete_transaction(conn, int(row_id))
            st.success("Deleted ✅")
            st.experimental_rerun()
    with c4:
        st.download_button("⬇️ Export CSV", data=q.to_csv(index=False).encode("utf-8"), file_name="transactions_export.csv", mime="text/csv")

    st.markdown('</div>', unsafe_allow_html=True)

def charts(df: pd.DataFrame):
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">📊 Analytics</div>', unsafe_allow_html=True)
    if df.empty:
        st.info("Add transactions to see analytics.")
        st.markdown('</div>', unsafe_allow_html=True)
        return

    left, right = st.columns([1.2, 1])
    with left:
        ms = monthly_summary(df)
        fig = px.bar(
            ms, x="month", y=["Income","Expense","Net"], barmode="group",
            title="Monthly Income vs Expense vs Net"
        )
        fig.update_layout(
            paper_bgcolor="#0b0f13", plot_bgcolor="#0b0f13",
            font=dict(family="Inter", color="#e5e7eb"),
            legend=dict(title=None, orientation="h", y=-0.2),
            margin=dict(l=24, r=24, t=48, b=8)
        )
        st.plotly_chart(fig, use_container_width=True)
    with right:
        cs = category_summary(df)
        if not cs.empty:
            fig2 = px.pie(
                cs, names="category", values="Expense", hole=0.45,
                title="Expense by Category"
            )
            fig2.update_layout(
                paper_bgcolor="#0b0f13", plot_bgcolor="#0b0f13",
                font=dict(family="Inter", color="#e5e7eb"),
                margin=dict(l=8, r=8, t=48, b=8)
            )
            st.plotly_chart(fig2, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

def import_section(conn):
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">📥 Import CSV</div>', unsafe_allow_html=True)
    st.caption("Columns accepted: date (YYYY-MM-DD), type (Income/Expense), category, amount, description")
    file = st.file_uploader("Upload CSV", type=["csv"])
    if file is not None:
        try:
            df = pd.read_csv(file)
            required = {"date","type","category","amount"}
            if not required.issubset({c.lower() for c in df.columns}):
                st.error("CSV must include: date, type, category, amount. Optional: description.")
                st.markdown('</div>', unsafe_allow_html=True)
                return
            df.columns = [c.lower() for c in df.columns]
            df["t_date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
            df["t_type"] = df["type"].str.title()
            df["description"] = df.get("description", "").fillna("").astype(str)
            df["category"] = df["category"].fillna("Other").astype(str)
            df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0.0).astype(float)

            with closing(conn.cursor()) as cur:
                cur.executemany(
                    "INSERT INTO transactions (t_date, description, category, amount, t_type) VALUES (?, ?, ?, ?, ?)",
                    list(df[["t_date","description","category","amount","t_type"]].itertuples(index=False, name=None))
                )
                conn.commit()
            st.success(f"Imported {len(df)} rows ✅")
            st.experimental_rerun()
        except Exception as e:
            st.exception(e)
    st.markdown('</div>', unsafe_allow_html=True)

def budget_section(conn, df: pd.DataFrame):
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">🎯 Budgets (Optional)</div>', unsafe_allow_html=True)
    budgets = get_budgets(conn)
    with st.expander("Set monthly category budgets"):
        cats = sorted(set(DEFAULT_CATEGORIES + df["category"].dropna().unique().tolist())) if not df.empty else DEFAULT_CATEGORIES
        current = {row["category"]: row["monthly_limit"] for _, row in budgets.iterrows()}
        for cat in cats:
            cols = st.columns([2,1])
            cols[0].markdown(f"**{cat}**")
            limit = cols[1].number_input(f"limit_{cat}", label_visibility="collapsed", min_value=0.0, step=500.0, value=float(current.get(cat, 0.0)))
            if st.button(f"Save {cat}", key=f"save_{cat}"):
                set_budget(conn, cat, None if limit == 0 else limit)
                st.success(f"Budget saved for {cat}")
                st.experimental_rerun()

    if df.empty:
        st.markdown('</div>', unsafe_allow_html=True)
        return

    this_month = pd.Timestamp.today().strftime("%Y-%m")
    month_df = df[df["t_date"].dt.to_period("M").astype(str) == this_month]
    exp_by_cat = month_df[month_df["t_type"]=="Expense"].groupby("category")["amount"].sum()
    hints = []
    for _, row in budgets.iterrows():
        cat = row["category"]
        limit = row["monthly_limit"]
        spent = float(exp_by_cat.get(cat, 0.0))
        if limit and spent >= 0.8 * limit:
            hints.append((cat, spent, limit))
    if hints:
        st.info("Budget Alerts:\n" + "\n".join([f"- {cat}: ₹{spent:,.0f} of ₹{limit:,.0f} used" for cat, spent, limit in hints]))
    st.markdown('</div>', unsafe_allow_html=True)

# ---------------------------- Main ---------------------------- #

def main():
    style_app()
    hero()

    conn = get_conn()
    df = load_df(conn)

    # Sidebar: Filters + Quick Add + DB tools
    with st.sidebar:
        st.header("Filters")
        if df.empty:
            st.caption("No data yet.")
            start, end = None, None
        else:
            start = st.date_input("Start", value=df["t_date"].min().date())
            end = st.date_input("End", value=df["t_date"].max().date())
        kpi_row(df, start, end)

        st.markdown("---")
        st.markdown("**Quick Add**")
        qa_amount = st.number_input("Amount (₹)", min_value=0.0, step=100.0, value=0.0, format="%.2f", key="qa_amount")
        qa_type = st.selectbox("Type", ["Expense","Income"], key="qa_type")
        qa_cat = st.selectbox("Category", sorted(DEFAULT_CATEGORIES), key="qa_cat")
        qa_desc = st.text_input("Description", key="qa_desc")
        if st.button("Add"):
            if qa_amount > 0:
                upsert_transaction(conn, {
                    "t_date": date.today().strftime("%Y-%m-%d"),
                    "description": qa_desc.strip(),
                    "category": qa_cat,
                    "amount": qa_amount,
                    "t_type": qa_type
                })
                st.success("Added ✅")
                st.experimental_rerun()
            else:
                st.warning("Amount must be > 0")

        st.markdown("---")
        st.markdown("**Database**")
        if st.button("Reset DB (danger)"):
            if os.path.exists(DB_PATH):
                os.remove(DB_PATH)
            st.warning("Database removed. App will recreate an empty one.")
            st.experimental_rerun()

    # Body layout
    top_left, top_right = st.columns([1.1,0.9])
    with top_left:
        edit_row = st.session_state.get("edit_row")
        if edit_row:
            transaction_form(conn, pd.Series(edit_row))
            if st.button("Cancel Edit"):
                st.session_state["edit_row"] = None
                st.experimental_rerun()
        else:
            transaction_form(conn, None)
    with top_right:
        charts(df)

    st.markdown("---")
    transactions_table(conn, df)

    st.markdown("---")
    bottom_left, bottom_right = st.columns([1,1])
    with bottom_left:
        import_section(conn)
    with bottom_right:
        budget_section(conn, df)

if __name__ == "__main__":
    main()
