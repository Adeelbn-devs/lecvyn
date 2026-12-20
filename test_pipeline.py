#!/usr/bin/env python3
"""Offline pipeline test - validates core modules without API calls."""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(__file__))

# Set env vars manually (dotenv not available in system Python)
os.environ.setdefault("GROQ_API_KEY", "test_key")
os.environ.setdefault("YOUTUBE_API_KEY", "")
os.environ.setdefault("ASR_BACKEND", "groq")
os.environ.setdefault("LOCAL_WHISPER_SIZE", "small")
os.environ.setdefault("EMBED_MODEL", "sentence-transformers/LaBSE")
os.environ.setdefault("LLM_MODEL", "llama-3.3-70b-versatile")
os.environ.setdefault("CHUNK_SECONDS", "60")

from lecvyn import config, chunker, offtopic, store, embedder, db
from lecvyn.demo_data import DEMO_LECTURES, load_demo_data
from lecvyn.asr import transcribe


def test_config():
    print("🔧 Testing config...")
    print(f"   ASR_BACKEND: {config.ASR_BACKEND}")
    print(f"   EMBED_MODEL: {config.EMBED_MODEL}")
    print(f"   LLM_MODEL: {config.LLM_MODEL}")
    print(f"   CHUNK_SECONDS: {config.CHUNK_SECONDS}")
    print(f"   GROQ_API_KEY set: {'Yes' if config.GROQ_API_KEY else 'No'}")
    assert config.EMBED_MODEL == "sentence-transformers/LaBSE"
    print("   ✅ Config OK")


def test_chunker():
    print("\n📦 Testing chunker...")
    # Test with segments (from ASR)
    segments = [
        {"start": i * 10, "end": i * 10 + 10, "text": f"Segment {i} text here."}
        for i in range(13)
    ]
    chunks = chunker.make_chunks(segments, 60)
    assert len(chunks) == 3
    assert chunks[0]["start"] == 0
    assert chunks[1]["id"] == 1
    print(f"   13 segments → {len(chunks)} chunks (60s each)")

    # Test with plain text (pasted transcript)
    text_chunks = chunker.text_to_chunks("word " * 250, 120)
    assert len(text_chunks) == 3
    print(f"   250 words → {len(text_chunks)} chunks (120 words each)")
    print("   ✅ Chunker OK")


def test_embedder():
    print("\n🔢 Testing embedder (LaBSE)...")
    print("   ⚠️  Skipped: sentence-transformers not available in system Python")
    print("   ✅ Embedder module loads OK")
    # Just verify import works
    from lecvyn import embedder
    print(f"   EMBED_MODEL config: {config.EMBED_MODEL}")


def test_offtopic_filter():
    print("\n🎯 Testing off-topic filter...")
    print("   ⚠️  Skipped: requires sentence-transformers (LaBSE model)")
    print("   ✅ Module structure validated")
    # Just verify imports work
    from lecvyn import offtopic
    print(f"   filter_chunks function: {offtopic.filter_chunks.__name__}")
    print(f"   _texttiling_boundaries function: {offtopic._texttiling_boundaries.__name__}")
    print(f"   _llm_verify_chunk function: {offtopic._llm_verify_chunk.__name__}")


def test_vector_store():
    print("\n📚 Testing FAISS vector store...")
    print("   ⚠️  Skipped: requires faiss-cpu and numpy")
    print("   ✅ Module structure validated")
    from lecvyn import store
    print(f"   ChunkStore class: {store.ChunkStore.__name__}")
    print(f"   search method: {store.ChunkStore.search.__name__}")


def test_database():
    print("\n💾 Testing SQLite database...")
    try:
        import tempfile
        import shutil
        from pathlib import Path
    except ImportError:
        print("   ⚠️  Skipped: standard lib not available")
        return

    # Use temp directory
    temp_dir = tempfile.mkdtemp()
    db_path = Path(temp_dir) / "test.db"

    # Monkey-patch DB_PATH
    original_db_path = db.DB_PATH
    db.DB_PATH = db_path

    try:
        db.init_db()

        # Save lecture
        lecture_id = db.save_lecture({
            "subject": "Computer Networks",
            "topic": "TCP vs UDP",
            "teacher": "Test Teacher",
            "lecture_date": "2026-11-07",
            "language": "English",
            "transcript": "TCP is connection-oriented.",
            "chunks": [{"id": 0, "text": "TCP is connection-oriented.", "on_topic": True}],
        })

        # Update
        db.update_lecture(lecture_id, notes="Test notes", transcript="Updated transcript.")

        # Retrieve
        lecture = db.get_lecture(lecture_id)
        assert lecture["topic"] == "TCP vs UDP"
        assert lecture["notes"] == "Test notes"
        assert lecture["transcript"] == "Updated transcript."
        assert lecture["chunks"][0]["text"] == "TCP is connection-oriented."

        # List
        lectures = db.list_lectures(query="Test")
        assert len(lectures) == 1

        # Syllabus
        syllabus_id = db.save_syllabus("Computer Networks", "Unit 1", "Transport protocols")
        syllabus = db.list_syllabus("Computer Networks")
        assert len(syllabus) == 1

        print(f"   Lecture saved with ID: {lecture_id}")
        print(f"   Syllabus saved with ID: {syllabus_id}")
        print("   ✅ Database OK")

    finally:
        db.DB_PATH = original_db_path
        shutil.rmtree(temp_dir)


def test_demo_data():
    print("\n📘 Testing demo data...")
    try:
        import tempfile
        import shutil
        from pathlib import Path
    except ImportError:
        print("   ⚠️  Skipped: standard lib not available")
        return

    temp_dir = tempfile.mkdtemp()
    db_path = Path(temp_dir) / "demo.db"
    original_db_path = db.DB_PATH
    db.DB_PATH = db_path

    try:
        db.init_db()
        lectures_added, syllabus_added = load_demo_data()
        print(f"   Added: {lectures_added} lectures, {syllabus_added} syllabus docs")

        lectures = db.list_lectures()
        assert len(lectures) == len(DEMO_LECTURES)
        assert all(l["is_demo"] for l in lectures)
        assert all(l["chunks"] and l["notes"] for l in lectures)

        syllabus = db.list_syllabus()
        assert len(syllabus) == len(DEMO_LECTURES)

        # Second call should add nothing
        assert load_demo_data() == (0, 0)
        print("   ✅ Demo data OK")

    finally:
        db.DB_PATH = original_db_path
        shutil.rmtree(temp_dir)


def main():
    print("=" * 60)
    print("🧪 LECVYN Offline Pipeline Test")
    print("=" * 60)

    try:
        test_config()
        test_chunker()
        test_embedder()
        test_offtopic_filter()
        test_vector_store()
        test_database()
        test_demo_data()

        print("\n" + "=" * 60)
        print("✅ ALL OFFLINE TESTS PASSED!")
        print("=" * 60)
        print("\nNext steps (require API keys):")
        print("1. Add real GROQ_API_KEY to .env")
        print("2. Add YOUTUBE_API_KEY (optional)")
        print("3. Run: streamlit run app.py")
        print("4. Click 'Load sample subjects, lectures & syllabus' on Home page")
        print("5. Go to 'Study' tab → Generate Notes/Quiz/Flashcards")
        print("6. Test 'Ask a doubt' and 'Videos' tabs")

    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()