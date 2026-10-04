import sqlite3
from typing import Annotated, TypedDict
from agent.policy import check_tool_call

from langchain_core.messages import SystemMessage, ToolMessage, trim_messages
from langchain_groq import ChatGroq
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.types import interrupt

from agent.config import (
    DB_PATH,
    GROQ_API_KEY,
    MAX_HISTORY_MESSAGES,
    MODEL_NAME,
    SENSITIVE_TOOLS,
    TEMPERATURE,
)
from agent.prompts import SYSTEM_PROMPT
from agent.tools import TOOLS, TOOLS_BY_NAME


# ============================================================
# 1) STATE: graph ke andar jo data ghoomta hai
# ============================================================
class State(TypedDict):
    # add_messages ek "reducer" hai: node jab {"messages": [new_msg]} return
    # karta hai, to wo purani list ko REPLACE nahi karta, usme APPEND karta hai.
    messages: Annotated[list, add_messages]


# ============================================================
# 2) LLM: bind_tools se model ko tools ke schemas mil jate hain
# ============================================================
llm = ChatGroq(
    model=MODEL_NAME,
    temperature=TEMPERATURE,
    api_key=GROQ_API_KEY,
).bind_tools(TOOLS)


# ============================================================
# 3) NODES: har node = ek function. Input: state, Output: state ka update
# ============================================================
def agent_node(state: State):
    """LLM ko call karta hai. Ya to final answer dega, ya tool_calls."""

    # Poori history bhejna costly hai, isliye sirf last N messages
    history = trim_messages(
        state["messages"],
        strategy="last",
        token_counter=len,               # simple: har message ko 1 count karo
        max_tokens=MAX_HISTORY_MESSAGES,
        start_on="human",                # history hamesha human message se shuru
        end_on=("human", "tool"),
    )

    # System prompt state mein store nahi karte: har call pe aage jodte hain
    response = llm.invoke([SystemMessage(content=SYSTEM_PROMPT)] + history)
    return {"messages": [response]}

def tool_node(state: State):
    """LLM ke manga hua har tool chalata hai. Policy ke hisaab se allow / ask / block."""

    last_message = state["messages"][-1]   # AIMessage, jisme tool_calls hain
    calls = last_message.tool_calls

    # ---- Pass 1: har call pe policy lagao ----
    # (Resume pe node dobara chalta hai, isliye execution baad mein, aur
    # check_tool_call deterministic hai, to dobara chalne pe wahi verdict aayega.)
    stopped = {}   # call_id -> LLM ko bhejne wala message (jo call nahi chalegi)

    for call in calls:
        verdict, reason = check_tool_call(call["name"], call["args"])

        if verdict == "block":
            stopped[call["id"]] = f"BLOCKED by safety policy: {reason}. Do not retry this."

        elif verdict == "ask":
            decision = interrupt(
                {
                    "tool": call["name"],
                    "args": call["args"],
                    "reason": reason,
                    "message": f"Reason: {reason}\nAgent wants to run {call['name']}({call['args']})",
                }
            )
            if str(decision).strip().lower() not in {"approve", "y", "yes"}:
                stopped[call["id"]] = "User REJECTED this tool call. Do not retry it."

        # verdict == "allow": kuch nahi karna, seedha Pass 2 mein chalega

    # ---- Pass 2: tools chalao ----
    results = []
    for call in calls:
        if call["id"] in stopped:
            content = stopped[call["id"]]
        else:
            try:
                content = str(TOOLS_BY_NAME[call["name"]].invoke(call["args"]))
            except Exception as e:
                content = f"Tool error: {e}"

        results.append(
            ToolMessage(content=content, tool_call_id=call["id"], name=call["name"])
        )

    return {"messages": results}


# ============================================================
# 4) CONDITIONAL EDGE: agent ke baad kahan jaana hai?
# ============================================================
def route_after_agent(state: State):
    last_message = state["messages"][-1]
    if last_message.tool_calls:   # LLM ne tool maanga hai
        return "tools"
    return END                    # final answer mil gaya


# ============================================================
# 5) GRAPH BUILD
# ============================================================
builder = StateGraph(State)

builder.add_node("agent", agent_node)
builder.add_node("tools", tool_node)

builder.add_edge(START, "agent")
builder.add_conditional_edges("agent", route_after_agent, ["tools", END])
builder.add_edge("tools", "agent")   # tool result wapas LLM ko -> ReAct loop

# ============================================================
# 6) CHECKPOINTER: memory + interrupt/resume ke liye zaroori
# ============================================================
# check_same_thread=False: LangGraph alag thread se bhi DB use kar sakta hai.
conn = sqlite3.connect(DB_PATH, check_same_thread=False)
checkpointer = SqliteSaver(conn)

# Bina checkpointer ke interrupt() kaam hi nahi karta
graph = builder.compile(checkpointer=checkpointer)