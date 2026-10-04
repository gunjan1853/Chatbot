import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from memory.service import MemoryService


def make(tmp_path, clock=None):
    return MemoryService(tmp_path / "memory.db", clock=clock)


def rows(svc, sql, args=()):
    conn = sqlite3.connect(svc._db_path)
    try:
        return conn.execute(sql, args).fetchall()
    finally:
        conn.close()


def test_ensure_thread_creates_user_and_thread(tmp_path):
    svc = make(tmp_path)
    svc.ensure_thread("local", "t1")
    assert rows(svc, "SELECT user_id FROM users") == [("local",)]
    assert rows(svc, "SELECT thread_id, user_id FROM threads") == [("t1", "local")]


def test_ensure_thread_is_idempotent(tmp_path):
    svc = make(tmp_path)
    svc.ensure_thread("local", "t1")
    svc.ensure_thread("local", "t1")
    assert rows(svc, "SELECT count(*) FROM threads") == [(1,)]
    assert rows(svc, "SELECT count(*) FROM users") == [(1,)]


def test_one_user_many_threads(tmp_path):
    svc = make(tmp_path)
    svc.ensure_thread("local", "a")
    svc.ensure_thread("local", "b")
    assert rows(svc, "SELECT count(*) FROM threads WHERE user_id='local'") == [(2,)]


def test_other_user_cannot_claim_thread(tmp_path):
    svc = make(tmp_path)
    svc.ensure_thread("alice", "t1")
    with pytest.raises(PermissionError):
        svc.ensure_thread("bob", "t1")
    # failed attempt ne bob ki user row nahi chhodi (rollback), aur owner badla nahi
    assert rows(svc, "SELECT user_id FROM users") == [("alice",)]
    assert rows(svc, "SELECT user_id FROM threads WHERE thread_id='t1'") == [("alice",)]


def test_assert_owns(tmp_path):
    svc = make(tmp_path)
    svc.ensure_thread("alice", "t1")
    svc.assert_owns("alice", "t1")  # no error
    with pytest.raises(PermissionError):
        svc.assert_owns("bob", "t1")
    with pytest.raises(PermissionError):
        svc.assert_owns("alice", "does-not-exist")


def test_last_active_updates(tmp_path):
    t0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
    times = iter([t0, t0 + timedelta(hours=1)])  # ensure_thread har call me clock 1 baar padhta hai
    svc = make(tmp_path, clock=lambda: next(times))
    svc.ensure_thread("local", "t1")
    svc.ensure_thread("local", "t1")
    (created, last), = rows(svc, "SELECT created_at, last_active_at FROM threads")
    assert created != last


def test_deleting_user_cascades_to_threads(tmp_path):
    # Yeh test verify karta hai ki PRAGMA foreign_keys sach me ON hai
    svc = make(tmp_path)
    svc.ensure_thread("local", "t1")
    with svc._tx() as conn:
        conn.execute("DELETE FROM users WHERE user_id='local'")
    assert rows(svc, "SELECT count(*) FROM threads") == [(0,)]


@pytest.mark.parametrize("user_id,thread_id", [("", "t"), ("u", ""), ("  ", "t")])
def test_empty_ids_rejected(tmp_path, user_id, thread_id):
    svc = make(tmp_path)
    with pytest.raises(ValueError):
        svc.ensure_thread(user_id, thread_id)