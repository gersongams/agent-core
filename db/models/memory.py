import uuid
from typing import TYPE_CHECKING, Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from db.models.organization import Organization

# Default embedding dimension (OpenAI ada-002)
EMBEDDING_DIMENSION = 1536


class MemoryDocument(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "memory_documents"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source: Mapped[str] = mapped_column(String(255), nullable=False)
    doc_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        "metadata", JSONB, nullable=True
    )

    # Relationships
    organization: Mapped["Organization"] = relationship(back_populates="memory_documents")
    embeddings: Mapped[list["MemoryEmbedding"]] = relationship(back_populates="document")


class MemoryEmbedding(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "memory_embeddings"

    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("memory_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    embedding: Mapped[list[float]] = mapped_column(
        Vector(EMBEDDING_DIMENSION), nullable=False
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)

    # Relationships
    document: Mapped["MemoryDocument"] = relationship(back_populates="embeddings")
