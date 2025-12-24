from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from core.memory.embeddings import generate_embedding
from db.models import MemoryEmbedding


async def search_similar(
    session: AsyncSession,
    organization_id: UUID,
    query: str,
    limit: int = 5,
    threshold: float = 0.7,
) -> list[dict]:
    """Search for similar content using vector similarity."""
    # Generate query embedding
    query_embedding = await generate_embedding(query)

    # Use pgvector cosine distance operator
    # Lower distance = more similar (cosine distance = 1 - cosine similarity)
    query_sql = text("""
        SELECT
            me.id,
            me.content,
            me.document_id,
            md.source,
            md.metadata,
            1 - (me.embedding <=> :embedding::vector) as similarity
        FROM memory_embeddings me
        JOIN memory_documents md ON me.document_id = md.id
        WHERE md.organization_id = :org_id
        AND 1 - (me.embedding <=> :embedding::vector) >= :threshold
        ORDER BY me.embedding <=> :embedding::vector
        LIMIT :limit
    """)

    result = await session.execute(
        query_sql,
        {
            "embedding": str(query_embedding),
            "org_id": str(organization_id),
            "threshold": threshold,
            "limit": limit,
        },
    )

    rows = result.fetchall()
    return [
        {
            "id": str(row.id),
            "content": row.content,
            "document_id": str(row.document_id),
            "source": row.source,
            "metadata": row.metadata,
            "similarity": float(row.similarity),
        }
        for row in rows
    ]


async def get_document_chunks(
    session: AsyncSession,
    document_id: UUID,
) -> list[MemoryEmbedding]:
    """Get all chunks for a document."""
    result = await session.execute(
        select(MemoryEmbedding).where(MemoryEmbedding.document_id == document_id)
    )
    return list(result.scalars().all())
