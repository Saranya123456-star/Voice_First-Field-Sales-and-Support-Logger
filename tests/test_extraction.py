from datetime import date
from services.extraction_service import demo_extraction


def test_demo_separates_multiple_customers():
    batch = demo_extraction(date(2026, 12, 22))
    assert len(batch.records) == 2
    assert batch.records[0].client_name == "Sharma"
    assert batch.records[1].client_name == "Reddy"
    assert batch.records[0].follow_up_date == date(2026, 12, 23)
    assert batch.records[1].follow_up_date == date(2026, 12, 29)


def test_speaker_correction_fixture_shape():
    # Fixture coverage for structured extraction behavior.
    batch = demo_extraction(date(2026, 12, 22))
    assert batch.records[0].requirements == ["100 cement bags"]


def test_possible_customer_matches_are_not_automatically_assigned():
    batch = demo_extraction(date(2026, 12, 22))
    for record in batch.records:
        assert record.match_status == "Possible match"
        assert record.client_id is None
