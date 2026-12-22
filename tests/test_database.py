from services.database_service import DatabaseService
from models.schemas import VisitRecord


def test_save_get_and_update(tmp_path):
    db = DatabaseService(tmp_path / "test.db")
    record = VisitRecord(client_name="Sharma", mood="At risk", summary="Test visit")
    visit_id = db.save_visit(record)
    saved = db.get_visit(visit_id)
    assert saved["client_name"] == "Sharma"
    db.update_visit(visit_id, {
        "client_name": "Sharma Updated",
        "mood": "Neutral",
        "requirements": ["100 bags"],
        "concerns": [],
        "summary": "Updated",
        "next_action": "Call",
        "follow_up_date": "2026-12-23",
        "match_status": "Matched",
    })
    updated = db.get_visit(visit_id)
    assert updated["client_name"] == "Sharma Updated"
    assert updated["summary"] == "Updated"


def test_delete(tmp_path):
    db = DatabaseService(tmp_path / "test.db")
    visit_id = db.save_visit(VisitRecord(client_name="Reddy"))
    db.delete_visit(visit_id)
    assert db.get_visit(visit_id) is None
