from agent.core import Agent


def main():
    agent = Agent()
    deleted = agent.memory.cleanup()
    if deleted:
        print(f"[Memory] Deleted {deleted} old messages.")

    while True:
        user_input = input("\nYou: ").strip()
        if user_input.lower() in {"exit", "quit"}:
            print("\nAI: Goodbye!")
            break
        if not user_input:
            continue

        print("\nAI:")
        print(agent.run(user_input))


if __name__ == "__main__":
    main()
