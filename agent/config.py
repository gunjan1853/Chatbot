import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # .env file se GROQ_API_KEY environment mein load karta hai

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)  # folder na ho to bana do

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
MODEL_NAME = "openai/gpt-oss-120b"
TEMPERATURE = 0  # tool calling mein deterministic output better hota hai

DB_PATH = str(DATA_DIR / "chat_memory.db")

MEMORY_DB_PATH = str(DATA_DIR / "memory.db")
LOCAL_USER_ID = "local"
DEFAULT_THREAD_ID = "cli-user-1"

MAX_HISTORY_MESSAGES = 20   # LLM ko sirf last 20 messages bhejenge (context window bachane ke liye)
MAX_PAGE_CHARS = 4000       # web page ka text itna hi rakhenge
RECURSION_LIMIT = 15        # agent <-> tools loop kitni baar chal sakta hai (infinite loop guard)

# Inn tools ke liye human approval mangenge (HITL)
SENSITIVE_TOOLS = {"web_open"}

# ---------- Voice ----------
SAMPLE_RATE = 16000                    # Whisper 16 kHz pe best chalta hai
STT_MODEL = "whisper-large-v3-turbo"   # Groq pe fast + free tier
STT_LANGUAGE = None                    # None = auto-detect. "en" ya "hi" force karne ke liye
TTS_RATE = 175                         # words per minute (default ~200, thoda slow = clear)
MAX_SPEAK_CHARS = 600                  # lamba jawab poora nahi bolenge

# ---------- URL safety policy ----------
# Unknown domain pe kya karein? "allow" = seedha chalao, "ask" = approval maango
UNKNOWN_DOMAIN_ACTION = "allow"

# Ye tools hamesha approval maangenge (future ke liye, jaise code runner)
ALWAYS_ASK_TOOLS = set()

# Trusted domains (https pe seedha allow). Subdomains bhi chalte hain (en.wikipedia.org)
TRUSTED_DOMAINS = {
    "wikipedia.org", "github.com", "python.org", "stackoverflow.com",
    "arxiv.org", "pypi.org", "huggingface.co", "geeksforgeeks.org",
    "mozilla.org", "langchain.com", "groq.com",
    "edu", "ac.in", "gov.in",
}

# URL (host + path) mein ye words dikhe to approval maango
RISKY_KEYWORDS = {
    "torrent", "warez", "crack", "keygen", "pirate", "porn", "xxx",
    "casino", "betting", "darkweb",
}

# Aksar misuse hone wale TLDs
SUSPICIOUS_TLDS = {".onion", ".zip", ".tk", ".ml", ".ga", ".cf", ".gq"}

# URL shorteners: asli destination chhupa rehta hai
URL_SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "cutt.ly"}