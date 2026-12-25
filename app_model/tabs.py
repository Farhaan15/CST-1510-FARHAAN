"""
tabs.py - the Data, Manage and Ask AI tabs. Every domain page uses these same functions.
"""

import os

import pandas as pd
import streamlit as st

from app_model.ai import AI_PROVIDER, ask_ai
from app_model.records import (add_record, count_records, delete_record, get_all_records, get_columns,
                               search_records, update_record)


# ---- Data: look at the rows, search and sort them --------------------------------

def show_data_tab(conn, table):
    left, right = st.columns([1, 2])
    search_column = left.selectbox("Search in column", get_columns(conn, table))
    search_text = right.text_input("Contains")
    if search_text:
        df = search_records(conn, search_column, search_text, table)
    else:
        df = get_all_records(conn, table)

    sort_column = st.selectbox("Sort by", df.columns)
    largest_first = st.checkbox("Largest first", value=True)
    df = df.sort_values(sort_column, ascending=not largest_first)

    st.caption(f"Showing {len(df)} of {count_records(conn, table)} rows")
    st.dataframe(df, hide_index=True)


# ---- Manage: add, edit and delete rows ---------------------------------------------

def show_manage_tab(conn, table):
    df = get_all_records(conn, table)
    columns = get_columns(conn, table)
    is_number = {c: pd.api.types.is_numeric_dtype(df[c]) for c in columns}

    add_tab, edit_tab, delete_tab = st.tabs(["Add a row", "Edit a value", "Delete a row"])

    with add_tab:
        with st.form("add_form"):
            values = {}
            for column in columns:
                if is_number[column]:
                    values[column] = st.number_input(column, value=0.0)
                else:
                    values[column] = st.text_input(column)
            if st.form_submit_button("Add row"):
                add_record(conn, values, table)
                refresh("Row added.")

    with edit_tab:
        row_id = st.number_input("row_id (shown on the Data tab)", min_value=1, step=1, key="edit_id")
        column = st.selectbox("Column to change", columns, key="edit_col")
        if is_number[column]:
            new_value = st.number_input("New value", value=0.0, key="edit_number")
        else:
            new_value = st.text_input("New value", key="edit_text")
        if st.button("Save change"):
            if update_record(conn, int(row_id), column, new_value, table):
                refresh("Updated.")
            else:
                st.error("No row has that id.")

    with delete_tab:
        delete_id = st.number_input("row_id of the row to delete", min_value=1, step=1, key="delete_id")
        sure = st.checkbox("Yes, delete it for good")
        if st.button("Delete row", disabled=not sure):
            if delete_record(conn, int(delete_id), table):
                refresh("Deleted.")
            else:
                st.error("No row has that id.")


def refresh(message):
    """Show a short message, then run the page again so every tab has the new data."""
    st.toast(message)
    st.rerun()


# ---- Ask AI: chat about the data -----------------------------------------------------

def find_api_key():
    """Look in an environment variable first, then in .streamlit/secrets.toml."""
    key = os.environ.get("AI_API_KEY")
    if key:
        return key
    try:
        return st.secrets["AI_API_KEY"]
    except Exception:          # no secrets file, or no such key
        return None


def show_ai_tab(conn, table):
    st.caption(f"Provider: {AI_PROVIDER}")

    api_key = find_api_key()
    if not api_key:
        st.info(
            "This tab needs an API key.\n\n"
            "1. Get a free key at console.groq.com (or use an OpenAI key).\n"
            "2. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`.\n"
            "3. Paste your key in it, then restart the app."
        )
        return

    chat_name = f"chat_{table}"          # each domain keeps its own chat
    if chat_name not in st.session_state:
        st.session_state[chat_name] = []
    chat = st.session_state[chat_name]

    for message in chat:
        with st.chat_message(message["role"]):
            st.write(message["content"])

    question = st.chat_input("Ask a question about the data")
    if question:
        with st.spinner("Thinking..."):
            answer = ask_ai(question, get_all_records(conn, table), api_key, chat)
        chat.append({"role": "user", "content": question})
        chat.append({"role": "assistant", "content": answer})
        st.rerun()

    if chat and st.button("Clear chat"):
        st.session_state[chat_name] = []
        st.rerun()
