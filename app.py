import streamlit as st
from audit import show_audit_page

st.set_page_config(
    page_title="VoiceSales Logger",
    layout="wide",
)
with open("assets/styles.css", encoding="utf-8") as css:
    st.markdown(f"<style>{css.read()}</style>", unsafe_allow_html=True)

pages = {
    "Workspace": [
        st.Page("pages/1_Dashboard.py", title="Dashboard", default=True),
        st.Page("pages/2_New_Voice_Log.py", title="New Voice Log"),
        st.Page("pages/3_Visit_History.py", title="Visit History"),
        st.Page("pages/4_Customer_Directory.py", title="Customer Directory"),
    ],
    "Reports": [
        st.Page(
            show_audit_page,
            title="Audit History",
            url_path="audit-history",
        )
    ],
}
navigation = st.navigation(pages)
st.sidebar.markdown("## VoiceSales")
st.sidebar.caption("Field sales workspace")
navigation.run()
