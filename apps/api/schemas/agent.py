from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class AgentCreate(BaseModel):
    name: str
    type: str = "react"
    configuration: dict[str, Any] = {}


class AgentUpdate(BaseModel):
    name: str | None = None
    configuration: dict[str, Any] | None = None


class AgentResponse(BaseModel):
    id: UUID
    organization_id: UUID
    name: str
    type: str
    configuration: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}


class AgentRunCreate(BaseModel):
    input: str
    async_run: bool = False  # If True, run in background via Celery


class AgentRunQueued(BaseModel):
    run_id: UUID
    status: str = "queued"
    message: str = "Agent run queued for background execution"


class AgentRunResponse(BaseModel):
    id: UUID
    agent_id: UUID
    status: str
    started_at: datetime | None
    finished_at: datetime | None
    error_message: str | None
    token_usage: dict[str, Any] | None
    run_metadata: dict[str, Any] | None

    model_config = {"from_attributes": True}


class AgentRunResult(BaseModel):
    run_id: UUID
    status: str
    output: str | None
    error: str | None
    messages: list[dict[str, Any]]
