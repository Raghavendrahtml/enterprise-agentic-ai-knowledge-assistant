# Project status — version 2.2

## Implemented

- Document ingestion, overlapping chunks, hash or optional OpenAI embeddings and ChromaDB search.
- Optional local Ollama real-model generation, with no paid API key, and no paid fallback.
- Seven-node LangGraph workflow for search, catalog, response and guardrail refusal.
- Seven REST endpoints and a responsive browser dashboard with citation and role switching.
- Identity-bound roles, scoped conversation history, document visibility and audit events.
- Local SQLite persistence and a Docker Compose configuration with PostgreSQL.
- Unit tests, integration tests, browser and live HTTP smoke scripts, automated CI.
- Portfolio documentation, architecture and sequence diagrams, fictional demo and labeled benchmarks.

## Verified locally (2026-12-15)

- Ruff lint and formatting: passed. Dashboard JavaScript syntax check: passed.
- Python application tests: **33 passed; 94% line coverage**.
- Original benchmark: 8 documents, 16 queries, 100% Hit@4 and Hit@1, MRR@4 1.000.
- Extended benchmark: 12 documents, 25 chunks, 40 queries, 97.5% source Hit@4,
  97.5% Hit@1, MRR@4 0.975; zero forbidden citations across 80 role-scoped queries.
- Evidence phrase appeared in source excerpts for 28/40 cases and in both mock
  answers and source excerpts for 24/40 cases. Local median latency 20.19 ms;
  p95 31.10 ms. See [docs/VALIDATION.md](docs/VALIDATION.md) for scope.

- Live HTTP smoke on local SQLite/ChromaDB: passed.

The extended corpus is intentionally more challenging than the baseline. Its results
are not calibrated model accuracy or proof of enterprise scalability.

## Integration validation

- Both CI jobs passed; Docker/PostgreSQL, real browser interactions and live HTTP smoke succeeded.
- See [demo screenshots](docs/DEMO.md#actual-browser-test-screenshots).

## Local model validation

- The Ollama adapter has 14 additional unit and API error test cases, plus a real-model smoke workflow on a standard public-repo CPU runner.
- See [local setup and validation](docs/OLLAMA.md) and [workflow status](https://github.com/Raghavendrahtml/enterprise-agentic-ai-knowledge-assistant/actions/workflows/local-llm.yml).

## Remaining validation and production work

- Live OpenAI provider check requires a securely configured key and explicit paid-call authorization.
- No publicly deployed backend, real customer-document evaluation or security certification.
- Production hardening: OIDC, rate limiting, TLS, document scanning, immutable audit,
  retention, observability, load tests and a security assessment.
