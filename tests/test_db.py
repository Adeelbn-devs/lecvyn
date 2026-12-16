from lecvyn import db


def test_lecture_and_syllabus_persist(monkeypatch, tmp_path):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "lecvyn.sqlite3")
    db.init_db()

    lecture_id = db.save_lecture(
        {
            "subject": "Computer Networks",
            "topic": "TCP vs UDP",
            "teacher": "Anusha",
            "lecture_date": "2026-11-07",
            "language": "English",
            "transcript": "TCP is connection-oriented.",
            "chunks": [{"id": 0, "text": "TCP is connection-oriented.", "on_topic": True}],
        }
    )
    corrected = [{"id": 0, "text": "Corrected transcript.", "on_topic": True}]
    db.update_lecture(
        lecture_id,
        notes="TCP uses a reliable connection.",
        transcript="Corrected transcript.",
        chunks=corrected,
        syllabus_coverage={
            "covered_topics": ["Reliable delivery"],
            "missed_or_pending_topics": [],
            "important_pyq_matches": [],
            "missing_context_alert": "",
        },
        coverage_signature="coverage-v1",
        notes_language="Hindi",
        quiz_language="Kannada",
        flashcards_language="Hindi",
    )
    lecture = db.get_lecture(lecture_id)

    assert lecture["topic"] == "TCP vs UDP"
    assert lecture["chunks"][0]["text"] == "Corrected transcript."
    assert lecture["transcript"] == "Corrected transcript."
    assert lecture["notes"] == "TCP uses a reliable connection."
    assert lecture["notes_language"] == "Hindi"
    assert lecture["quiz_language"] == "Kannada"
    assert lecture["flashcards_language"] == "Hindi"
    assert lecture["syllabus_coverage"]["covered_topics"] == ["Reliable delivery"]
    assert lecture["coverage_signature"] == "coverage-v1"
    assert db.list_lectures(query="Anusha")[0]["id"] == lecture_id

    syllabus_id = db.save_syllabus(
        "Computer Networks",
        "Unit 1",
        "Transport protocols",
        category="Previous Question Paper (PYQ)",
        filename="unit-1.pdf",
        file_data=b"%PDF-1.7 sample",
    )
    saved_resource = db.list_syllabus("Computer Networks")[0]
    assert saved_resource["id"] == syllabus_id
    assert saved_resource["category"] == "Previous Question Paper (PYQ)"
    assert saved_resource["filename"] == "unit-1.pdf"
    assert db.get_syllabus_document(syllabus_id)["file_data"] == b"%PDF-1.7 sample"

    db.delete_lecture(lecture_id)
    db.delete_syllabus(syllabus_id)
    assert db.list_lectures() == []
    assert db.list_syllabus() == []


def test_init_db_migrates_existing_syllabus_table(monkeypatch, tmp_path):
    import sqlite3

    database_path = tmp_path / "legacy.sqlite3"
    monkeypatch.setattr(db, "DB_PATH", database_path)
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            """
            CREATE TABLE syllabus (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE lectures (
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
                quiz_json TEXT NOT NULL DEFAULT '[]',
                flashcards_json TEXT NOT NULL DEFAULT '[]',
                is_demo INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.execute("INSERT INTO lectures (topic) VALUES (?)", ("Legacy lecture",))
        connection.execute(
            "INSERT INTO syllabus (subject, title, content) VALUES (?, ?, ?)",
            ("Computer Networks", "Old syllabus", "TCP and UDP"),
        )

    db.init_db()

    migrated = db.list_syllabus("Computer Networks")[0]
    assert migrated["category"] == "Syllabus"
    assert migrated["filename"] == ""
    assert db.get_syllabus_document(migrated["id"])["file_data"] is None
    with db._connect() as connection:
        lecture_columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(lectures)")
        }
    assert {"coverage_json", "coverage_signature"} <= lecture_columns
    assert {
        "notes_language",
        "quiz_language",
        "flashcards_language",
    } <= lecture_columns
    assert db.get_lecture(1)["notes_language"] == "English"
    assert db.get_lecture(1)["quiz_language"] == "English"
    assert db.get_lecture(1)["flashcards_language"] == "English"


def test_update_rejects_unexpected_fields(monkeypatch, tmp_path):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "lecvyn.sqlite3")
    db.init_db()

    try:
        db.update_lecture(1, topic="unexpected")
    except ValueError as error:
        assert "Unsupported lecture field" in str(error)
    else:
        raise AssertionError("Unsupported update field was accepted")
