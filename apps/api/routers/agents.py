from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.dependencies import get_current_active_user
from apps.api.schemas import (
    AgentCreate,
    AgentResponse,
    AgentRunCreate,
    AgentRunQueued,
    AgentRunResponse,
    AgentRunResult,
    AgentUpdate,
)
from core.agents import ReActAgent
from core.agents.tools import create_memory_search_tool
from core.llm import OpenAIProvider
from db.models import Agent, AgentRun, User
from db.session import get_session

router = APIRouter(prefix="/agents", tags=["agents"])


@router.post("", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
async def create_agent(
    data: AgentCreate,
    current_user: Annotated[User, Depends(get_current_active_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Agent:
    agent = Agent(
        organization_id=current_user.organization_id,
        name=data.name,
        type=data.type,
        configuration=data.configuration,
    )
    session.add(agent)
    await session.flush()
    await session.refresh(agent)
    return agent


@router.get("", response_model=list[AgentResponse])
async def list_agents(
    current_user: Annotated[User, Depends(get_current_active_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[Agent]:
    result = await session.execute(
        select(Agent).where(Agent.organization_id == current_user.organization_id)
    )
    return list(result.scalars().all())


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Agent:
    result = await session.execute(
        select(Agent).where(
            Agent.id == agent_id,
            Agent.organization_id == current_user.organization_id,
        )
    )
    agent = result.scalar_one_or_none()
    if agent is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    return agent


@router.put("/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: UUID,
    data: AgentUpdate,
    current_user: Annotated[User, Depends(get_current_active_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Agent:
    result = await session.execute(
        select(Agent).where(
            Agent.id == agent_id,
            Agent.organization_id == current_user.organization_id,
        )
    )
    agent = result.scalar_one_or_none()
    if agent is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")

    if data.name is not None:
        agent.name = data.name
    if data.configuration is not None:
        agent.configuration = data.configuration

    await session.flush()
    await session.refresh(agent)
    return agent


@router.delete("/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_agent(
    agent_id: UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    result = await session.execute(
        select(Agent).where(
            Agent.id == agent_id,
            Agent.organization_id == current_user.organization_id,
        )
    )
    agent = result.scalar_one_or_none()
    if agent is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")

    await session.delete(agent)


@router.post("/{agent_id}/run", response_model=AgentRunResult | AgentRunQueued)
async def run_agent(
    agent_id: UUID,
    data: AgentRunCreate,
    current_user: Annotated[User, Depends(get_current_active_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> AgentRunResult | AgentRunQueued:
    # Get agent
    result = await session.execute(
        select(Agent).where(
            Agent.id == agent_id,
            Agent.organization_id == current_user.organization_id,
        )
    )
    agent = result.scalar_one_or_none()
    if agent is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")

    # Create run record
    initial_status = "queued" if data.async_run else "running"
    agent_run = AgentRun(
        agent_id=agent.id,
        status=initial_status,
        started_at=datetime.now(UTC) if not data.async_run else None,
    )
    session.add(agent_run)
    await session.flush()
    await session.refresh(agent_run)

    # If async, dispatch to Celery and return immediately
    if data.async_run:
        from apps.worker.tasks import run_agent_task

        run_agent_task.delay(
            str(agent_run.id),
            str(agent.id),
            data.input,
        )
        return AgentRunQueued(run_id=agent_run.id)

    # Synchronous execution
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
            memory_tool = create_memory_search_tool(session, current_user.organization_id)
            tools.append(memory_tool)

        react_agent = ReActAgent(
            provider,
            config=agent.configuration,
            system_prompt=system_prompt,
            tools=tools if tools else None,
        )

        result = await react_agent.run(data.input)

        # Update run record
        agent_run.status = "completed" if result.get("output") else "failed"
        agent_run.finished_at = datetime.now(UTC)
        agent_run.error_message = result.get("error")
        agent_run.run_metadata = {
            "output": result.get("output"),
            "messages": result.get("messages"),
        }

        await session.flush()

        return AgentRunResult(
            run_id=agent_run.id,
            status=agent_run.status,
            output=result.get("output"),
            error=result.get("error"),
            messages=result.get("messages", []),
        )

    except Exception as e:
        agent_run.status = "failed"
        agent_run.finished_at = datetime.now(UTC)
        agent_run.error_message = str(e)
        await session.flush()

        return AgentRunResult(
            run_id=agent_run.id,
            status="failed",
            output=None,
            error=str(e),
            messages=[],
        )


@router.get("/{agent_id}/runs", response_model=list[AgentRunResponse])
async def list_agent_runs(
    agent_id: UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[AgentRun]:
    # Verify agent belongs to user's org
    result = await session.execute(
        select(Agent).where(
            Agent.id == agent_id,
            Agent.organization_id == current_user.organization_id,
        )
    )
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")

    # Get runs
    result = await session.execute(
        select(AgentRun)
        .where(AgentRun.agent_id == agent_id)
        .order_by(AgentRun.started_at.desc())
        .limit(50)
    )
    return list(result.scalars().all())
