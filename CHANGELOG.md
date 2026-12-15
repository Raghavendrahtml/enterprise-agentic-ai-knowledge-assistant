# Changelog

## 2.2.0 - 2026-12-15

- Added free local Ollama generation via the loopback chat API; default mock and optional OpenAI remain.
- Added cloud-model rejection, bounded local requests, provider failure HTTP 503, and local-only documentation.
- Added mocked adapter/error tests and a CPU-only real local LLM validation workflow.
- Verified 33 passing local automated tests and 94% line coverage.

## 2.1.0 - 2026-12-15

- Redesigned portfolio README, added engineering design and demo walkthrough.
- Added extended 40-question API benchmark with multi-chunk corpus, evidence checks and local latency.
- Added browser screenshot and live HTTP checks to a Docker/PostgreSQL CI job.
- Added optional live OpenAI sanity check and mocked generation adapter test.
- Normalized the lexical embeddings with 768 dimensions and versioned the collection and
  demo database; improved the extended development source Hit@4 from 90% to 97.5%.
- Validated 19 Python tests, 94% coverage, and live local HTTP smoke.

## 2.0.0 - 2026-12-15

- Restored the original assistant and added a responsive browser workspace for queries,
  evidence citations, document upload, role switching and audit inspection.
- Replaced client-selected roles with server-mapped identities and keys.
- Isolated conversation history by identity and role.
- Added role-filtered document listing and an authenticated identity endpoint.
- Fixed OpenAI embedding configuration reconstruction without persisting secrets;
  isolate collections by embedding provider and model.
- Added a new SQLite default, bounded file reads, safer input validation and CI tests.
- Expanded the synthetic corpus from 3 to 8 documents and the benchmark from 3 to
  16 labeled questions.
- Verified 17 Python tests and 93% line coverage in offline mode.

## 1.0.0 - 2026-07-20

- Added FastAPI ingestion, file upload, query, health, document-list and audit APIs.
- Added the LangGraph workflow, ChromaDB retrieval, PostgreSQL/SQLite models,
  Docker configuration, evaluation scripts and unit/integration tests.
