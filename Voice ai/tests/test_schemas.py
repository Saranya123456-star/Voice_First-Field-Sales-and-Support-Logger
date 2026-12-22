from datetime import date
from pydantic import ValidationError
import pytest
from models.schemas import VisitRecord


def test_visit_schema():
    record = VisitRecord(client_name="Sharma", mood="At risk")
    assert record.client_name == "Sharma"
    assert record.requirements == []


def test_invalid_mood():
    with pytest.raises(ValidationError):
        VisitRecord(mood="angry")
