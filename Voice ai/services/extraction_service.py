from models.schemas import ExtractionBatch, VisitRecord
from datetime import date
from services.client_matching import match_client
from services.date_service import resolve_relative_date
from services.message_service import generate_message


DEMO_TRANSCRIPT = (
    "Sharma ji needs 100 cement bags. The price is high. "
    "Call him tomorrow. Reddy wants 50 steel rods. Send a quotation next Tuesday."
)


def demo_extraction(reference: date, language: str = "English") -> ExtractionBatch:
    records = [
        VisitRecord(
            client_name="Sharma",
            summary="Customer needs 100 cement bags and has a pricing concern.",
            requirements=["100 cement bags"],
            mood="At risk",
            concerns=["High price"],
            next_action="Call customer",
            follow_up_date=resolve_relative_date("tomorrow", reference),
            original_date_expression="tomorrow",
            needs_manual_review=False,
        ),
        VisitRecord(
            client_name="Reddy",
            summary="Customer wants 50 steel rods and requested a quotation.",
            requirements=["50 steel rods"],
            mood="Neutral",
            concerns=[],
            next_action="Send quotation",
            follow_up_date=resolve_relative_date("next Tuesday", reference),
            original_date_expression="next Tuesday",
            needs_manual_review=False,
        ),
    ]
    for record in records:
        match = match_client(record.client_name)
        record.client_id = match["client_id"] if match["status"] == "Matched" else None
        record.match_status = match["status"]
        record.reference_date = reference
        record.visit_date = reference
        record.transcript = DEMO_TRANSCRIPT
        record.message_language = language
        record.follow_up_message = generate_message(record, language)
    return ExtractionBatch(transcript=DEMO_TRANSCRIPT, records=records)
