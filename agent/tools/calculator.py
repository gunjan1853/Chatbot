from agent.tools.base import Tool


def multiply(a: int, b: int) -> int:
    return a * b


calculator_tool = Tool(
    name="calculator",
    description="Multiply two numbers. Use this for arithmetic multiplication.",
    parameters={
        "type": "object",
        "properties": {
            "a": {"type": "integer", "description": "First number"},
            "b": {"type": "integer", "description": "Second number"},
        },
        "required": ["a", "b"],
    },
    func=multiply,
)
