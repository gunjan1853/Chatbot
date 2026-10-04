-- Long-term memory schema (Step 0). DB file: data/memory.db
-- NOTE: checkpointer ka DB (data/chat_memory.db) alag file hai, library usko own karti hai.
-- Yeh DB sirf hamari memory ke liye hai.

PRAGMA foreign_keys = ON;      -- har connection par ON karna padta hai (SQLite default OFF)
PRAGMA secure_delete = ON;     -- deleted data ko zero karne ki koshish (guarantee nahi)

-- Kaun user hai
CREATE TABLE IF NOT EXISTS users (
    user_id     TEXT PRIMARY KEY,
    created_at  TEXT NOT NULL
);

-- Ek conversation = ek thread. thread -> user mapping yahin hoti hai (ownership check).
CREATE TABLE IF NOT EXISTS threads (
    thread_id        TEXT PRIMARY KEY,
    user_id          TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    created_at       TEXT NOT NULL,
    last_active_at   TEXT NOT NULL,
    summary          TEXT            -- purani baat ka compressed summary; thread ke saath delete
);
CREATE INDEX IF NOT EXISTS idx_threads_user ON threads(user_id);

-- Durable facts: user_id ke under, threads se independent
CREATE TABLE IF NOT EXISTS facts (
    fact_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id            TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    category           TEXT NOT NULL CHECK (category IN
                         ('identity','preference','skill','project','goal','temporary_event')),
    slot               TEXT NOT NULL,
    value              TEXT NOT NULL CHECK (length(value) BETWEEN 1 AND 200),
    value_norm         TEXT NOT NULL,          -- lower+strip, duplicate rokne ke liye
    tags               TEXT NOT NULL DEFAULT '',  -- space-separated, max 3 tags (code validate karta hai)
    created_at         TEXT NOT NULL,
    last_confirmed_at  TEXT NOT NULL,
    expires_at         TEXT                    -- NULL = kabhi expire nahi
);

-- Single-cardinality: identity/preference me (user, category, slot) par sirf ek row
CREATE UNIQUE INDEX IF NOT EXISTS uq_facts_single
    ON facts(user_id, category, slot)
    WHERE category IN ('identity','preference');

-- Multi-cardinality: same value dobara insert nahi hogi (refresh hogi)
CREATE UNIQUE INDEX IF NOT EXISTS uq_facts_multi
    ON facts(user_id, category, slot, value_norm)
    WHERE category IN ('skill','project','goal','temporary_event');

CREATE INDEX IF NOT EXISTS idx_facts_user_expiry ON facts(user_id, expires_at);

-- Audit: fact kyun bana. LLM ko kabhi nahi bhejte. Fact delete -> evidence cascade delete.
CREATE TABLE IF NOT EXISTS evidence (
    evidence_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    fact_id      INTEGER NOT NULL REFERENCES facts(fact_id) ON DELETE CASCADE,
    turn_id      TEXT NOT NULL,
    snippet      TEXT NOT NULL CHECK (length(snippet) <= 200),
    created_at   TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_evidence_fact ON evidence(fact_id);

-- Idempotency: ek turn do baar process na ho. turn_id = HumanMessage.id
CREATE TABLE IF NOT EXISTS processed_turns (
    thread_id     TEXT NOT NULL REFERENCES threads(thread_id) ON DELETE CASCADE,
    turn_id       TEXT NOT NULL,
    processed_at  TEXT NOT NULL,
    PRIMARY KEY (thread_id, turn_id)
);

-- Retrieval Phase 1: FTS5 (BM25). External-content table: text facts me hi rehta hai.
CREATE VIRTUAL TABLE IF NOT EXISTS facts_fts USING fts5(
    value, tags, content='facts', content_rowid='fact_id'
);

CREATE TRIGGER IF NOT EXISTS facts_ai AFTER INSERT ON facts BEGIN
    INSERT INTO facts_fts(rowid, value, tags) VALUES (new.fact_id, new.value, new.tags);
END;
CREATE TRIGGER IF NOT EXISTS facts_ad AFTER DELETE ON facts BEGIN
    INSERT INTO facts_fts(facts_fts, rowid, value, tags)
    VALUES ('delete', old.fact_id, old.value, old.tags);
END;
CREATE TRIGGER IF NOT EXISTS facts_au AFTER UPDATE ON facts BEGIN
    INSERT INTO facts_fts(facts_fts, rowid, value, tags)
    VALUES ('delete', old.fact_id, old.value, old.tags);
    INSERT INTO facts_fts(rowid, value, tags) VALUES (new.fact_id, new.value, new.tags);
END;