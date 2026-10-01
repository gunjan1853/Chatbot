"""The agent loop: LLM call -> tool calls -> LLM call -> final answer."""
import json

from groq import Groq

from agent import config, tools
from agent.memory import ChatMemory
from agent.prompts import SYSTEM_PROMPT


class Agent:
    def __init__(self, memory: ChatMemory | None = None):
        self.client = Groq(api_key=config.require_api_key())
        self.memory = memory or ChatMemory()

    def run(self, user_input: str) -> str:
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages.extend(self.memory.recent())
        messages.append({"role": "user", "content": user_input})
        self.memory.save("user", user_input)

        answer = self._loop(messages)
        self.memory.save("assistant", answer)
        return answer

    def _loop(self, messages: list) -> str:
        for i in range(config.MAX_TOOL_ITERATIONS):
            print(f"\n[Agent iteration {i + 1}/{config.MAX_TOOL_ITERATIONS}]")

            try:
                response = self.client.chat.completions.create(
                    model=config.MODEL,
                    messages=messages,
                    tools=tools.get_schemas(),
                    temperature=0.7,
                    tool_choice="auto",
                    max_tokens=100
                )
            except Exception as error:
                print(f"\n[LLM Error] {error}")
                return "Sorry, I encountered an error while communicating with the model."

            message = response.choices[0].message
            messages.append(message)  # keep tool_calls attached

            if not message.tool_calls:
                return message.content or "I could not generate a response."

            print("\n[Agent decided to use a tool]")
            for call in message.tool_calls:
                messages.append(self._run_tool_call(call))

        return "I reached the maximum number of tool-calling steps before completing the request."

    @staticmethod
    def _run_tool_call(call) -> dict:
        name = call.function.name
        try:
            arguments = json.loads(call.function.arguments)
        except json.JSONDecodeError:
            result = f"Invalid JSON arguments for tool {name}."
        else:
            print(f"\n[Tool Call]\nTool: {name}\nArguments: {arguments}")
            result = tools.execute(name, arguments)
            print(f"\n[Tool Result]\n{result}")
        return {"role": "tool", "tool_call_id": call.id, "content": result}
