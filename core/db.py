from dataclasses import dataclass
import os
from pathlib import Path
import sqlite3


@dataclass(frozen=True)
class Teacher:
    id: int
    full_name: str
    max_link: str
    department: str
    note: str
    aliases: str = ""


def _db_path() -> Path:
    path = Path(os.getenv("DB_PATH", "data/teachers.db"))
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    return conn


def _norm(value: str) -> str:
    return value.strip().lower().replace("ё", "е")


def _row_to_teacher(row: sqlite3.Row) -> Teacher:
    return Teacher(
        id=int(row["id"]),
        full_name=row["full_name"],
        max_link=row["max_link"],
        department=row["department"],
        note=row["note"],
        aliases=row["aliases"],
    )


def init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS teachers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                max_link TEXT NOT NULL,
                department TEXT NOT NULL DEFAULT '',
                note TEXT NOT NULL DEFAULT '',
                aliases TEXT NOT NULL DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        cols = {
            row["name"] for row in conn.execute("PRAGMA table_info(teachers)").fetchall()
        }
        if "aliases" not in cols:
            conn.execute(
                "ALTER TABLE teachers ADD COLUMN aliases TEXT NOT NULL DEFAULT ''"
            )


def list_teachers() -> list[Teacher]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, full_name, max_link, department, note, aliases FROM teachers ORDER BY full_name"
        ).fetchall()
    return [_row_to_teacher(r) for r in rows]


def search_teachers(query: str) -> list[Teacher]:
    needle = _norm(query)
    if not needle:
        return []
    return [
        t
        for t in list_teachers()
        if (
            needle in _norm(t.full_name)
            or needle in _norm(t.department)
            or needle in _norm(t.note)
            or needle in _norm(t.aliases)
        )
    ]


def get_teacher(teacher_id: int) -> Teacher | None:
    with _connect() as conn:
        row = conn.execute(
            "SELECT id, full_name, max_link, department, note, aliases FROM teachers WHERE id = ?",
            (teacher_id,),
        ).fetchone()
    return _row_to_teacher(row) if row else None


def add_teacher(
    full_name: str,
    max_link: str,
    department: str = "",
    note: str = "",
    aliases: str = "",
) -> Teacher:
    with _connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO teachers (full_name, max_link, department, note, aliases)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                full_name.strip(),
                max_link.strip(),
                department.strip(),
                note.strip(),
                aliases.strip(),
            ),
        )
        teacher_id = int(cur.lastrowid)
    return Teacher(
        id=teacher_id,
        full_name=full_name.strip(),
        max_link=max_link.strip(),
        department=department.strip(),
        note=note.strip(),
        aliases=aliases.strip(),
    )


def update_teacher(
    teacher_id: int,
    *,
    full_name: str | None = None,
    max_link: str | None = None,
    department: str | None = None,
    note: str | None = None,
    aliases: str | None = None,
) -> Teacher | None:
    fields: list[str] = []
    values: list[str | int] = []

    if full_name is not None:
        fields.append("full_name = ?")
        values.append(full_name.strip())
    if max_link is not None:
        fields.append("max_link = ?")
        values.append(max_link.strip())
    if department is not None:
        fields.append("department = ?")
        values.append(department.strip())
    if note is not None:
        fields.append("note = ?")
        values.append(note.strip())
    if aliases is not None:
        fields.append("aliases = ?")
        values.append(aliases.strip())

    if not fields:
        return get_teacher(teacher_id)

    values.append(teacher_id)
    with _connect() as conn:
        conn.execute(
            f"UPDATE teachers SET {', '.join(fields)} WHERE id = ?",
            values,
        )
    return get_teacher(teacher_id)


def delete_teacher(teacher_id: int) -> bool:
    with _connect() as conn:
        cur = conn.execute("DELETE FROM teachers WHERE id = ?", (teacher_id,))
        return cur.rowcount > 0
