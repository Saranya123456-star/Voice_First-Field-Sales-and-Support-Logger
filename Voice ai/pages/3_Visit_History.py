import json
import logging
import streamlit as st

from audit import log_audit
from services.database_service import DatabaseService

with open("assets/styles.css", encoding="utf-8") as css:
    st.markdown(f"<style>{css.read()}</style>", unsafe_allow_html=True)

db = DatabaseService("voice_sales.db")
st.title("Visit History")
st.markdown(
    '<p class="page-subtitle">Search, review, and update your saved customer visits.</p>',
    unsafe_allow_html=True,
)

all_visits = db.get_visits()
search_col, mood_col, status_col, date_col = st.columns([1.5, 1, 1, 1])
search = search_col.text_input("Search clients", placeholder="Client name")
mood = mood_col.selectbox("Mood", ["All moods", "Positive", "Neutral", "At risk", "Unclear"])
match_status = status_col.selectbox(
    "Match status", ["All statuses", "Matched", "Possible match", "New or unmatched"]
)
visit_dates = sorted({visit["visit_date"] for visit in all_visits if visit["visit_date"]}, reverse=True)
date_filter = date_col.selectbox("Visit date", ["All dates"] + visit_dates)

visits = [
    visit for visit in all_visits
    if (not search or search.casefold() in visit["client_name"].casefold())
    and (mood == "All moods" or visit["mood"] == mood)
    and (match_status == "All statuses" or visit["match_status"] == match_status)
    and (date_filter == "All dates" or visit["visit_date"] == date_filter)
]

st.caption(f"{len(visits)} visit record(s)")
if not visits:
    st.info("No visits match these filters. Try changing your search or filters.")

for visit in visits:
    visit_id = visit["visit_id"]
    mood_class = visit["mood"].lower().replace(" ", "-")
    with st.container(border=True):
        header, actions = st.columns([3, 1])
        header.markdown(f"### {visit['client_name']}")
        header.caption(
            f"Visit {visit['visit_id']} · {visit['visit_date'] or 'Date not recorded'}"
        )
        header.markdown(
            f'<span class="mood-badge mood-{mood_class}">{visit["mood"]}</span>'
            f' &nbsp; <span class="section-label">{visit["match_status"]}</span>',
            unsafe_allow_html=True,
        )
        edit_mode = actions.toggle("Edit visit", key=f"edit_{visit_id}")

        if not edit_mode:
            st.write(visit["summary"] or "No summary provided.")
            detail_cols = st.columns(3)
            detail_cols[0].markdown("**Requirements**")
            detail_cols[0].write(", ".join(json.loads(visit["requirements"] or "[]")) or "—")
            detail_cols[1].markdown("**Next action**")
            detail_cols[1].write(visit["next_action"] or "—")
            detail_cols[2].markdown("**Follow-up**")
            detail_cols[2].write(visit["follow_up_date"] or "No date")
            with st.expander("Full record, concerns, and transcript"):
                st.markdown("**Concerns**")
                st.write(", ".join(json.loads(visit["concerns"] or "[]")) or "—")
                st.markdown("**Follow-up message**")
                st.write(visit["follow_up_message"] or "—")
                st.markdown("**Original date expression**")
                st.write(visit["original_date_expression"] or "Not specified")
                st.markdown("**Original transcript**")
                st.write(visit["transcript"] or "Not available")
        else:
            left, right = st.columns(2)
            client_name = left.text_input(
                "Client name", visit["client_name"], key=f"edit_name_{visit_id}"
            )
            client_id = right.text_input(
                "Client ID", visit["client_id"] or "", key=f"edit_client_id_{visit_id}"
            ) or None
            summary = left.text_area(
                "Summary", visit["summary"] or "", key=f"edit_summary_{visit_id}"
            )
            requirements = left.text_area(
                "Requirements (one per line)",
                "\n".join(json.loads(visit["requirements"] or "[]")),
                key=f"edit_requirements_{visit_id}",
            )
            concerns = right.text_area(
                "Concerns (one per line)",
                "\n".join(json.loads(visit["concerns"] or "[]")),
                key=f"edit_concerns_{visit_id}",
            )
            action = right.text_input(
                "Next action", visit["next_action"] or "", key=f"edit_action_{visit_id}"
            )
            follow_up = right.text_input(
                "Follow-up date (YYYY-MM-DD or blank)",
                visit["follow_up_date"] or "",
                key=f"edit_follow_up_{visit_id}",
            ) or None
            mood_options = ["Positive", "Neutral", "At risk", "Unclear"]
            status_options = ["Matched", "Possible match", "New or unmatched"]
            edit_mood = left.selectbox(
                "Mood",
                mood_options,
                index=mood_options.index(visit["mood"]),
                key=f"edit_mood_{visit_id}",
            )
            edit_status = right.selectbox(
                "Match status",
                status_options,
                index=status_options.index(visit["match_status"]),
                key=f"edit_status_{visit_id}",
            )
            original_expression = left.text_input(
                "Original date expression",
                visit["original_date_expression"] or "",
                key=f"edit_original_date_{visit_id}",
            ) or None
            message = right.text_area(
                "Follow-up message",
                visit["follow_up_message"] or "",
                key=f"edit_message_{visit_id}",
            )
            save_col, delete_col = st.columns(2)
            if save_col.button("Save changes", type="primary", key=f"save_{visit_id}"):
                updated_values = {
                    "client_id": client_id,
                    "client_name": client_name,
                    "visit_date": visit["visit_date"],
                    "summary": summary,
                    "requirements": [x.strip() for x in requirements.splitlines() if x.strip()],
                    "mood": edit_mood,
                    "concerns": [x.strip() for x in concerns.splitlines() if x.strip()],
                    "next_action": action,
                    "follow_up_date": follow_up,
                    "original_date_expression": original_expression,
                    "match_status": edit_status,
                    "follow_up_message": message,
                    "message_language": visit["message_language"],
                    "reference_date": visit["reference_date"],
                    "needs_manual_review": bool(visit["needs_manual_review"]),
                }
                try:
                    db.update_visit(visit_id, updated_values)
                except Exception as exc:
                    logging.exception("Could not update visit")
                    st.error(f"Could not update this visit: {exc}")
                else:
                    old_values = {
                        "client_id": visit["client_id"],
                        "client_name": visit["client_name"],
                        "visit_date": visit["visit_date"],
                        "summary": visit["summary"],
                        "requirements": json.loads(visit["requirements"] or "[]"),
                        "mood": visit["mood"],
                        "concerns": json.loads(visit["concerns"] or "[]"),
                        "next_action": visit["next_action"],
                        "follow_up_date": visit["follow_up_date"],
                        "original_date_expression": visit["original_date_expression"],
                        "match_status": visit["match_status"],
                        "follow_up_message": visit["follow_up_message"],
                        "message_language": visit["message_language"],
                        "reference_date": visit["reference_date"],
                        "needs_manual_review": bool(visit["needs_manual_review"]),
                    }
                    try:
                        log_audit(
                            action="UPDATE",
                            module="Visit History",
                            record_id=visit_id,
                            details="Visit updated",
                            old_value=old_values,
                            new_value=updated_values,
                        )
                    except Exception as exc:
                        logging.exception("Visit was updated but audit logging failed")
                        st.error(f"Visit updated, but audit logging failed: {exc}")
                    else:
                        st.success("Visit updated.")
                        st.rerun()

            if delete_col.button("Delete visit", key=f"delete_{visit_id}"):
                st.session_state[f"confirm_delete_{visit_id}"] = True
            if st.session_state.get(f"confirm_delete_{visit_id}"):
                st.warning("Delete this visit permanently?")
                confirm, cancel = st.columns(2)
                if confirm.button("Confirm delete", key=f"confirm_{visit_id}"):
                    try:
                        db.delete_visit(visit_id)
                    except Exception as exc:
                        logging.exception("Could not delete visit")
                        st.error(f"Could not delete this visit: {exc}")
                    else:
                        try:
                            log_audit(
                                action="DELETE",
                                module="Visit History",
                                record_id=visit_id,
                                details="Visit deleted",
                                old_value={
                                    "client_name": visit["client_name"],
                                    "summary": visit["summary"],
                                },
                            )
                        except Exception as exc:
                            logging.exception("Visit was deleted but audit logging failed")
                            st.error(f"Visit deleted, but audit logging failed: {exc}")
                        else:
                            st.session_state.pop(f"confirm_delete_{visit_id}", None)
                            st.rerun()
                if cancel.button("Cancel", key=f"cancel_{visit_id}"):
                    st.session_state.pop(f"confirm_delete_{visit_id}", None)
                    st.rerun()
