from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from core.memory.embeddings import generate_embeddings
from db.models import MemoryDocument, MemoryEmbedding

# Default chunk settings
DEFAULT_CHUNK_SIZE = 1000
DEFAULT_CHUNK_OVERLAP = 200


def chunk_text(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[str]:
    """Split text into overlapping chunks."""
    if len(text) <= chunk_size:
        return [text]

    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]

        # Try to break at sentence or word boundary
        if end < len(text):
            # Look for sentence end
            for sep in [". ", ".\n", "\n\n", "\n", " "]:
                last_sep = chunk.rfind(sep)
                if last_sep > chunk_size // 2:
                    chunk = chunk[: last_sep + len(sep)]
                    end = start + len(chunk)
                    break

        chunks.append(chunk.strip())
        start = end - chunk_overlap

    return [c for c in chunks if c]


async def index_document(
    session: AsyncSession,
    organization_id: UUID,
    content: str,
    source: str,
    metadata: dict[str, Any] | None = None,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> MemoryDocument:
    """Index a document by chunking and generating embeddings."""
    # Create document record
    document = MemoryDocument(
        organization_id=organization_id,
        source=source,
        doc_metadata=metadata,
    )
    session.add(document)
    await session.flush()

    # Chunk the content
    chunks = chunk_text(content, chunk_size, chunk_overlap)

    if chunks:
        # Generate embeddings for all chunks
        embeddings = await generate_embeddings(chunks)

        # Create embedding records
        for chunk, embedding in zip(chunks, embeddings, strict=True):
            memory_embedding = MemoryEmbedding(
                document_id=document.id,
                content=chunk,
                embedding=embedding,
            )
            session.add(memory_embedding)

    await session.flush()
    await session.refresh(document)
    return document


async def delete_document(
    session: AsyncSession,
    document: MemoryDocument,
) -> None:
    """Delete a document and its embeddings (cascade)."""
    await session.delete(document)
