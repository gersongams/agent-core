import asyncio
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select

from apps.worker.main import celery_app
from core.agents import ReActAgent
from core.agents.tools import create_memory_search_tool
from core.llm import OpenAIProvider
from db.models import Agent, AgentRun
from db.session import async_session_factory


async def _execute_agent_run(agent_run_id: UUID, agent_id: UUID, input_text: str) -> dict:
    """Execute an agent run asynchronously."""
    async with async_session_factory() as session:
        # Get agent
        result = await session.execute(select(Agent).where(Agent.id == agent_id))
        agent = result.scalar_one_or_none()
        if agent is None:
            raise ValueError(f"Agent {agent_id} not found")

        # Get run record
        result = await session.execute(select(AgentRun).where(AgentRun.id == agent_run_id))
        agent_run = result.scalar_one_or_none()
        if agent_run is None:
            raise ValueError(f"AgentRun {agent_run_id} not found")

        try:
            # Initialize and run agent
            provider = OpenAIProvider(
                model=agent.configuration.get("model"),
                temperature=agent.configuration.get("temperature", 0.7),
            )
            system_prompt = agent.configuration.get("system_prompt")

            # Build tools list based on configuration
            tools = []
            if agent.configuration.get("use_memory", False):
                memory_tool = create_memory_search_tool(session, agent.organization_id)
                tools.append(memory_tool)

            react_agent = ReActAgent(
                provider,
                config=agent.configuration,
                system_prompt=system_prompt,
                tools=tools if tools else None,
            )

            result = await react_agent.run(input_text)

            # Update run record
            agent_run.status = "completed" if result.get("output") else "failed"
            agent_run.finished_at = datetime.now(UTC)
            agent_run.error_message = result.get("error")
            agent_run.run_metadata = {
                "output": result.get("output"),
                "messages": result.get("messages"),
            }

            await session.commit()

            return {
                "run_id": str(agent_run_id),
                "status": agent_run.status,
                "output": result.get("output"),
                "error": result.get("error"),
            }

        except Exception as e:
            agent_run.status = "failed"
            agent_run.finished_at = datetime.now(UTC)
            agent_run.error_message = str(e)
            await session.commit()

            return {
                "run_id": str(agent_run_id),
                "status": "failed",
                "output": None,
                "error": str(e),
            }


@celery_app.task(bind=True, max_retries=2)
def run_agent_task(self, agent_run_id: str, agent_id: str, input_text: str) -> dict:
    """Celery task to run an agent asynchronously.

    Args:
        agent_run_id: The UUID of the agent run record.
        agent_id: The UUID of the agent to run.
        input_text: The input to send to the agent.

    Returns:
        Dict with run_id, status, output, and error fields.
    """
    try:
        return asyncio.run(
            _execute_agent_run(
                UUID(agent_run_id),
                UUID(agent_id),
                input_text,
            )
        )
    except Exception as exc:
        # Retry on transient failures
        raise self.retry(exc=exc, countdown=5) from exc
