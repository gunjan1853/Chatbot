from agent.memory import ChatMemory


def test_save_and_recent_order(tmp_path):
    mem = ChatMemory(tmp_path / "t.db")
    mem.save("user", "hi")
    mem.save("assistant", "hello")
    assert mem.recent() == [
        {"role": "user", "content": "hi"},
        {"role": "assistant", "content": "hello"},
    ]


def test_recent_limit(tmp_path):
    mem = ChatMemory(tmp_path / "t.db")
    for i in range(5):
        mem.save("user", str(i))
    assert [m["content"] for m in mem.recent(2)] == ["3", "4"]


def test_cleanup_removes_old(tmp_path):
    mem = ChatMemory(tmp_path / "t.db")
    mem.save("user", "old")
    with mem._connect() as c:
        c.execute("UPDATE chat_history SET created_at='2000-01-01 00:00:00'")
    mem.save("user", "new")
    assert mem.cleanup(7) == 1
    assert [m["content"] for m in mem.recent()] == ["new"]
