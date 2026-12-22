import sqlite3
from pathlib import Path


class DatabaseService:
    def __init__(self, db_path: str | Path = "voice_sales.db"):
        self.db_path = str(db_path)
        self.init_db()

    def connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        with self.connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS visits (
                    visit_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    client_id TEXT,
                    client_name TEXT NOT NULL,
                    visit_date TEXT,
                    summary TEXT,
                    requirements TEXT,
                    mood TEXT,
                    concerns TEXT,
                    next_action TEXT,
                    follow_up_date TEXT,
                    original_date_expression TEXT,
                    match_status TEXT,
                    transcript TEXT,
                    follow_up_message TEXT,
                    message_language TEXT,
                    reference_date TEXT,
                    needs_manual_review INTEGER DEFAULT 0,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)

    @staticmethod
    def _json_list(value):
        import json
        if isinstance(value, list):
            return json.dumps(value)
        if not value:
            return "[]"
        return json.dumps([item.strip() for item in str(value).split(",") if item.strip()])

    def save_visit(self, record) -> int:
        data = record.model_dump() if hasattr(record, "model_dump") else dict(record)
        fields = (
            data.get("client_id"), data.get("client_name", ""), data.get("visit_date"),
            data.get("summary", ""), self._json_list(data.get("requirements")),
            data.get("mood", "Unclear"), self._json_list(data.get("concerns")),
            data.get("next_action", ""), data.get("follow_up_date"),
            data.get("original_date_expression"), data.get("match_status", "New or unmatched"),
            data.get("transcript", ""), data.get("follow_up_message", ""),
            data.get("message_language", "English"), data.get("reference_date"),
            1 if data.get("needs_manual_review") else 0,
        )
        fields = tuple(str(v) if v is not None and not isinstance(v, (str, int)) else v for v in fields)
        with self.connect() as conn:
            cur = conn.execute("""
                INSERT INTO visits (
                    client_id, client_name, visit_date, summary, requirements, mood, concerns,
                    next_action, follow_up_date, original_date_expression, match_status,
                    transcript, follow_up_message, message_language, reference_date, needs_manual_review
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, fields)
            return cur.lastrowid

    def get_visits(self, search: str = "", mood: str = "", match_status: str = "", date_filter: str = ""):
        clauses, params = [], []
        if search:
            clauses.append("client_name LIKE ?"); params.append(f"%{search}%")
        if mood:
            clauses.append("mood = ?"); params.append(mood)
        if match_status:
            clauses.append("match_status = ?"); params.append(match_status)
        if date_filter:
            clauses.append("visit_date = ?"); params.append(date_filter)
        query = "SELECT * FROM visits"
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY visit_id DESC"
        with self.connect() as conn:
            return [dict(row) for row in conn.execute(query, params).fetchall()]

    def get_visit(self, visit_id: int):
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM visits WHERE visit_id=?", (visit_id,)).fetchone()
            return dict(row) if row else None

    def update_visit(self, visit_id: int, data: dict):
        with self.connect() as conn:
            conn.execute("""
                UPDATE visits SET client_id=?, client_name=?, visit_date=?, summary=?,
                requirements=?, mood=?, concerns=?, next_action=?, follow_up_date=?,
                original_date_expression=?, match_status=?, follow_up_message=?,
                message_language=?, reference_date=?, needs_manual_review=?,
                updated_at=CURRENT_TIMESTAMP WHERE visit_id=?
            """, (
                data.get("client_id"), data["client_name"], data.get("visit_date"),
                data.get("summary"), self._json_list(data.get("requirements")),
                data.get("mood"), self._json_list(data.get("concerns")),
                data.get("next_action"), data.get("follow_up_date"),
                data.get("original_date_expression"), data.get("match_status"),
                data.get("follow_up_message"), data.get("message_language"),
                data.get("reference_date"), 1 if data.get("needs_manual_review") else 0,
                visit_id,
            ))

    def delete_visit(self, visit_id: int):
        with self.connect() as conn:
            conn.execute("DELETE FROM visits WHERE visit_id=?", (visit_id,))
