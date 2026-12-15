from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from pydantic import ValidationError
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.dependencies import get_document_service, get_query_service, get_vector_store
from app.schemas import (
    AccessLevel,
    AuditEventResponse,
    DocumentCreate,
    DocumentResponse,
    HealthResponse,
    QueryRequest,
    QueryResponse,
)
from app.security import Principal, require_admin, require_principal
from app.services.documents import DocumentService
from app.services.file_parser import parse_uploaded_document
from app.services.llm import LLMUnavailableError
from app.services.queries import QueryService
from app.storage.database import AuditEvent, get_db

router = APIRouter()
DbSession = Annotated[Session, Depends(get_db)]
CurrentPrincipal = Annotated[Principal, Depends(require_principal)]


@router.get("/health", response_model=HealthResponse, tags=["System"])
def health(db: DbSession) -> HealthResponse:
    settings = get_settings()
    vector_store = get_vector_store()
    db.execute(text("SELECT 1"))
    vector_store.count()
    return HealthResponse(
        status="ok",
        environment=settings.app_env,
        llm_provider=settings.llm_provider,
        embedding_provider=settings.embedding_provider,
        database="connected",
        vector_store="connected",
    )


@router.get("/v1/me", tags=["System"])
def current_user(principal: CurrentPrincipal) -> dict[str, str]:
    return {"subject": principal.subject, "role": principal.role.value}


@router.post(
    "/v1/documents",
    response_model=DocumentResponse,
    status_code=201,
    tags=["Knowledge Base"],
)
def ingest_document(
    payload: DocumentCreate,
    db: DbSession,
    principal: CurrentPrincipal,
    service: Annotated[DocumentService, Depends(get_document_service)],
) -> DocumentResponse:
    require_admin(principal)
    if len(payload.content.encode("utf-8")) > get_settings().max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Document exceeds the configured upload limit")
    document = service.ingest(db, payload, principal.role.value)
    return DocumentResponse(
        id=document.id,
        title=document.title,
        source=document.source,
        access_level=document.access_level,
        tags=document.tags,
        chunk_count=document.chunk_count,
        created_at=document.created_at,
    )


@router.post(
    "/v1/documents/upload",
    response_model=DocumentResponse,
    status_code=201,
    tags=["Knowledge Base"],
)
async def upload_document(
    db: DbSession,
    principal: CurrentPrincipal,
    service: Annotated[DocumentService, Depends(get_document_service)],
    file: Annotated[UploadFile, File(description="UTF-8 text, Markdown, CSV, JSON, log, or PDF")],
    title: Annotated[str | None, Form()] = None,
    access_level: Annotated[AccessLevel, Form()] = AccessLevel.INTERNAL,
    tags: Annotated[str, Form(description="Comma-separated tags")] = "",
) -> DocumentResponse:
    require_admin(principal)
    settings = get_settings()
    raw_content = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    await file.close()
    if len(raw_content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"File exceeds the {settings.max_upload_mb} MB upload limit",
        )

    filename = (file.filename or "uploaded-document.txt").replace(chr(92), "/").rsplit("/", 1)[-1]
    content = parse_uploaded_document(filename, raw_content)
    try:
        payload = DocumentCreate(
            title=title or Path(filename).stem.replace("_", " ").title(),
            source=f"upload:{filename}",
            content=content,
            access_level=access_level,
            tags=[item.strip() for item in tags.split(",") if item.strip()],
        )
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail="Invalid document metadata") from exc
    document = service.ingest(db, payload, principal.role.value)
    return DocumentResponse(
        id=document.id,
        title=document.title,
        source=document.source,
        access_level=document.access_level,
        tags=document.tags,
        chunk_count=document.chunk_count,
        created_at=document.created_at,
    )


@router.get("/v1/documents", response_model=list[DocumentResponse], tags=["Knowledge Base"])
def list_documents(
    db: DbSession,
    principal: CurrentPrincipal,
    service: Annotated[DocumentService, Depends(get_document_service)],
) -> list[DocumentResponse]:
    return [
        DocumentResponse(
            id=document.id,
            title=document.title,
            source=document.source,
            access_level=document.access_level,
            tags=document.tags,
            chunk_count=document.chunk_count,
            created_at=document.created_at,
        )
        for document in service.list_documents(db)
        if principal.can_access(AccessLevel(document.access_level))
    ]


@router.post("/v1/query", response_model=QueryResponse, tags=["Assistant"])
def query_knowledge_base(
    payload: QueryRequest,
    db: DbSession,
    principal: CurrentPrincipal,
    service: Annotated[QueryService, Depends(get_query_service)],
) -> QueryResponse:
    try:
        return service.run(db, payload, principal)
    except LLMUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from None


@router.get("/v1/audit", response_model=list[AuditEventResponse], tags=["Audit"])
def list_audit_events(
    db: DbSession,
    principal: CurrentPrincipal,
    limit: int = Query(default=50, ge=1, le=200),
) -> list[AuditEventResponse]:
    require_admin(principal)
    statement = select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(limit)
    events = db.scalars(statement).all()
    return [
        AuditEventResponse(
            id=event.id,
            request_id=event.request_id,
            event_type=event.event_type,
            actor_role=event.actor_role,
            details=event.details,
            created_at=event.created_at,
        )
        for event in events
    ]
