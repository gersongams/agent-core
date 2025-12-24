from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from db.models.agent import Agent
    from db.models.memory import MemoryDocument
    from db.models.tool import Tool
    from db.models.user import User


class Organization(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(255), nullable=False)

    # Relationships
    users: Mapped[list["User"]] = relationship(back_populates="organization")
    agents: Mapped[list["Agent"]] = relationship(back_populates="organization")
    memory_documents: Mapped[list["MemoryDocument"]] = relationship(
        back_populates="organization"
    )
    tools: Mapped[list["Tool"]] = relationship(back_populates="organization")
