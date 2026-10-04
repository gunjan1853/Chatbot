"""MemoryService: CLI / FastAPI / Web / Voice sab isi ko call karenge.

Status:
  Step 1 (DONE): users, threads, ownership check
  Step 2-5 (TODO): observe, recall, forget, retention, purge

Rule: har method me user_id EXPLICIT hai (CLI me bhi "local"), taaki baad me
multi-user banane par API change na karni pade.
"""
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

_SCHEMA_PATH = Path(__file__).with_name("schema.sql")


@dataclass(frozen=True)
class ProposedChange:
    """LLM extractor ka output. Sirf PROPOSAL hai, final decision policy.py leta hai."""
    op: str                     # add | replace | remove
    category: str
    slot: str
    value: str
    evidence: str               # user message ka chhota snippet (<=200 chars)
    tags: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Fact:
    fact_id: int
    category: str
    slot: str
    value: str
    last_confirmed_at: datetime
    expires_at: Optional[datetime]


@dataclass(frozen=True)
class RecallResult:
    core: list[Fact]            # Tier A: identity + preferences (max ~8)
    relevant: list[Fact]        # Tier B: query-matched (max ~5, threshold ke upar)

    def as_prompt_block(self) -> str:
        """Prompt me INFORMATION ke roop me, instruction ke roop me nahi. (Step 4)"""
        raise NotImplementedError("Step 4")


class MemoryService:
    def __init__(
        self,
        db_path,
        extractor: Optional[Callable[[str], list[ProposedChange]]] = None,
        clock: Optional[Callable[[], datetime]] = None,
    ):
        """extractor: callable(user_message) -> list[ProposedChange]  (inject, test easy)
        clock: callable() -> datetime  (tests me fake time dene ke liye)"""
        self._db_path = str(db_path)
        self._extractor = extractor
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._init_schema()

    # ------------------------------------------------------------------ internals
    @contextmanager
    def _tx(self):
        """Ek transaction. Success -> commit, exception -> rollback, hamesha close.

        foreign_keys PRAGMA har connection par ON karna padta hai (SQLite default OFF),
        warna ON DELETE CASCADE chalega hi nahi.
        """
        conn = sqlite3.connect(self._db_path)
        try:
            conn.execute("PRAGMA foreign_keys = ON")
            conn.execute("PRAGMA secure_delete = ON")
            with conn:  # commit / rollback
                yield conn
        finally:
            conn.close()

    def _init_schema(self) -> None:
        Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self._db_path)
        try:
            conn.executescript(_SCHEMA_PATH.read_text(encoding="utf-8"))
        finally:
            conn.close()

    def _now(self) -> str:
        return self._clock().isoformat()

    @staticmethod
    def _require_ids(*ids: str) -> None:
        for i in ids:
            if not isinstance(i, str) or not i.strip():
                raise ValueError("user_id / thread_id must be non-empty strings")

    # ------------------------------------------------- identity / ownership (Step 1)
    def ensure_user(self, user_id: str) -> None:
        self._require_ids(user_id)
        with self._tx() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO users(user_id, created_at) VALUES (?, ?)",
                (user_id, self._now()),
            )

    def ensure_thread(self, user_id: str, thread_id: str) -> None:
        """Thread banao (agar naya hai) ya check karo ki yeh isi user ka hai.

        Dusre user ka thread_id claim karne par PermissionError.
        Sab kuch ek transaction me: fail hua to user row bhi rollback ho jati hai.
        """
        self._require_ids(user_id, thread_id)
        now = self._now()
        with self._tx() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO users(user_id, created_at) VALUES (?, ?)",
                (user_id, now),
            )
            # Naya thread -> insert. Pehle se hai -> ignore (owner neeche check hoga).
            conn.execute(
                "INSERT OR IGNORE INTO threads(thread_id, user_id, created_at, last_active_at) "
                "VALUES (?, ?, ?, ?)",
                (thread_id, user_id, now, now),
            )
            owner = conn.execute(
                "SELECT user_id FROM threads WHERE thread_id = ?", (thread_id,)
            ).fetchone()[0]
            if owner != user_id:
                raise PermissionError("thread does not belong to this user")
            conn.execute(
                "UPDATE threads SET last_active_at = ? WHERE thread_id = ?",
                (now, thread_id),
            )

    def assert_owns(self, user_id: str, thread_id: str) -> None:
        """Server har request par yeh call kare. Checkpointer khud access control nahi karta.

        'thread nahi mila' aur 'kisi aur ka hai' dono par same error (existence leak nahi).
        """
        self._require_ids(user_id, thread_id)
        with self._tx() as conn:
            row = conn.execute(
                "SELECT user_id FROM threads WHERE thread_id = ?", (thread_id,)
            ).fetchone()
        if row is None or row[0] != user_id:
            raise PermissionError("thread does not belong to this user")

    # -------------------------------------------- read path (Step 4) -- NOT YET
    def recall(self, user_id: str, query: str) -> RecallResult:
        """Hamesha expires_at > now check kare (cleanup par depend nahi)."""
        raise NotImplementedError("Step 4")

    # ------------------------------------------- write path (Step 2-3) -- NOT YET
    def observe(self, user_id: str, thread_id: str, turn_id: str, user_message: str) -> int:
        """Sirf user ka raw message (assistant/tool/web text kabhi nahi: poisoning).
        Ek transaction: processed check -> extract -> validate -> write facts+evidence
        -> processed_turns mark -> commit."""
        raise NotImplementedError("Step 2-3")

    # ----------------------------------------------- user control (Step 5) -- NOT YET
    def list_facts(self, user_id: str) -> list[Fact]:
        raise NotImplementedError("Step 5")

    def forget(self, user_id: str, *, fact_id: Optional[int] = None,
               category: Optional[str] = None, value: Optional[str] = None) -> int:
        raise NotImplementedError("Step 5")

    def delete_thread(self, user_id: str, thread_id: str) -> None:
        """threads row + summary + processed_turns. Checkpointer data alag delete hota hai
        (checkpointer.delete_thread) -- caller dono call kare."""
        raise NotImplementedError("Step 5")

    def export(self, user_id: str) -> dict:
        raise NotImplementedError("Step 5")

    def purge_user(self, user_id: str) -> None:
        """users row delete -> CASCADE: facts, evidence, threads, processed_turns."""
        raise NotImplementedError("Step 5")

    def run_retention(self) -> int:
        """Idempotent. Expired facts delete. Return: delete count."""
        raise NotImplementedError("Step 5")