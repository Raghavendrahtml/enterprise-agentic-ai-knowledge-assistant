from functools import lru_cache

from app.agent.graph import KnowledgeAgent
from app.config import get_settings
from app.rag.vector_store import VectorStore
from app.services.documents import DocumentService
from app.services.llm import build_llm
from app.services.queries import QueryService


@lru_cache
def get_vector_store() -> VectorStore:
    return VectorStore(get_settings())


@lru_cache
def get_document_service() -> DocumentService:
    return DocumentService(get_settings(), get_vector_store())


@lru_cache
def get_agent() -> KnowledgeAgent:
    settings = get_settings()
    return KnowledgeAgent(settings, get_vector_store(), build_llm(settings))


@lru_cache
def get_query_service() -> QueryService:
    return QueryService(get_settings(), get_agent())
