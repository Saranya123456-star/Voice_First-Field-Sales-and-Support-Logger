import json
from datetime import datetime

import audit


def test_log_audit_persists_utc_entry_and_values(tmp_path, monkeypatch):
    monkeypatch.setattr(audit, "DB_PATH", tmp_path / "audit.db")

    audit.log_audit(
        action="update",
        module="Customers",
        record_id=42,
        details="Customer updated",
        username="Reviewer",
        old_value={"name": "Old"},
        new_value={"name": "New"},
    )

    history = audit.load_audit()
    entry = history.iloc[0]
    timestamp = datetime.fromisoformat(entry["timestamp"])
    assert timestamp.utcoffset().total_seconds() == 0
    assert entry["action"] == "UPDATE"
    assert entry["record_id"] == "42"
    assert entry["username"] == "Reviewer"
    assert json.loads(entry["old_value"]) == {"name": "Old"}
    assert json.loads(entry["new_value"]) == {"name": "New"}


def test_empty_audit_has_expected_columns(tmp_path, monkeypatch):
    monkeypatch.setattr(audit, "DB_PATH", tmp_path / "audit.db")

    history = audit.load_audit()

    assert history.empty
    assert list(history.columns) == [
        "id",
        "timestamp",
        "username",
        "action",
        "module",
        "record_id",
        "details",
        "old_value",
        "new_value",
    ]
