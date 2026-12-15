from time import perf_counter
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.graph import KnowledgeAgent
from app.config import Settings
from app.schemas import Citation, QueryRequest, QueryResponse
from app.security import Principal
from app.services.llm import ConversationTurn
from app.storage.database import AuditEvent, QueryRun


class QueryService:
    def __init__(self, settings: Settings, agent: KnowledgeAgent) -> None:
        self.settings = settings
        self.agent = agent

    def _load_history(
        self, db: Session, conversation_id: str | None, principal: Principal
    ) -> list[ConversationTurn]:
        if not conversation_id or self.settings.conversation_history_limit == 0:
            return []
        statement = (
            select(QueryRun)
            .where(
                QueryRun.conversation_id == conversation_id,
                QueryRun.actor_subject == principal.subject,
                QueryRun.actor_role == principal.role.value,
            )
            .order_by(QueryRun.created_at.desc())
            .limit(self.settings.conversation_history_limit)
        )
        recent = list(reversed(db.scalars(statement).all()))
        return [ConversationTurn(question=item.question, answer=item.answer) for item in recent]

    def run(self, db: Session, payload: QueryRequest, principal: Principal) -> QueryResponse:
        request_id = uuid4()
        history = self._load_history(db, payload.conversation_id, principal)
        role = principal.role
        started = perf_counter()
        result = self.agent.invoke(
            {
                "request_id": request_id,
                "question": payload.question,
                "role": role,
                "conversation_history": history,
                "guardrail_flags": [],
            }
        )
        latency_ms = round((perf_counter() - started) * 1000, 2)
        chunks = result.get("retrieved_chunks", [])
        citations = [
            Citation(
                index=index,
                document_id=chunk.document_id,
                title=chunk.title,
                source=chunk.source,
                excerpt=(chunk.text[:300].strip() + ("..." if len(chunk.text) > 300 else "")),
                score=round(chunk.score, 3),
            )
            for index, chunk in enumerate(chunks, start=1)
        ]

        response = QueryResponse(
            answer=result["answer"],
            confidence=float(result.get("confidence", 0.0)),
            route=result.get("route", "unknown"),
            selected_tool=result.get("selected_tool", "knowledge_search"),
            conversation_id=payload.conversation_id,
            citations=citations,
            request_id=request_id,
            latency_ms=latency_ms,
            guardrail_flags=result.get("guardrail_flags", []),
        )

        db.add(
            QueryRun(
                request_id=request_id,
                conversation_id=payload.conversation_id,
                question=payload.question,
                answer=response.answer,
                actor_role=role.value,
                actor_subject=principal.subject,
                route=response.route,
                confidence=response.confidence,
                latency_ms=response.latency_ms,
                citation_count=len(citations),
            )
        )
        db.add(
            AuditEvent(
                request_id=request_id,
                event_type="query_completed",
                actor_role=role.value,
                details={
                    "actor_subject": principal.subject,
                    "route": response.route,
                    "selected_tool": response.selected_tool,
                    "conversation_id": response.conversation_id,
                    "history_turns": len(history),
                    "confidence": response.confidence,
                    "citation_count": len(citations),
                    "latency_ms": response.latency_ms,
                    "guardrail_flags": response.guardrail_flags,
                },
            )
        )
        db.commit()
        return response
