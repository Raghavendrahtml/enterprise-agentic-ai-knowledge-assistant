from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class UserRole(StrEnum):
    VIEWER = "viewer"
    ANALYST = "analyst"
    ADMIN = "admin"


class AccessLevel(StrEnum):
    PUBLIC = "public"
    INTERNAL = "internal"
    RESTRICTED = "restricted"


class DocumentCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    source: str = Field(default="manual", max_length=500)
    content: str = Field(min_length=20)
    access_level: AccessLevel = AccessLevel.INTERNAL
    tags: list[str] = Field(default_factory=list, max_length=20)


class DocumentResponse(BaseModel):
    id: UUID
    title: str
    source: str
    access_level: AccessLevel
    tags: list[str]
    chunk_count: int
    created_at: datetime


class QueryRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    conversation_id: str | None = Field(default=None, max_length=100)


class Citation(BaseModel):
    index: int
    document_id: UUID
    title: str
    source: str
    excerpt: str
    score: float


class QueryResponse(BaseModel):
    answer: str
    confidence: float
    route: str
    selected_tool: str
    conversation_id: str | None = None
    citations: list[Citation]
    request_id: UUID
    latency_ms: float
    guardrail_flags: list[str] = Field(default_factory=list)


class HealthResponse(BaseModel):
    status: str
    environment: str
    llm_provider: str
    embedding_provider: str
    database: str
    vector_store: str


class AuditEventResponse(BaseModel):
    id: UUID
    request_id: UUID | None
    event_type: str
    actor_role: str
    details: dict[str, Any]
    created_at: datetime
