from abc import ABC, abstractmethod
from typing import Any

from langgraph.graph import StateGraph

from core.agents.state import AgentState
from core.llm import BaseLLMProvider


class BaseAgent(ABC):
    """Base class for all agents."""

    def __init__(self, provider: BaseLLMProvider, config: dict[str, Any] | None = None):
        self.provider = provider
        self.config = config or {}
        self._graph: StateGraph | None = None

    @abstractmethod
    def build_graph(self) -> StateGraph:
        """Build and return the agent's execution graph."""
        pass

    def get_graph(self) -> StateGraph:
        """Get or build the agent's graph."""
        if self._graph is None:
            self._graph = self.build_graph()
        return self._graph

    async def run(self, input_text: str) -> dict[str, Any]:
        """Execute the agent with the given input."""
        graph = self.get_graph()
        compiled = graph.compile()

        initial_state: AgentState = {
            "messages": [],
            "input": input_text,
            "output": None,
            "error": None,
        }

        result = await compiled.ainvoke(initial_state)
        return {
            "output": result.get("output"),
            "error": result.get("error"),
            "messages": [
                {"role": m.type, "content": m.content} for m in result.get("messages", [])
            ],
        }
