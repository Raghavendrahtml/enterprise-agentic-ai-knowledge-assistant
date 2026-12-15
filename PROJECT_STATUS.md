# Project status — version 2.0

## Implemented

- Document ingestion and retrieval pipeline with hash or optional OpenAI embeddings.
- Seven-node LangGraph workflow, citations, routing, mock or optional OpenAI LLM.
- Seven REST endpoints plus a browser dashboard.
- Identity-bound roles, role-scoped conversation history and document access filtering.
- Local SQLite and ChromaDB persistence; PostgreSQL and Docker configurations.
- Document upload, sample loading, Q&A, source citations, audit inspection.
- Unit tests, integration tests and reproducible offline retrieval evaluation.

## Local validation (2026-12-15)

- Ruff lint and formatting checks: passed.
- Python tests: 17 passed; 93% application line coverage.
- Synthetic corpus: 8 documents; 16 retrieval questions.
- Hit@4: 1.000; Hit@1: 81.25% (13/16); MRR@4: 0.906.
- Unauthorized-chunk check: 0 forbidden chunks across 32 role-filtered queries.
- See docs/VALIDATION.md for scope and reproduction.

## Not yet validated or production-ready

- Live OpenAI requests (adapter unit test uses a mock).
- Running Docker/PostgreSQL deployment.
- Browser smoke test (Chromium unavailable in the build environment).
- Real customer-document evaluation or calibrated answer accuracy.
- OIDC, long-term retention, immutable auditing, malware scanning, rate limiting,
  production-grade threat modeling and deployment controls.

The original July 2026 results were 11 passing tests, 90% coverage and 3 retrieval
questions. This release has newly measured results from the expanded test suite.
