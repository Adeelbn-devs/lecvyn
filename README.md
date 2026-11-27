# LECVYN: AI Lecture Assistant

LECVYN is a local Streamlit lecture assistant for recorded audio/video and pasted transcripts. It transcribes and chunks lectures, clearly labels on-topic and off-topic passages, and saves lectures locally so students can generate easy-to-revise notes with diagrams, exactly 10 topic-based quiz questions, flashcards, simple explanations, grounded AI tutor answers, and relevance-filtered YouTube recommendations. Generated study materials can be regenerated with a fresh variation for the same topic.

## Setup (once)
1. Install Python 3.10 or newer (python.org). Tick "Add to PATH".
2. Open a terminal in this folder and run:
   ```
   python -m venv venv
   venv\Scripts\activate          (Windows)   |   source venv/bin/activate   (Mac/Linux)
   pip install -r requirements.txt
   ```
3. Install Tesseract OCR and ensure `tesseract.exe` is on PATH (Windows), or install it with `sudo apt install tesseract-ocr` (Linux) / `brew install tesseract` (macOS). This local OCR reads scanned/image-only syllabus PDFs without sending their pages to an online service. Install additional Tesseract language data and set `OCR_LANG` in `.env` for other scripts (for example, `eng+hin`).
4. Configure at least one free LLM provider key in `.env`: `GROQ_API_KEY`, `GEMINI_API_KEY`, or `OPENROUTER_API_KEY`. LECVYN tries Groq models first, then Gemini, then OpenRouter when configured. The default Groq model is `openai/gpt-oss-20b` for faster responses. Optional model overrides are `LLM_MODEL`, `GEMINI_MODEL` (default `gemini-2.5-flash`), and `OPENROUTER_MODEL` (default `nvidia/nemotron-3-ultra-550b-a55b:free`).
   (Optional) YouTube key: Google Cloud Console → enable "YouTube Data API v3" → create API key. Without it, the Videos tab gives YouTube search links.
   (Optional) Install `streamlit-webrtc>=0.79,<1.0` for continuous live microphone capture. Without it, Live class offers Streamlit microphone segments and paced audio/video demo streaming.
5. Run: `streamlit run app.py`  (opens in the browser).

## First test (no audio needed)
Open **Add lecture**, select **Paste transcript**, paste `sample_transcript.txt`, and set the topic to `Database normalization`. Process the lecture, then open **Study** to review chunks and try Notes, Quiz, Ask, and Videos.
The default embedding model is the smaller multilingual MiniLM model for faster setup and lecture processing. Set `EMBED_MODEL=sentence-transformers/LaBSE` in `.env` if you prefer the larger LaBSE model.
In **Study**, choose English, Hindi, or Kannada for generated notes, quizzes, and flashcards. Generating a different language replaces the saved version of that material.

To preview the interface without processing a recording or calling an AI API, open **Home** and click **Load sample subjects, lectures & syllabus**. This adds clearly labelled sample material for seven subjects; the button can safely be used again to restore a missing sample.

Video recommendations fall back to topic-based YouTube search links if the LLM providers or YouTube Data API are unavailable. Notes, quizzes, explanations, and AI answers automatically try each configured LLM provider/model before reporting a request failure.

## Pages
- **Home / Lectures / Study**: browse saved lectures, correct transcript chunks, and review or override off-topic decisions.
- **Add lecture**: process an audio/video recording or pasted transcript.
- **Ask AI / Ask a doubt**: retrieve answers from relevant lecture passages and saved subject resources, including syllabi, class notes, and previous question papers.
- **Live class**: with optional `streamlit-webrtc`, stream microphone audio to the configured ASR backend in 30-second audio batches. Each on-topic batch produces a timestamped short-note section below the live transcript, in the selected Live notes language (English, Hindi, or Kannada). Without WebRTC, record microphone segments with Streamlit or stream an uploaded audio/video file through the same live filtering, notes, and diagrams. Browser microphone access requires localhost or HTTPS; some remote networks also need a TURN server. Groq mode sends audio to Groq; get permission before recording.
- **Syllabus**: upload or paste syllabi, class notes, and previous question papers, selecting the subject and destination folder. Scanned PDF text is OCRed locally and saved in the Data Manager's Syllabus folder.
- **Data Manager**: browse a subject-organized library with separate Syllabus, Notes, and PYQ Papers folders. Notes include uploaded resources and generated lecture notes; saved resources can be searched, previewed, and downloaded. Backup and deletion controls are kept in a separate section.

Lecture data, extracted resource text, and uploaded files are stored in `data/lecvyn.db`. Back up this file if you need to preserve the local library.

## Run the tests
`pip install pytest` then `pytest -q tests`

## Files
| File | Job |
|---|---|
| `lecvyn/asr.py` | speech to text (Whisper via Groq, or local faster-whisper) |
| `lecvyn/chunker.py` | split into ~1 minute chunks |
| `lecvyn/offtopic.py` | off-topic filter (embeddings + cosine similarity) |
| `lecvyn/store.py` | FAISS store + search |
| `lecvyn/llm.py` | notes, quiz, flashcards, doubt answers, video queries |
| `lecvyn/videos.py` | YouTube suggestions |
| `lecvyn/db.py` | local SQLite lecture and syllabus storage |
| `app.py` | Streamlit web app |

## Never upload `.env` to GitHub (it has your keys).
