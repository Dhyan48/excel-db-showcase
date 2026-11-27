import io
import sqlite3
from datetime import datetime
import pandas as pd
import streamlit as st
from sqlalchemy import create_engine, text

DB_FILE = "showcase.db"
DB_URL = f"sqlite:///{DB_FILE}"

st.set_page_config(page_title="Live Database & Excel Workbench", layout="wide")
st.title("Live Database & Excel Workbench")

engine = create_engine(DB_URL)

# --- BUILT-IN SAMPLE DATA ---
sample_data = pd.DataFrame({
    "order_id": [5001, 5002, 5003, 5004, 5005],
    "customer_name": ["Aarav Sharma", "Diya Nair", "Rohan Verma", "Sneha Rao", "Vikram Menon"],
    "product": ["Mechanical Keyboard", "Wireless Mouse", "27-inch Monitor", "USB-C Dock", "Laptop Stand"],
    "quantity": [2, 5, 1, 3, 4],
    "total_amount": [4999.00, 3995.00, 18500.00, 7497.00, 3196.00]
})

# ==========================================
# SECTION 1: IMPORT EXCEL -> DATABASE
# ==========================================
st.header("1. Import Excel Sheet into Database")
col_src, col_tbl = st.columns([2, 1])

with col_src:
    source = st.radio("Excel Data Source", ["Built-in Sample Excel", "Upload .xlsx File"], horizontal=True)
    if source == "Built-in Sample Excel":
        raw_df = sample_data.copy()
    else:
        up = st.file_uploader("Upload .xlsx", type=["xlsx"])
        raw_df = pd.read_excel(up) if up else None

with col_tbl:
    table_name = st.text_input("Target Table Name", value="orders")
    mode = st.radio("Import Mode", ["replace", "append"], horizontal=True)

if raw_df is not None:
    raw_df.columns = [c.strip().lower().replace(" ", "_") for c in raw_df.columns]
    raw_df.dropna(how="all", inplace=True)
    st.dataframe(raw_df, use_container_width=True, height=180)
    if st.button("Import Excel into Database", type="primary"):
        raw_df.to_sql(table_name, con=engine, if_exists=mode, index=False)
        st.success(f"Imported {len(raw_df)} rows into `{table_name}`!")
        st.rerun()

st.divider()

# ==========================================
# SECTION 2: LIVE DATABASE & ROW OPERATIONS
# ==========================================
st.header("2. Live Database Operations (Add, View, Delete, Run Any SQL)")

with engine.connect() as conn:
    tables = pd.read_sql(text("SELECT name FROM sqlite_master WHERE type='table'"), conn)["name"].tolist()

if not tables:
    st.info("Database is currently empty. Click 'Import Excel into Database' above to load data.")
else:
    active_table = st.selectbox("Select Active Table", tables, index=0)

    col_view, col_ops = st.columns([3, 2])

    with col_view:
        st.subheader(f"Live Table: `{active_table}`")
        with engine.connect() as conn:
            live_df = pd.read_sql(text(f"SELECT rowid AS _row_id, * FROM {active_table}"), conn)
        st.dataframe(live_df, use_container_width=True)

        # Export current table back to Excel
        out_xlsx = io.BytesIO()
        live_df.drop(columns=["_row_id"]).to_excel(out_xlsx, index=False)
        st.download_button(
            label=f"Export `{active_table}` back to Excel (.xlsx)",
            data=out_xlsx.getvalue(),
            file_name=f"{active_table}_export.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    with col_ops:
        # --- QUICK ADD SINGLE RECORD ---
        st.subheader("Add a New Row")
        with st.form("add_row_form", clear_on_submit=True):
            c_id = st.number_input("Order ID", value=5006, step=1)
            c_name = st.text_input("Customer Name", value="Kiran Das")
            c_prod = st.text_input("Product", value="Gaming Headset")
            c_qty = st.number_input("Quantity", value=2, step=1)
            c_amt = st.number_input("Total Amount", value=4500.0)
            if st.form_submit_button("Add Row to Database", type="primary"):
                with engine.begin() as conn:
                    conn.execute(
                        text(f"INSERT INTO {active_table} VALUES (:id, :name, :prod, :qty, :amt)"),
                        {"id": c_id, "name": c_name, "prod": c_prod, "qty": c_qty, "amt": c_amt}
                    )
                st.success("New row added!")
                st.rerun()

        # --- QUICK DELETE SINGLE RECORD ---
        st.subheader("Delete a Single Row")
        if not live_df.empty:
            row_to_del = st.selectbox(
                "Pick `_row_id` to delete:",
                live_df["_row_id"].tolist(),
                format_func=lambda r: f"Row {r} -> {dict(live_df[live_df['_row_id']==r].drop(columns=['_row_id']).iloc[0])}"
            )
            if st.button("Delete Selected Row"):
                with engine.begin() as conn:
                    conn.execute(text(f"DELETE FROM {active_table} WHERE rowid = :rid"), {"rid": row_to_del})
                st.warning(f"Deleted row {row_to_del}!")
                st.rerun()

        # --- LIVE SQL CONSOLE ---
        st.subheader("Live SQL Console (Run Any Query)")
        default_sql = f"UPDATE {active_table} SET quantity = 10 WHERE order_id = 5001;"
        custom_sql = st.text_area("Write SQL (SELECT, UPDATE, DELETE, INSERT, ALTER, DROP):", value=default_sql, height=90)
        if st.button("Execute SQL Query"):
            try:
                if custom_sql.strip().lower().startswith("select"):
                    with engine.connect() as conn:
                        q_df = pd.read_sql(text(custom_sql), conn)
                    st.dataframe(q_df, use_container_width=True)
                else:
                    with engine.begin() as conn:
                        res = conn.execute(text(custom_sql))
                    st.success(f"Query executed! Rows affected: {res.rowcount}")
                    st.rerun()
            except Exception as e:
                st.error(f"SQL Error: {e}")

st.divider()

# ==========================================
# SECTION 3: DUMP (EXPORT) & RESTORE DATABASE
# ==========================================
st.header("3. Database Dump (Backup) & Restore")

col_dump, col_wipe, col_rest = st.columns(3)

with col_dump:
    st.subheader("A. Dump Entire Database")
    st.caption("Exports all tables, schemas (`CREATE TABLE`), and data (`INSERT INTO`) into a `.sql` file.")
    con = sqlite3.connect(DB_FILE)
    sql_dump = "\n".join(con.iterdump())
    con.close()

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    st.download_button(
        label="Download .SQL Dump File",
        data=sql_dump,
        file_name=f"full_db_dump_{ts}.sql",
        mime="application/sql",
        type="primary"
    )
    with st.expander("Inspect Raw .SQL Dump"):
        st.code(sql_dump, language="sql")

with col_wipe:
    st.subheader("B. Simulate Data Loss")
    st.caption("Deletes all tables from the database so you can prove recovery works.")
    if st.button("Wipe / Drop All Tables"):
        with engine.begin() as conn:
            for t in tables:
                conn.execute(text(f"DROP TABLE IF EXISTS {t}"))
        st.error("All tables wiped from database!")
        st.rerun()

with col_rest:
    st.subheader("C. Restore Database from Dump")
    st.caption("Upload any `.sql` dump file to recreate the tables and restore every record.")
    dump_up = st.file_uploader("Upload .sql dump file", type=["sql"])
    if dump_up and st.button("Restore from .SQL Dump", type="primary"):
        script = dump_up.read().decode("utf-8")
        con = sqlite3.connect(DB_FILE)
        con.executescript(script)
        con.close()
        st.success("Database completely restored from dump!")
        st.rerun()
