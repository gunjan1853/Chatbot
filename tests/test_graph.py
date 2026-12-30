"""Graph ke tests: nakli LLM, asli API call nahi."""
import os

os.environ.setdefault("GROQ_API_KEY", "test-key")

import pytest
from langchain_core.messages import AIMessage, ToolMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

import agent.graph as graph_module

RISKY = {"name": "web_open", "args": {"url": "http://example.com"}, "id": "c1"}
BLOCKED = {"name": "web_open", "args": {"url": "http://localhost"}, "id": "c1"}
MATH = {"name": "calculator", "args": {"expression": "6 * 7"}, "id": "c1"}


class FakeLLM:
    """Pehli baar diya hua tool call maangta hai, uske baad final answer."""

    def __init__(self, call):
        self.call = call
        self.seen = []

    def invoke(self, messages):
        self.seen.append(messages)
        if len(self.seen) == 1:
            return AIMessage(content="", tool_calls=[self.call])
        return AIMessage(content="final answer")


class FakeWebOpen:
    def __init__(self):
        self.calls = []

    def invoke(self, args):
        self.calls.append(args)
        return "page text"


@pytest.fixture
def run(monkeypatch):
    def start(call):
        llm, web = FakeLLM(call), FakeWebOpen()
        monkeypatch.setattr(graph_module, "llm", llm)
        monkeypatch.setitem(graph_module.TOOLS_BY_NAME, "web_open", web)
        graph = graph_module.builder.compile(checkpointer=MemorySaver())
        config = {"configurable": {"thread_id": "t"}, "recursion_limit": 15}
        result = graph.invoke({"messages": [("user", "hi")]}, config)
        return graph, config, result, llm, web

    return start


def tool_text(result):
    return [m.content for m in result["messages"] if isinstance(m, ToolMessage)]


def test_safe_tool_runs_without_approval(run):
    _, _, result, _, _ = run(MATH)
    assert "__interrupt__" not in result
    assert tool_text(result) == ["42"]
    assert result["messages"][-1].content == "final answer"


def test_risky_url_waits_then_runs_after_approve(run):
    graph, config, result, _, web = run(RISKY)
    assert "__interrupt__" in result
    assert web.calls == []
    result = graph.invoke(Command(resume="approve"), config)
    assert web.calls == [{"url": "http://example.com"}]
    assert tool_text(result) == ["page text"]


def test_rejected_call_does_not_run(run):
    graph, config, _, _, web = run(RISKY)
    result = graph.invoke(Command(resume="reject"), config)
    assert web.calls == []
    assert "REJECTED" in tool_text(result)[0]


def test_blocked_url_never_asks_or_runs(run):
    _, _, result, _, web = run(BLOCKED)
    assert "__interrupt__" not in result
    assert web.calls == []
    assert "BLOCKED" in tool_text(result)[0]


def test_conversation_recovers_after_quitting_at_approval(run):
    graph, config, _, llm, web = run(RISKY)
    # user ne approve/reject nahi kiya, naya message bhej diya
    result = graph.invoke({"messages": [("user", "something else")]}, config)
    assert result["messages"][-1].content == "final answer"
    assert web.calls == []
    assert [m.type for m in llm.seen[-1]] == ["system", "human", "ai", "tool", "human"]
