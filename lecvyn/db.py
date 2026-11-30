"""Local SQLite persistence for lectures and syllabus material."""
import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "lecvyn.db"
SYLLABUS_CATEGORIES = (
    "Syllabus",
    "Class Notes / PDF",
    "Previous Question Paper (PYQ)",
)


@contextmanager
def _connect() -> Iterator[sqlite3.Connection]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db() -> None:
    with _connect() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS lectures (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject TEXT NOT NULL DEFAULT '',
                topic TEXT NOT NULL,
                teacher TEXT NOT NULL DEFAULT '',
                lecture_date TEXT NOT NULL DEFAULT '',
                start_time TEXT NOT NULL DEFAULT '',
                language TEXT NOT NULL DEFAULT 'Auto-detect',
                transcript TEXT NOT NULL DEFAULT '',
                chunks_json TEXT NOT NULL DEFAULT '[]',
                notes TEXT NOT NULL DEFAULT '',
                notes_language TEXT NOT NULL DEFAULT 'English',
                quiz_json TEXT NOT NULL DEFAULT '[]',
                quiz_language TEXT NOT NULL DEFAULT 'English',
                flashcards_json TEXT NOT NULL DEFAULT '[]',
                flashcards_language TEXT NOT NULL DEFAULT 'English',
                coverage_json TEXT NOT NULL DEFAULT '{}',
                coverage_signature TEXT NOT NULL DEFAULT '',
                is_demo INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS syllabus (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'Syllabus',
                filename TEXT NOT NULL DEFAULT '',
                file_data BLOB,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        lecture_columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(lectures)")
        }
        if "is_demo" not in lecture_columns:
            connection.execute(
                "ALTER TABLE lectures ADD COLUMN is_demo INTEGER NOT NULL DEFAULT 0"
            )
        for column, definition in (
            ("coverage_json", "TEXT NOT NULL DEFAULT '{}'"),
            ("coverage_signature", "TEXT NOT NULL DEFAULT ''"),
            ("notes_language", "TEXT NOT NULL DEFAULT 'English'"),
            ("quiz_language", "TEXT NOT NULL DEFAULT 'English'"),
            ("flashcards_language", "TEXT NOT NULL DEFAULT 'English'"),
        ):
            if column not in lecture_columns:
                connection.execute(f"ALTER TABLE lectures ADD COLUMN {column} {definition}")

        syllabus_columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(syllabus)")
        }
        for column, definition in (
            ("category", "TEXT NOT NULL DEFAULT 'Syllabus'"),
            ("filename", "TEXT NOT NULL DEFAULT ''"),
            ("file_data", "BLOB"),
        ):
            if column not in syllabus_columns:
                connection.execute(f"ALTER TABLE syllabus ADD COLUMN {column} {definition}")


def _lecture(row: sqlite3.Row | None) -> dict | None:
    if row is None:
        return None
    result = dict(row)
    for column in ("chunks_json", "quiz_json", "flashcards_json"):
        result[column.removesuffix("_json")] = json.loads(result.pop(column))
    result["syllabus_coverage"] = json.loads(result.pop("coverage_json"))
    result["is_demo"] = bool(result["is_demo"])
    return result


def save_lecture(lecture: dict) -> int:
    with _connect() as connection:
        cursor = connection.execute(
            """
            INSERT INTO lectures
                (subject, topic, teacher, lecture_date, start_time, language,
                 transcript, chunks_json, notes, notes_language, quiz_json,
                 quiz_language, flashcards_json, flashcards_language, is_demo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                lecture.get("subject", "").strip(),
                lecture["topic"].strip(),
                lecture.get("teacher", "").strip(),
                lecture.get("lecture_date", ""),
                lecture.get("start_time", ""),
                lecture.get("language", "Auto-detect"),
                lecture.get("transcript", ""),
                json.dumps(lecture.get("chunks", []), ensure_ascii=False),
                lecture.get("notes", ""),
                lecture.get("notes_language", "English"),
                json.dumps(lecture.get("quiz", []), ensure_ascii=False),
                lecture.get("quiz_language", "English"),
                json.dumps(lecture.get("flashcards", []), ensure_ascii=False),
                lecture.get("flashcards_language", "English"),
                int(bool(lecture.get("is_demo", False))),
            ),
        )
        return int(cursor.lastrowid)


def update_lecture(lecture_id: int, **fields) -> None:
    allowed = {
        "notes": ("notes", str),
        "notes_language": ("notes_language", str),
        "transcript": ("transcript", str),
        "chunks": ("chunks_json", lambda value: json.dumps(value, ensure_ascii=False)),
        "quiz": ("quiz_json", lambda value: json.dumps(value, ensure_ascii=False)),
        "quiz_language": ("quiz_language", str),
        "flashcards": ("flashcards_json", lambda value: json.dumps(value, ensure_ascii=False)),
        "flashcards_language": ("flashcards_language", str),
        "syllabus_coverage": (
            "coverage_json",
            lambda value: json.dumps(value, ensure_ascii=False),
        ),
        "coverage_signature": ("coverage_signature", str),
    }
    updates = []
    values = []
    for key, value in fields.items():
        if key not in allowed:
            raise ValueError(f"Unsupported lecture field: {key}")
        column, convert = allowed[key]
        updates.append(f"{column} = ?")
        values.append(convert(value))
    if not updates:
        return
    values.append(lecture_id)
    with _connect() as connection:
        cursor = connection.execute(
            f"UPDATE lectures SET {', '.join(updates)} WHERE id = ?", values
        )
        if cursor.rowcount == 0:
            raise LookupError(f"Lecture {lecture_id} was not found")


def get_lecture(lecture_id: int) -> dict | None:
    with _connect() as connection:
        row = connection.execute("SELECT * FROM lectures WHERE id = ?", (lecture_id,)).fetchone()
    return _lecture(row)


def list_lectures(query: str = "", subject: str = "") -> list[dict]:
    clauses = []
    values = []
    if query.strip():
        clauses.append("(topic LIKE ? OR subject LIKE ? OR teacher LIKE ?)")
        pattern = f"%{query.strip()}%"
        values.extend((pattern, pattern, pattern))
    if subject and subject != "All subjects":
        clauses.append("subject = ?")
        values.append(subject)
    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    with _connect() as connection:
        rows = connection.execute(
            f"SELECT * FROM lectures{where} ORDER BY lecture_date DESC, id DESC", values
        ).fetchall()
    return [_lecture(row) for row in rows]


def delete_lecture(lecture_id: int) -> None:
    with _connect() as connection:
        connection.execute("DELETE FROM lectures WHERE id = ?", (lecture_id,))


def save_syllabus(
    subject: str,
    title: str,
    content: str,
    category: str = "Syllabus",
    filename: str = "",
    file_data: bytes | None = None,
) -> int:
    if category not in SYLLABUS_CATEGORIES:
        raise ValueError(f"Unsupported syllabus resource category: {category}")
    with _connect() as connection:
        cursor = connection.execute(
            """
            INSERT INTO syllabus
                (subject, title, content, category, filename, file_data)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                subject.strip(),
                title.strip(),
                content.strip(),
                category,
                filename.strip(),
                file_data,
            ),
        )
        return int(cursor.lastrowid)


def list_syllabus(subject: str = "") -> list[dict]:
    with _connect() as connection:
        if subject:
            rows = connection.execute(
                """
                SELECT id, subject, title, content, category, filename, created_at
                FROM syllabus WHERE subject = ? ORDER BY id DESC
                """,
                (subject,),
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT id, subject, title, content, category, filename, created_at
                FROM syllabus ORDER BY id DESC
                """
            ).fetchall()
    return [dict(row) for row in rows]


def get_syllabus_document(syllabus_id: int) -> dict | None:
    with _connect() as connection:
        row = connection.execute(
            "SELECT filename, title, content, file_data FROM syllabus WHERE id = ?",
            (syllabus_id,),
        ).fetchone()
    return dict(row) if row is not None else None


def delete_syllabus(syllabus_id: int) -> None:
    with _connect() as connection:
        connection.execute("DELETE FROM syllabus WHERE id = ?", (syllabus_id,))


def clear_all_data() -> None:
    with _connect() as connection:
        connection.execute("DELETE FROM lectures")
        connection.execute("DELETE FROM syllabus")
