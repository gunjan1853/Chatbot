import argparse

from langgraph.types import Command

from agent.config import (
    DEFAULT_THREAD_ID,
    LOCAL_USER_ID,
    MEMORY_DB_PATH,
    RECURSION_LIMIT,
)
from agent.graph import graph
from memory.service import MemoryService


def main():
    parser = argparse.ArgumentParser(description="LangGraph Tool Agent (CLI)")
    parser.add_argument(
        "--thread",
        default=DEFAULT_THREAD_ID,
        help="conversation name. Naya naam = nayi conversation, purana naam = wahi history",
    )
    args = parser.parse_args()

    # user_id = KAUN hai, thread_id = KAUNSI conversation.
    # CLI me user fixed hai; server me user_id login/auth se aayega (request body se kabhi nahi).
    user_id = LOCAL_USER_ID
    thread_id = args.thread

    memory = MemoryService(MEMORY_DB_PATH)
    memory.ensure_thread(user_id, thread_id)  # naya hai to register, kisi aur ka hai to PermissionError

    config = {
        "configurable": {
            # checkpointer is key se conversation state load karta hai
            "thread_id": thread_id,
            # graph nodes ko config se milega (Step 4: recall ke liye). Checkpointer ise ignore karta hai.
            "user_id": user_id,
        },
        # Loop guard: itne steps ke baad GraphRecursionError aayega
        "recursion_limit": RECURSION_LIMIT,
    }

    print("LangGraph Tool Agent")
    print(f"(thread: {thread_id})  Type 'exit' to quit.")

    while True:
        user_input = input("\nYou: ").strip()

        if user_input.lower() in {"exit", "quit"}:
            print("AI: Goodbye!")
            break
        if not user_input:
            continue

        try:
            result = graph.invoke(
                {"messages": [{"role": "user", "content": user_input}]},
                config,
            )

            # while isliye: ek turn mein 2 risky tool calls ho sakti hain,
            # to graph 2 baar pause hoga.
            while "__interrupt__" in result:
                for intr in result["__interrupt__"]:
                    print("\n⚠️  Human approval required")
                    print(intr.value["message"])   # reason + tool call

                decision = input("Approve? (approve/reject): ").strip().lower()

                # Command(resume=...) wahi value interrupt() ke return mein pahunchati hai
                result = graph.invoke(Command(resume=decision), config)

        except Exception as e:
            print(f"\nError: {e}")
            continue

        print("\nAI:")
        print(result["messages"][-1].content)


if __name__ == "__main__":
    main()