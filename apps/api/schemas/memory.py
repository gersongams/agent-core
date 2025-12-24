from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class DocumentCreate(BaseModel):
    content: str
    source: str
    metadata: dict[str, Any] | None = None


class DocumentResponse(BaseModel):
    id: UUID
    organization_id: UUID
    source: str
    doc_metadata: dict[str, Any] | None
    created_at: datetime

    model_config = {"from_attributes": True}


class SearchQuery(BaseModel):
    query: str
    limit: int = 5
    threshold: float = 0.7


class SearchResult(BaseModel):
    id: str
    content: str
    document_id: str
    source: str
    metadata: dict[str, Any] | None
    similarity: float


class SearchResponse(BaseModel):
    results: list[SearchResult]
    query: str
