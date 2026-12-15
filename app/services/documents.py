import hashlib
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import Settings
from app.rag.chunking import chunk_text
from app.rag.vector_store import VectorStore
from app.schemas import DocumentCreate
from app.storage.database import AuditEvent, KnowledgeDocument


class DocumentService:
    def __init__(self, settings: Settings, vector_store: VectorStore) -> None:
        self.settings = settings
        self.vector_store = vector_store

    def ingest(self, db: Session, payload: DocumentCreate, actor_role: str) -> KnowledgeDocument:
        content_hash = hashlib.sha256(payload.content.encode("utf-8")).hexdigest()
        existing = db.scalar(
            select(KnowledgeDocument).where(KnowledgeDocument.content_hash == content_hash)
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Duplicate content already exists as document {existing.id}",
            )

        chunks = chunk_text(
            payload.content,
            chunk_size=self.settings.chunk_size,
            chunk_overlap=self.settings.chunk_overlap,
        )
        document = KnowledgeDocument(
            id=uuid4(),
            title=payload.title,
            source=payload.source,
            content_hash=content_hash,
            access_level=payload.access_level.value,
            tags=payload.tags,
            chunk_count=len(chunks),
        )
        db.add(document)

        try:
            db.flush()
            self.vector_store.add_chunks(
                document_id=document.id,
                title=document.title,
                source=document.source,
                access_level=payload.access_level,
                tags=document.tags,
                chunks=[chunk.text for chunk in chunks],
            )
            db.add(
                AuditEvent(
                    event_type="document_ingested",
                    actor_role=actor_role,
                    details={
                        "document_id": str(document.id),
                        "title": document.title,
                        "chunk_count": len(chunks),
                        "access_level": payload.access_level.value,
                    },
                )
            )
            db.commit()
            db.refresh(document)
            return document
        except IntegrityError as exc:
            db.rollback()
            self.vector_store.delete_document(document.id)
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Document could not be ingested because it already exists",
            ) from exc
        except Exception:
            db.rollback()
            self.vector_store.delete_document(document.id)
            raise

    @staticmethod
    def list_documents(db: Session) -> list[KnowledgeDocument]:
        statement = select(KnowledgeDocument).order_by(KnowledgeDocument.created_at.desc())
        return list(db.scalars(statement).all())
