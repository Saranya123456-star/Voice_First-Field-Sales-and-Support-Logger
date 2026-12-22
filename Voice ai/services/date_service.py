from datetime import date, datetime, timedelta
import dateparser


def resolve_relative_date(expression: str | None, reference: date) -> date | None:
    if not expression:
        return None
    text = expression.strip().lower()
    if text in {"today", "now"}:
        return reference
    if text in {"tomorrow", "next day"}:
        return reference + timedelta(days=1)
    if text in {"day after tomorrow", "day after"}:
        return reference + timedelta(days=2)
    if text.startswith("in ") and text.endswith("days"):
        try:
            count = int(text.replace("in ", "").replace("days", "").strip())
            return reference + timedelta(days=count)
        except ValueError:
            pass
    for name, number in {
        "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
        "friday": 4, "saturday": 5, "sunday": 6,
    }.items():
        if name in text:
            delta = (number - reference.weekday()) % 7
            if delta == 0:
                delta = 7
            return reference + timedelta(days=delta)
    if text in {"next week", "following week"}:
        return reference + timedelta(days=7)
    parsed = dateparser.parse(
        expression,
        settings={
            "RELATIVE_BASE": datetime.combine(reference, datetime.min.time()),
            "PREFER_DATES_FROM": "future",
            "STRICT_PARSING": True,
        },
    )
    if parsed:
        return parsed.date()
    return None
