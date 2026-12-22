import streamlit as st
from services.dashboard_view import render_dashboard

with open("assets/styles.css", encoding="utf-8") as css:
    st.markdown(f"<style>{css.read()}</style>", unsafe_allow_html=True)
render_dashboard()
