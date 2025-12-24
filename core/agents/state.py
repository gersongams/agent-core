from typing import Annotated

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict


class AgentState(TypedDict):
    """State for agent execution graph."""

    messages: Annotated[list[BaseMessage], add_messages]
    input: str
    output: str | None
    error: str | None
