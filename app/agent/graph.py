from langgraph.graph import END, START, StateGraph

from app.agent.guardrails import inspect_question
from app.agent.state import AgentState
from app.config import Settings
from app.rag.vector_store import VectorStore
from app.services.llm import LLMService

CATALOG_PATTERNS = (
    "what documents",
    "which documents",
    "list documents",
    "what sources",
    "which sources",
    "list sources",
    "available knowledge",
)


class KnowledgeAgent:
    def __init__(self, settings: Settings, vector_store: VectorStore, llm: LLMService) -> None:
        self.settings = settings
        self.vector_store = vector_store
        self.llm = llm
        self.graph = self._build_graph()

    def _build_graph(self):
        workflow = StateGraph(AgentState)
        workflow.add_node("guardrail", self._guardrail)
        workflow.add_node("select_tool", self._select_tool)
        workflow.add_node("retrieve", self._retrieve)
        workflow.add_node("catalog", self._catalog)
        workflow.add_node("answer", self._answer)
        workflow.add_node("refuse", self._refuse)
        workflow.add_node("finalize", self._finalize)

        workflow.add_edge(START, "guardrail")
        workflow.add_conditional_edges(
            "guardrail",
            self._route_after_guardrail,
            {"select_tool": "select_tool", "refuse": "refuse"},
        )
        workflow.add_conditional_edges(
            "select_tool",
            self._route_after_tool_selection,
            {"retrieve": "retrieve", "catalog": "catalog"},
        )
        workflow.add_edge("retrieve", "answer")
        workflow.add_edge("answer", "finalize")
        workflow.add_edge("catalog", "finalize")
        workflow.add_edge("refuse", "finalize")
        workflow.add_edge("finalize", END)
        return workflow.compile()

    @staticmethod
    def _guardrail(state: AgentState) -> AgentState:
        flags = inspect_question(state["question"])
        return {"guardrail_flags": flags}

    @staticmethod
    def _route_after_guardrail(state: AgentState) -> str:
        return "refuse" if state.get("guardrail_flags") else "select_tool"

    @staticmethod
    def _select_tool(state: AgentState) -> AgentState:
        normalized = state["question"].lower()
        selected_tool = (
            "source_catalog"
            if any(pattern in normalized for pattern in CATALOG_PATTERNS)
            else "knowledge_search"
        )
        return {"selected_tool": selected_tool}

    @staticmethod
    def _route_after_tool_selection(state: AgentState) -> str:
        return "catalog" if state.get("selected_tool") == "source_catalog" else "retrieve"

    def _retrieve(self, state: AgentState) -> AgentState:
        chunks = self.vector_store.query(
            question=state["question"], role=state["role"], top_k=self.settings.top_k
        )
        usable = [chunk for chunk in chunks if chunk.score >= self.settings.min_retrieval_score]
        route = "grounded_answer" if usable else "insufficient_context"
        return {"retrieved_chunks": usable, "route": route}

    def _catalog(self, state: AgentState) -> AgentState:
        sources = self.vector_store.list_sources(state["role"])
        if sources:
            lines = [
                f"- {source.title} ({source.source}, {source.access_level.value})"
                for source in sources
            ]
            answer = "Available knowledge sources for your role:\n" + "\n".join(lines)
            confidence = 1.0
        else:
            answer = "No knowledge sources are available for your role."
            confidence = 0.0
        return {
            "knowledge_sources": sources,
            "route": "source_catalog",
            "answer": answer,
            "confidence": confidence,
            "retrieved_chunks": [],
        }

    def _answer(self, state: AgentState) -> AgentState:
        chunks = state.get("retrieved_chunks", [])
        if not chunks:
            return {
                "answer": (
                    "The knowledge base does not contain enough information "
                    "to answer this question."
                ),
                "confidence": 0.0,
            }
        answer = self.llm.generate(
            state["question"],
            chunks,
            state.get("conversation_history", []),
        )
        confidence = min(0.99, sum(chunk.score for chunk in chunks) / len(chunks))
        return {"answer": answer, "confidence": round(confidence, 3)}

    @staticmethod
    def _refuse(state: AgentState) -> AgentState:
        return {
            "selected_tool": "security_guardrail",
            "route": "guardrail_refusal",
            "answer": (
                "I cannot process this request because it appears to seek protected "
                "instructions, credentials, or a security-policy bypass."
            ),
            "confidence": 1.0,
            "retrieved_chunks": [],
        }

    @staticmethod
    def _finalize(state: AgentState) -> AgentState:
        answer = state.get("answer", "").strip()
        if not answer:
            answer = (
                "The knowledge base does not contain enough information to answer this question."
            )
        return {"answer": answer}

    def invoke(self, state: AgentState) -> AgentState:
        return self.graph.invoke(state)
