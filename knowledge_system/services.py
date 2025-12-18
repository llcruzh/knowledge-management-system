from __future__ import annotations
from typing import Iterable, Optional

from .db import get_conn
from .models import Note
from .utils import normalize_tags

def _row_to_note(row) -> Note:
    return Note(
        id=row["id"],
        title=row["title"],
        content=row["content"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )

def create_note(title: str, content: str = "", tags: Iterable[str] = (), db_path: str | None = None) -> Note:
    title = (title or "").strip()
    if not title:
        raise ValueError("Title cannot be empty.")
    content = (content or "").strip()
    tag_list = normalize_tags(tags)

    with get_conn(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO notes(title, content) VALUES(?, ?)",
            (title, content),
        )
        note_id = int(cur.lastrowid)

        for tag in tag_list:
            conn.execute("INSERT OR IGNORE INTO tags(name) VALUES(?)", (tag,))
            tag_id = conn.execute("SELECT id FROM tags WHERE name = ?", (tag,)).fetchone()["id"]
            conn.execute("INSERT OR IGNORE INTO note_tags(note_id, tag_id) VALUES(?,?)", (note_id, tag_id))

        row = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
        return _row_to_note(row)

def get_note(note_id: int, db_path: str | None = None) -> Optional[Note]:
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
        return _row_to_note(row) if row else None

def list_notes(tag: str | None = None, limit: int = 50, offset: int = 0, db_path: str | None = None) -> list[Note]:
    join = ""
    where = ""
    params: list[object] = []

    if tag:
        join = """
          JOIN note_tags nt ON nt.note_id = n.id
          JOIN tags t ON t.id = nt.tag_id
        """
        where = "WHERE t.name = ?"
        params.append(tag.strip().lower())

    sql = f"""
      SELECT DISTINCT n.*
      FROM notes n
      {join}
      {where}
      ORDER BY n.updated_at DESC
      LIMIT ? OFFSET ?
    """
    params.extend([int(limit), int(offset)])

    with get_conn(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()
        return [_row_to_note(r) for r in rows]

def update_note(
    note_id: int,
    title: str | None = None,
    content: str | None = None,
    add_tags: Iterable[str] = (),
    remove_tags: Iterable[str] = (),
    db_path: str | None = None,
) -> Note:
    updates = []
    params: list[object] = []

    if title is not None:
        t = title.strip()
        if not t:
            raise ValueError("Title cannot be empty.")
        updates.append("title = ?")
        params.append(t)

    if content is not None:
        updates.append("content = ?")
        params.append(content.strip())

    updates.append("updated_at = datetime('now')")

    with get_conn(db_path) as conn:
        exists = conn.execute("SELECT 1 FROM notes WHERE id = ?", (note_id,)).fetchone()
        if not exists:
            raise ValueError(f"Note {note_id} not found.")

        if len(updates) > 1:  # more than just updated_at
            sql = f"UPDATE notes SET {', '.join(updates)} WHERE id = ?"
            conn.execute(sql, (*params, note_id))
        else:
            # allow tag-only updates
            conn.execute("UPDATE notes SET updated_at = datetime('now') WHERE id = ?", (note_id,))

        for tag in normalize_tags(add_tags):
            conn.execute("INSERT OR IGNORE INTO tags(name) VALUES(?)", (tag,))
            tag_id = conn.execute("SELECT id FROM tags WHERE name = ?", (tag,)).fetchone()["id"]
            conn.execute("INSERT OR IGNORE INTO note_tags(note_id, tag_id) VALUES(?,?)", (note_id, tag_id))

        for tag in normalize_tags(remove_tags):
            row = conn.execute("SELECT id FROM tags WHERE name = ?", (tag,)).fetchone()
            if row:
                conn.execute("DELETE FROM note_tags WHERE note_id = ? AND tag_id = ?", (note_id, row["id"]))

        row = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
        return _row_to_note(row)

def delete_note(note_id: int, db_path: str | None = None) -> None:
    with get_conn(db_path) as conn:
        cur = conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        if cur.rowcount == 0:
            raise ValueError(f"Note {note_id} not found.")

def get_note_tags(note_id: int, db_path: str | None = None) -> list[str]:
    with get_conn(db_path) as conn:
        rows = conn.execute(
            """
            SELECT t.name
            FROM tags t
            JOIN note_tags nt ON nt.tag_id = t.id
            WHERE nt.note_id = ?
            ORDER BY t.name ASC
            """,
            (note_id,),
        ).fetchall()
        return [r["name"] for r in rows]
