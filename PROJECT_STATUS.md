# Project status — version 2.1

## Implemented

- Document ingestion, overlapping chunks, hash or optional OpenAI embeddings and ChromaDB search.
- Seven-node LangGraph workflow for search, catalog, response and guardrail refusal.
- Seven REST endpoints and a responsive browser dashboard with citation and role switching.
- Identity-bound roles, scoped conversation history, document visibility and audit events.
- Local SQLite persistence and a Docker Compose configuration with PostgreSQL.
- Unit tests, integration tests, browser and live HTTP smoke scripts, automated CI.
- Portfolio documentation, architecture and sequence diagrams, fictional demo and labeled benchmarks.

## Verified locally (2026-12-15)

- Ruff lint and formatting: passed. Dashboard JavaScript syntax check: passed.
- Python application tests: **18 passed; 94% line coverage**.
- Original benchmark: 8 documents, 16 queries, 100% Hit@4, MRR@4 0.906.
- Extended benchmark: 12 documents, 25 chunks, 40 queries, 90% source Hit@4,
  87.5% Hit@1, MRR@4 0.8812; zero forbidden citations across 80 role-scoped queries.
- Evidence phrase appeared in source excerpts for 25/40 cases and in both mock
  answers and source excerpts for 22/40 cases. Local median latency 19.45 ms;
  p95 33.63 ms. See [docs/VALIDATION.md](docs/VALIDATION.md) for scope.

The extended corpus is intentionally more challenging than the baseline. Its results
are not calibrated model accuracy or proof of enterprise scalability.

## Remaining validation and production work

- Live OpenAI provider check requires a securely configured key and explicit paid-call authorization.
- Docker/PostgreSQL and browser validation: see the actual CI job status and artifacts.
  A working local Chromium binary and Docker engine were unavailable in this build environment.
- No publicly deployed backend, real customer-document evaluation or security certification.
- Production hardening: OIDC, rate limiting, TLS, document scanning, immutable audit,
  retention, observability, load tests and a security assessment.
