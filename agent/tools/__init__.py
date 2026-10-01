"""Tool registry. To add a tool: create a module exporting a Tool, register it below."""
from agent.tools.base import Tool
from agent.tools.calculator import calculator_tool
from agent.tools.web_open import web_open_tool
from agent.tools.web_search import web_search_tool

TOOLS: dict[str, Tool] = {
    t.name: t for t in (calculator_tool, web_search_tool, web_open_tool)
}


def get_schemas() -> list[dict]:
    return [t.schema() for t in TOOLS.values()]


def execute(name: str, arguments: dict) -> str:
    tool = TOOLS.get(name)
    if tool is None:
        return f"Unknown tool: {name}"
    try:
        return str(tool.func(**arguments))
    except Exception as error:
        return f"Tool execution error: {error}"
