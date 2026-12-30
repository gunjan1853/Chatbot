from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    # add_messages ek "reducer" hai: node jab {"messages": [new_msg]} return
    # karta hai, to wo purani list ko REPLACE nahi karta, usme APPEND karta hai.
    messages: Annotated[list[AnyMessage], add_messages]