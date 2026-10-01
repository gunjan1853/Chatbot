"""Central configuration. Change settings here, not scattered across code."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
MODEL = os.getenv("MODEL", "openai/gpt-oss-120b")

MAX_TOOL_ITERATIONS = 8
RECENT_MESSAGES = 20
RETENTION_DAYS = 7
DB_PATH = BASE_DIR / "data" / "agent_memory.db"

SEARCH_MAX_RESULTS = 5
MAX_PAGE_CHARS = 12000
REQUEST_TIMEOUT = 10


def require_api_key() -> str:
    if not GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY not found. Copy .env.example to .env and fill it in.")
    return GROQ_API_KEY
