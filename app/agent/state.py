from typing import Any, TypedDict
from uuid import UUID

from app.rag.vector_store import KnowledgeSource, RetrievedChunk
from app.schemas import UserRole
from app.services.llm import ConversationTurn


class AgentState(TypedDict, total=False):
    request_id: UUID
    question: str
    role: UserRole
    route: str
    selected_tool: str
    retrieved_chunks: list[RetrievedChunk]
    knowledge_sources: list[KnowledgeSource]
    conversation_history: list[ConversationTurn]
    answer: str
    confidence: float
    guardrail_flags: list[str]
    metadata: dict[str, Any]
