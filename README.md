# Tool-Calling AI Agent (LangGraph)

A command-line AI agent built with **LangGraph** and **Groq** (`openai/gpt-oss-120b`).
It can do math, search the web, and open web pages. Sensitive actions require
**human approval** before they run, and conversations are **persisted in SQLite**.

## Features

- **LangGraph state graph**: an `agent` node (LLM) and a `tools` node connected in a ReAct-style loop
- **Tool calling**: `calculator`, `web_search` (DuckDuckGo), `web_open`
- **Human-in-the-loop (HITL)**: sensitive tools pause the graph with `interrupt()` and resume after you approve or reject
- **Persistent memory**: SQLite checkpointer, with conversations stored per `thread_id`
- **Safe calculator**: evaluates math via the `ast` module, never `eval()`
- **Loop guard**: `recursion_limit` stops runaway agent-tool loops
- **History trimming**: only the last N messages are sent to the LLM to save context
- **Tests**: pytest suite for the calculator tool

## How it works

```mermaid
flowchart LR
    S([START]) --> A[agent node<br/>LLM call]
    A -- tool calls requested --> T[tools node<br/>approval + execution]
    T --> A
    A -- final answer --> E([END])
```

1. The user message enters the graph's **state** (a list of messages).
2. The **agent node** sends the trimmed history to the LLM.
3. If the LLM requests tools, a **conditional edge** routes to the **tools node**.
4. For tools listed in `SENSITIVE_TOOLS`, the node calls `interrupt()` and the graph pauses.
5. The CLI asks you to `approve` or `reject`, then resumes with `Command(resume=...)`.
6. Tool results go back to the agent, which loops until it produces a final answer.
7. After every step, the state is checkpointed to SQLite, so memory survives restarts.

## Tech stack

Python, LangGraph, LangChain Core, langchain-groq, Groq API, SQLite, DuckDuckGo (`ddgs`), pytest

## Setup

**Prerequisites:** Python 3.10+ and a [Groq API key](https://console.groq.com/).

```bash
git clone <your-repo-url>
cd toolcall-agent

python -m venv venv
# Windows (PowerShell):
venv\Scripts\activate
# macOS / Linux:
source venv/bin/activate

pip install -r requirements.txt
```

Create your environment file:

```bash
# Windows
copy .env.example .env
# macOS / Linux
cp .env.example .env
```

Then open `.env` and set your key:

```
GROQ_API_KEY=your_key_here
```

## Usage

```bash
python main.py
```

Example session:

```
You: What is (23 * 47) ** 2?
AI:
(23 * 47) ** 2 = 1,168,561

You: Open https://example.com and summarize it

⚠️  Human approval required
Agent wants to run web_open({'url': 'https://example.com'})
Approve? (approve/reject): approve

AI:
The page is a placeholder domain used for documentation examples...
```

Type `exit` or `quit` to leave. Your conversation is saved, so the next run
continues from where you stopped.

## Tools

| Tool | Description | Needs approval |
|---|---|---|
| `calculator` | Safely evaluates math expressions (`+ - * / ** % //`) | No |
| `web_search` | DuckDuckGo search, returns top 5 results | No |
| `web_open` | Fetches a URL and returns readable text (truncated) | **Yes** |

## Project structure

```
toolcall-agent/
├── main.py                 # CLI entry point, handles interrupt/resume loop
├── agent/
│   ├── config.py           # settings and environment variables
│   ├── prompts.py          # system prompt
│   ├── graph.py            # LangGraph: state, nodes, edges, checkpointer
│   └── tools/
│       ├── __init__.py     # TOOLS list and TOOLS_BY_NAME registry
│       ├── calculator.py
│       ├── web_search.py
│       └── web_open.py
├── data/                   # chat_memory.db is created here (git-ignored)
├── tests/
│   └── test_calculator.py
├── requirements.txt
└── .env.example
```

## Configuration

All settings live in `agent/config.py`:

| Setting | Default | Purpose |
|---|---|---|
| `MODEL_NAME` | `openai/gpt-oss-120b` | Groq model used by the agent |
| `TEMPERATURE` | `0` | Deterministic output for reliable tool calls |
| `MAX_HISTORY_MESSAGES` | `20` | Messages sent to the LLM per call |
| `MAX_PAGE_CHARS` | `4000` | Max characters returned by `web_open` |
| `RECURSION_LIMIT` | `15` | Max graph steps per turn (loop guard) |
| `SENSITIVE_TOOLS` | `{"web_open"}` | Tools that require human approval |

## Adding a new tool

1. Create `agent/tools/my_tool.py` using the `@tool` decorator. The docstring is shown to the LLM, so describe clearly when to use the tool.

```python
   from langchain_core.tools import tool

   @tool
   def my_tool(arg: str) -> str:
       """Describe what this tool does and when to use it."""
       return "result"
```

2. Register it in `agent/tools/__init__.py` by adding it to the `TOOLS` list.
3. If it needs human approval, add its name to `SENSITIVE_TOOLS` in `agent/config.py`.
4. Add a test in `tests/`.

## Running tests

```bash
pytest
```

## Resetting memory

Delete `data/chat_memory.db`, or change `thread_id` in `main.py`.

## Troubleshooting

| Problem | Fix |
|---|---|
| `No module named 'langgraph.checkpoint.sqlite'` | `pip install langgraph-checkpoint-sqlite` |
| `api_key must be set` | Check that `.env` is in the project root and contains `GROQ_API_KEY` |
| `GraphRecursionError` | The agent hit the step limit; increase `RECURSION_LIMIT` in `config.py` |
| `ImportError: cannot import name 'TOOLS'` | Make sure `agent/tools/__init__.py` defines `TOOLS` and `TOOLS_BY_NAME` |

## Roadmap

- [x] Migrate from a manual agent loop to LangGraph
- [x] Human-in-the-loop approval for sensitive tools
- [x] Persistent memory via SQLite checkpointer
- [ ] Streaming responses (`graph.stream`)
- [ ] More tools (file reader, code runner)
- [ ] Web UI (FastAPI / Streamlit)
- [ ] Long-term memory (embeddings / vector DB)