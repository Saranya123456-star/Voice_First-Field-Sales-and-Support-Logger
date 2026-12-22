from pathlib import Path
import pandas as pd
from rapidfuzz import fuzz, process


def load_clients(path: str | Path | None = None) -> pd.DataFrame:
    if path is None:
        path = Path(__file__).resolve().parents[1] / "data" / "clients.csv"
    return pd.read_csv(path).fillna("")


def match_client(name: str, clients: pd.DataFrame | None = None, threshold: int = 72):
    if not name or not name.strip():
        return {"client_id": None, "matched_name": None, "score": 0, "status": "New or unmatched"}
    clients = clients if clients is not None else load_clients()
    candidates = []
    for _, row in clients.iterrows():
        search_names = [
            str(row["company"]),
            str(row["contact_person"]),
            str(row["called_as"]),
        ]
        candidates.extend(search_names)
    match = process.extractOne(
        name,
        candidates,
        scorer=fuzz.WRatio,
    )
    if not match:
        return {"client_id": None, "matched_name": None, "score": 0, "status": "New or unmatched"}
    matched_name, score, _ = match
    row = None
    for _, candidate in clients.iterrows():
        if matched_name in {
            str(candidate["company"]),
            str(candidate["contact_person"]),
            str(candidate["called_as"]),
        }:
            row = candidate
            break
    if score >= 92:
        status = "Matched"
    elif score >= threshold:
        status = "Possible match"
    else:
        status = "New or unmatched"
    if row is None:
        return {"client_id": None, "matched_name": None, "score": int(score), "status": status}
    return {
        "client_id": str(row["client_id"]) if status == "Matched" else None,
        "matched_name": str(row["company"]),
        "score": int(score),
        "status": status,
    }
