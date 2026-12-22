def generate_message(record, language: str = "English", channel: str = "WhatsApp") -> str:
    name = record.client_name or "Customer"
    requirements = ", ".join(record.requirements) if record.requirements else ""
    action = record.next_action or ""
    date_text = record.follow_up_date.strftime("%d %B %Y") if record.follow_up_date else ""

    if language.lower().startswith("hindi"):
        parts = [f"Namaste {name} ji."]
        if requirements:
            parts.append(f"Regarding {requirements}.")
        if action:
            parts.append(action + (" " + date_text if date_text else "") + ".")
        parts.append("Dhanyavaad.")
        message = " ".join(parts)
        return f"Subject: Follow-up with {name}\n\n{message}" if channel == "Email" else message
    if language.lower().startswith("telugu"):
        message = f"Namaste {name} ji. {action}{' ' + date_text if date_text else ''}. Dhanyavaad."
        return f"Subject: Follow-up with {name}\n\n{message}" if channel == "Email" else message
    parts = [f"Hello {name} ji."]
    if requirements:
        parts.append(f"Regarding {requirements}.")
    if action:
        parts.append(action + (" " + date_text if date_text else "") + ".")
    parts.append("Thank you.")
    message = " ".join(parts)
    return f"Subject: Follow-up with {name}\n\n{message}" if channel == "Email" else message
