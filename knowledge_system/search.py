from __future__ import annotations
from .db import get_conn
from .models import Note

def _row_to_note(row) -> Note:
    return Note(
        id=row["id"],
        title=row["title"],
        content=row["content"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )

def search_notes(query: str, limit: int = 50, offset: int = 0, db_path: str | None = None) -> list[Note]:
    q = (query or "").strip()
    if not q:
        return []
    like = f"%{q}%"
    with get_conn(db_path) as conn:
        rows = conn.execute(
            """
            SELECT DISTINCT n.*
            FROM notes n
            WHERE n.title LIKE ? OR n.content LIKE ?
            ORDER BY n.updated_at DESC
            LIMIT ? OFFSET ?
            """,
            (like, like, int(limit), int(offset)),
        ).fetchall()
        return [_row_to_note(r) for r in rows]
