from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.dependencies import get_current_active_user
from apps.api.schemas.memory import (
    DocumentCreate,
    DocumentResponse,
    SearchQuery,
    SearchResponse,
    SearchResult,
)
from core.memory import delete_document, index_document, search_similar
from db.models import MemoryDocument, User
from db.session import get_session

router = APIRouter(prefix="/memory", tags=["memory"])


@router.post("/documents", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def create_document(
    data: DocumentCreate,
    current_user: Annotated[User, Depends(get_current_active_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> MemoryDocument:
    """Index a new document."""
    document = await index_document(
        session=session,
        organization_id=current_user.organization_id,
        content=data.content,
        source=data.source,
        metadata=data.metadata,
    )
    return document


@router.get("/documents", response_model=list[DocumentResponse])
async def list_documents(
    current_user: Annotated[User, Depends(get_current_active_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[MemoryDocument]:
    """List all documents for the organization."""
    result = await session.execute(
        select(MemoryDocument).where(
            MemoryDocument.organization_id == current_user.organization_id
        )
    )
    return list(result.scalars().all())


@router.get("/documents/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> MemoryDocument:
    """Get a specific document."""
    result = await session.execute(
        select(MemoryDocument).where(
            MemoryDocument.id == document_id,
            MemoryDocument.organization_id == current_user.organization_id,
        )
    )
    document = result.scalar_one_or_none()
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )
    return document


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_document(
    document_id: UUID,
    current_user: Annotated[User, Depends(get_current_active_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    """Delete a document and its embeddings."""
    result = await session.execute(
        select(MemoryDocument).where(
            MemoryDocument.id == document_id,
            MemoryDocument.organization_id == current_user.organization_id,
        )
    )
    document = result.scalar_one_or_none()
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )
    await delete_document(session, document)


@router.post("/search", response_model=SearchResponse)
async def search_memory(
    data: SearchQuery,
    current_user: Annotated[User, Depends(get_current_active_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> SearchResponse:
    """Search memory using vector similarity."""
    results = await search_similar(
        session=session,
        organization_id=current_user.organization_id,
        query=data.query,
        limit=data.limit,
        threshold=data.threshold,
    )
    return SearchResponse(
        results=[SearchResult(**r) for r in results],
        query=data.query,
    )
