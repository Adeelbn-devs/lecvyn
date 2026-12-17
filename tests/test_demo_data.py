from lecvyn import db
from lecvyn.demo_data import DEMO_LECTURES, load_demo_data


def test_demo_data_loads_once_and_includes_subject_lectures(monkeypatch, tmp_path):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "demo.sqlite3")
    db.init_db()

    assert load_demo_data() == (len(DEMO_LECTURES), len(DEMO_LECTURES))
    assert load_demo_data() == (0, 0)

    lectures = db.list_lectures()
    syllabus = db.list_syllabus()
    assert {lecture["subject"] for lecture in lectures} == {
        sample["subject"] for sample in DEMO_LECTURES
    }
    assert all(lecture["is_demo"] for lecture in lectures)
    assert all(lecture["chunks"] and lecture["notes"] for lecture in lectures)
    assert len(syllabus) == len(DEMO_LECTURES)
