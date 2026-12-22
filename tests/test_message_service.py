from datetime import date

from models.schemas import VisitRecord
from services.message_service import generate_message


def test_message_includes_stated_requirement_action_and_date():
    record = VisitRecord(
        client_name="Sharma",
        requirements=["100 cement bags"],
        next_action="Call customer",
        follow_up_date=date(2026, 12, 23),
    )

    message = generate_message(record)

    assert "100 cement bags" in message
    assert "Call customer" in message
    assert "23 December 2026" in message
