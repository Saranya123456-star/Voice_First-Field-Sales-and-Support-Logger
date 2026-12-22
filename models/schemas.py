from datetime import date
from typing import Literal
from pydantic import BaseModel, Field


Mood = Literal["Positive", "Neutral", "At risk", "Unclear"]
MatchStatus = Literal["Matched", "Possible match", "New or unmatched"]


class VisitRecord(BaseModel):
    visit_id: int | None = None
    client_id: str | None = None
    client_name: str = ""
    visit_date: date | None = None
    summary: str = ""
    requirements: list[str] = Field(default_factory=list)
    mood: Mood = "Unclear"
    concerns: list[str] = Field(default_factory=list)
    next_action: str = ""
    follow_up_date: date | None = None
    original_date_expression: str | None = None
    match_status: MatchStatus = "New or unmatched"
    transcript: str = ""
    follow_up_message: str = ""
    message_language: str = "English"
    reference_date: date | None = None
    needs_manual_review: bool = False


class ExtractionBatch(BaseModel):
    records: list[VisitRecord] = Field(default_factory=list)
    transcript: str = ""
