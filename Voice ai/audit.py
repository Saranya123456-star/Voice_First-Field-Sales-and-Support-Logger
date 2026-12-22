import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import streamlit as st


DB_PATH = Path(__file__).resolve().parent / "audit.db"


@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init_audit():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS audit_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                username TEXT NOT NULL,
                action TEXT NOT NULL,
                module TEXT NOT NULL,
                record_id TEXT,
                details TEXT,
                old_value TEXT,
                new_value TEXT
            )
        """)


def log_audit(
    action,
    module,
    details="",
    record_id=None,
    username="Staff",
    old_value=None,
    new_value=None,
):
    init_audit()
    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")

    with get_connection() as conn:
        conn.execute("""
            INSERT INTO audit_history (
                timestamp, username, action, module, record_id, details,
                old_value, new_value
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            timestamp,
            username,
            action.upper(),
            module,
            str(record_id) if record_id is not None else None,
            details,
            json.dumps(old_value, default=str),
            json.dumps(new_value, default=str),
        ))


def load_audit():
    init_audit()
    with get_connection() as conn:
        return pd.read_sql_query("""
            SELECT *
            FROM audit_history
            ORDER BY id DESC
        """, conn)


def show_audit_page():
    st.title("Audit History")
    st.caption("VoiceSales activity and record changes")
    df = load_audit()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Activities", len(df))
    c2.metric("Created", int((df["action"] == "CREATE").sum()))
    c3.metric("Updated", int((df["action"] == "UPDATE").sum()))
    c4.metric("Deleted", int((df["action"] == "DELETE").sum()))

    st.divider()
    if df.empty:
        st.info("No audit activities recorded yet.")
        return

    st.subheader("Filter Activities")
    c1, c2, c3 = st.columns(3)
    with c1:
        action = st.selectbox("Action", ["All"] + sorted(df["action"].unique().tolist()))
    with c2:
        module = st.selectbox("Module", ["All"] + sorted(df["module"].unique().tolist()))
    with c3:
        user = st.selectbox("User", ["All"] + sorted(df["username"].unique().tolist()))

    filtered = df.copy()
    if action != "All":
        filtered = filtered[filtered["action"] == action]
    if module != "All":
        filtered = filtered[filtered["module"] == module]
    if user != "All":
        filtered = filtered[filtered["username"] == user]

    search = st.text_input("Search activities").strip()
    if search:
        matches = filtered[
            ["details", "module", "username", "record_id"]
        ].fillna("").astype(str).apply(
            lambda column: column.str.contains(search, case=False, regex=False)
        ).any(axis=1)
        filtered = filtered[matches]

    st.subheader("Activity History")
    st.dataframe(
        filtered[[
            "id", "timestamp", "username", "action", "module", "record_id", "details"
        ]],
        width="stretch",
        hide_index=True,
    )
    st.caption(f"{len(filtered)} activities shown. Times are UTC.")

    if not filtered.empty:
        st.divider()
        st.subheader("Change Details")
        selected_id = st.selectbox("Select Audit Entry", filtered["id"].tolist())
        entry = filtered.loc[filtered["id"] == selected_id].iloc[0]
        left, right = st.columns(2)
        with left:
            st.markdown("#### Previous Value")
            st.json(json.loads(entry["old_value"] or "null"))
        with right:
            st.markdown("#### New Value")
            st.json(json.loads(entry["new_value"] or "null"))

    st.divider()
    st.download_button(
        label="Download Audit Report",
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name="voicesales_audit.csv",
        mime="text/csv",
    )
