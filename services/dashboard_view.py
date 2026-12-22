from datetime import date
import streamlit as st

from services.database_service import DatabaseService


def render_dashboard() -> None:
    db = DatabaseService("voice_sales.db")
    visits = db.get_visits()
    today = date.today().isoformat()

    st.title("Dashboard")
    st.markdown(
        '<p class="page-subtitle">A clear view of your customer visits and follow-ups.</p>',
        unsafe_allow_html=True,
    )
    if st.button("Create a new voice log", type="primary", width="stretch"):
        st.switch_page("pages/2_New_Voice_Log.py")

    upcoming = sorted(
        [visit for visit in visits if visit["follow_up_date"] and visit["follow_up_date"] >= today],
        key=lambda visit: visit["follow_up_date"],
    )
    stats_top = st.columns(2)
    stats_top[0].metric("Saved visits", len(visits))
    stats_top[1].metric("Unique clients", len({v["client_name"] for v in visits if v["client_name"]}))
    stats_bottom = st.columns(2)
    stats_bottom[0].metric("Upcoming follow-ups", len(upcoming))
    stats_bottom[1].metric("At-risk customers", sum(v["mood"] == "At risk" for v in visits))

    left, right = st.columns([1.2, 1], gap="large")
    with left:
        st.subheader("Follow-ups")
        if upcoming:
            for visit in upcoming[:6]:
                with st.container(border=True):
                    row = st.columns([1.2, 1, 1])
                    row[0].markdown(f"**{visit['client_name']}**")
                    row[0].caption(visit["next_action"] or "Follow-up")
                    row[1].markdown(f"**{visit['follow_up_date']}**")
                    row[1].caption("Due date")
                    mood_class = visit["mood"].lower().replace(" ", "-")
                    row[2].markdown(
                        f'<span class="mood-badge mood-{mood_class}">{visit["mood"]}</span>',
                        unsafe_allow_html=True,
                    )
        else:
            st.info("You're all caught up. New follow-ups will appear here.")

    with right:
        st.subheader("Recent visits")
        if visits:
            for visit in visits[:5]:
                with st.container(border=True):
                    st.markdown(f"**{visit['client_name']}**")
                    st.caption(visit["visit_date"] or "Date not recorded")
                    st.write(visit["summary"] or "No summary provided.")
                    mood_class = visit["mood"].lower().replace(" ", "-")
                    st.markdown(
                        f'<span class="mood-badge mood-{mood_class}">{visit["mood"]}</span>',
                        unsafe_allow_html=True,
                    )
        else:
            st.info("No visits saved yet. Create a voice log to get started.")
