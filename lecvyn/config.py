import os

# Try to load .env if python-dotenv is available (optional)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv not installed, use system env vars directly

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "nvidia/nemotron-3-ultra-550b-a55b:free")
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY", "")
ASR_BACKEND = os.getenv("ASR_BACKEND", "groq")
LOCAL_WHISPER_SIZE = os.getenv("LOCAL_WHISPER_SIZE", "small")
LOCAL_ASR_MODEL = os.getenv("LOCAL_ASR_MODEL", "Dafisns/whisper-turbo-multilingual-cf-ct2")
EMBED_MODEL = os.getenv("EMBED_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
LLM_MODEL = os.getenv("LLM_MODEL", "openai/gpt-oss-20b")
ASR_MODEL = os.getenv("ASR_MODEL", "whisper-large-v3-turbo")
OCR_LANG = os.getenv("OCR_LANG", "eng")
CHUNK_SECONDS = int(os.getenv("CHUNK_SECONDS", "60"))