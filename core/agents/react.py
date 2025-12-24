from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import BaseTool
from langgraph.graph import END, StateGraph

from core.agents.base import BaseAgent
from core.agents.state import AgentState
from core.llm import BaseLLMProvider


class ReActAgent(BaseAgent):
    """ReAct-style reasoning agent with optional tool support."""

    def __init__(
        self,
        provider: BaseLLMProvider,
        config: dict[str, Any] | None = None,
        system_prompt: str | None = None,
        tools: list[BaseTool] | None = None,
    ):
        super().__init__(provider, config)
        self.system_prompt = system_prompt or (
            "You are a helpful AI assistant. "
            "Think step by step and provide clear, accurate responses. "
            "Use the available tools when needed to find information."
        )
        self.tools = tools or []

    def build_graph(self) -> StateGraph:
        """Build the ReAct agent graph."""
        if self.tools:
            # Use prebuilt ReAct agent with tools
            return self._build_tool_graph()
        else:
            # Simple graph without tools
            return self._build_simple_graph()

    def _build_simple_graph(self) -> StateGraph:
        """Build a simple graph without tools."""
        graph = StateGraph(AgentState)
        graph.add_node("reason", self._reason_node)
        graph.set_entry_point("reason")
        graph.add_edge("reason", END)
        return graph

    def _build_tool_graph(self) -> StateGraph:
        """Build a graph with tool support using LangGraph prebuilt."""
        # This returns a compiled graph, but we need to wrap it
        # For now, we'll use the simple approach with tool binding
        graph = StateGraph(AgentState)
        graph.add_node("reason", self._reason_with_tools_node)
        graph.set_entry_point("reason")
        graph.add_edge("reason", END)
        return graph

    async def _reason_node(self, state: AgentState) -> dict[str, Any]:
        """Main reasoning node without tools."""
        try:
            llm = self.provider.get_chat_model()

            messages = [
                SystemMessage(content=self.system_prompt),
                *state["messages"],
                HumanMessage(content=state["input"]),
            ]

            response = await llm.ainvoke(messages)

            return {
                "messages": [HumanMessage(content=state["input"]), response],
                "output": response.content,
                "error": None,
            }
        except Exception as e:
            return {
                "output": None,
                "error": str(e),
            }

    async def _reason_with_tools_node(self, state: AgentState) -> dict[str, Any]:
        """Reasoning node with tool support."""
        try:
            llm = self.provider.get_chat_model()

            # Bind tools to the LLM
            llm_with_tools = llm.bind_tools(self.tools)

            messages = [
                SystemMessage(content=self.system_prompt),
                *state["messages"],
                HumanMessage(content=state["input"]),
            ]

            # First LLM call
            response = await llm_with_tools.ainvoke(messages)
            messages.append(response)

            # Check if there are tool calls
            if hasattr(response, "tool_calls") and response.tool_calls:
                # Execute tools
                for tool_call in response.tool_calls:
                    tool_name = tool_call["name"]
                    tool_args = tool_call["args"]

                    # Find and execute the tool
                    for tool in self.tools:
                        if tool.name == tool_name:
                            tool_result = await tool.ainvoke(tool_args)
                            # Add tool result as a message
                            from langchain_core.messages import ToolMessage

                            messages.append(
                                ToolMessage(
                                    content=str(tool_result),
                                    tool_call_id=tool_call["id"],
                                )
                            )
                            break

                # Get final response after tool execution
                response = await llm_with_tools.ainvoke(messages)
                messages.append(response)

            return {
                "messages": messages[1:],  # Exclude system message
                "output": response.content,
                "error": None,
            }
        except Exception as e:
            return {
                "output": None,
                "error": str(e),
            }
