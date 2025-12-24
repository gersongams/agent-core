from uuid import UUID

from langchain_core.tools import tool
from sqlalchemy.ext.asyncio import AsyncSession

from core.memory import search_similar


def create_memory_search_tool(session: AsyncSession, organization_id: UUID):
    """Create a memory search tool bound to a specific session and org."""

    @tool
    async def search_memory(query: str) -> str:
        """Search the organization's memory/knowledge base for relevant information.

        Use this tool when you need to find information from documents that have
        been uploaded to the system. Returns the most relevant chunks of text.

        Args:
            query: The search query to find relevant information.
        """
        results = await search_similar(
            session=session,
            organization_id=organization_id,
            query=query,
            limit=3,
            threshold=0.5,
        )

        if not results:
            return "No relevant information found in memory."

        formatted = []
        for r in results:
            formatted.append(
                f"[Source: {r['source']}] (Similarity: {r['similarity']:.2f})\n{r['content']}"
            )

        return "\n\n---\n\n".join(formatted)

    return search_memory
