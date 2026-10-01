# Tool-Calling AI Agent

A CLI AI agent (Groq + `openai/gpt-oss-120b`) that can call tools, search the web, open pages,
and remember recent conversation in SQLite.

## Features
- Agent loop with tool calling (max iterations guard)
- Tools: `calculator`, `web_search` (DuckDuckGo), `web_open`
- Persistent chat memory with auto-cleanup (SQLite)

## Setup
```bash
git clone <your-repo-url> && cd toolcall-agent
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env    # then add your GROQ_API_KEY
python main.py
```

## Project structure
```
main.py              CLI entry point
agent/
  config.py          settings & env vars
  prompts.py         system prompt
  memory.py          SQLite chat memory
  core.py            agent loop
  tools/             one file per tool + registry in __init__.py
tests/               pytest tests
```

## Adding a new tool
1. Create `agent/tools/my_tool.py` exporting a `Tool(...)`.
2. Register it in `agent/tools/__init__.py`.
3. Add a test in `tests/`.

## Run tests
```bash
pytest
```

## Roadmap
- [ ] Streaming responses
- [ ] More tools (file reader, code runner)
- [ ] Web UI (FastAPI / Streamlit)
- [ ] Long-term memory (embeddings / vector DB)
