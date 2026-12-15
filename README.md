# Enterprise Agentic AI Knowledge Assistant

An access-aware, document-grounded AI assistant built with **Python, FastAPI, LangGraph,
LangChain, ChromaDB, SQLAlchemy, and optional OpenAI providers**. It includes a responsive
web interface, a document ingestion pipeline, role-scoped retrieval, citations, conversation
history, and auditable API operations.

Designed and developed as an independent AI software engineering portfolio project by
Raghavendra Huliyurdurga Mallesha.

> **Demo status:** The default experience is a fully local, deterministic RAG prototype.
> Use the included synthetic documents only. Optional OpenAI calls and the Docker/PostgreSQL
> configuration have not been live-validated in this release. The browser dashboard
> is included, but its browser smoke test could not be run in the build environment. This is not a hardened
> production deployment.

## Demo

The web dashboard provides document search and upload, cited question answering,
and role-aware audit inspection.

### Run locally (Python 3.11–3.13; tested with Python 3.12)

Clone or extract the source, then open a terminal at the project root.

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**macOS / Linux**

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
cp .env.example .env
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

1. Open [http://localhost:8000](http://localhost:8000).
2. Choose **Administrator**, then **Load sample documents**. Eight fictional policies
   will be ingested (public, internal, and restricted).
3. Ask **How many remote days are allowed each week?** Open the citation to examine
   the evidence. In mock mode the answer includes retrieved excerpts rather than
   invoking a paid generative model.
4. Disconnect, choose **Viewer**, and list the available sources. Only the public
   documents should be visible. The administrator can upload new documents and view
   audit events.

Interactive Swagger UI: [http://localhost:8000/docs](http://localhost:8000/docs).

No OpenAI key, model download, PostgreSQL instance, or Docker installation is needed
for the basic local demo. The development-only API keys are documented in
`.env.example`; never put confidential information into this configuration.

### Command-line example

With the server running, in a second activated terminal:

```bash
python scripts/seed_documents.py
python scripts/demo_query.py
python scripts/evaluate.py
python -m pytest --cov=app --cov-report=term-missing
```

The evaluation and tests initialize separate temporary databases and do not modify
the application's documents.

## Architecture

```mermaid
flowchart TD
    UI[Browser dashboard] --> API[FastAPI]
    Client[API client] --> API
    API --> Auth[Server-mapped API key and identity]
    Auth --> Ingest[Document ingestion]
    Ingest --> Parse[File parsing and SHA-256 duplicate check]
    Parse --> Split[LangChain chunking]
    Split --> V[(ChromaDB vector index)]
    Auth --> Graph[LangGraph workflow]
    Graph --> Guard[Guardrail check]
    Guard -->|blocked| Refuse[Refusal]
    Guard -->|allowed| Route[Rule-based tool router]
    Route -->|source catalog| Catalog[Authorized sources]
    Route -->|knowledge search| Search[Role-filtered retrieval]
    Search --> V
    V --> Answer[Mock or optional OpenAI answer]
    Answer --> API
    Catalog --> API
    Refuse --> API
    API --> DB[(SQLite or PostgreSQL metadata, history, audit)]
```

- **Ingestion:** UTF-8 text, Markdown, CSV, JSON, logs and text-extractable PDFs;
  SHA-256 duplicate detection; configurable 800-character chunks with 120-character
  overlap; metadata tagging; rollback handling.
- **RAG:** 384-dimensional deterministic lexical embeddings, cosine similarity and
  top-k retrieval; optional OpenAI embeddings with model-specific index isolation.
  The local embeddings are not learned semantic embeddings.
- **Agent workflow:** seven LangGraph nodes (guardrail, select_tool, retrieve,
  catalog, answer, refuse, finalize). Routing is rule-based rather than autonomous
  multi-agent reasoning. An unanswered question does not invoke the LLM when evidence
  is insufficient.
- **Persistence:** relational tables for knowledge documents, query runs and audit
  events; conversation history isolated by authenticated subject and role.
- **Web UI:** same-origin static HTML, CSS and JavaScript served by FastAPI. All
  displayed knowledge and citations come from the live API; credentials remain in
  page memory and are cleared on disconnect.

## Authorization model

The API key is mapped to a configured server-side identity and role. Clients cannot
upgrade permissions using an X-Role header. A mismatched legacy header returns 403.

| Role | Public | Internal | Restricted | Ingest / audit |
|---|---|---|---|---|
| Viewer | Yes | No | No | No |
| Analyst | Yes | Yes | No | No |
| Admin | Yes | Yes | Yes | Yes |

For local development, the demonstration keys are public: `demo-viewer-key`,
`demo-analyst-key`, and `demo-admin-key`. Production configuration rejects these
keys and requires unique keys of at least 32 characters. Configure `APP_USERS`
as a JSON object of subject identifiers, keys, and assigned roles. Store real values
in a local environment file or a secret manager; never commit them.

**Limitations:** This is API-key-based identity, not an enterprise OIDC system.
The simple pattern-based prompt guardrails are not a comprehensive defense against
adversarial inputs. Audit records are not immutable, and the application stores
conversation content. A real deployment needs TLS, OIDC/JWT, rate limiting,
document scanning, secrets management, retention policies, immutable audit logging,
and a security assessment. See [SECURITY.md](SECURITY.md).

## REST API

| Method | Endpoint | Access |
|---|---|---|
| GET | `/health` | Operational status |
| GET | `/v1/me` | Authenticated identity and role |
| POST | `/v1/documents` | Admin: JSON ingestion |
| POST | `/v1/documents/upload` | Admin: multipart upload |
| GET | `/v1/documents` | Role-filtered metadata |
| POST | `/v1/query` | Role-filtered query and citations |
| GET | `/v1/audit` | Admin: recent audit activity |

Example (local synthetic data only):

```bash
curl http://localhost:8000/v1/query \
  -H "Content-Type: application/json" \
  -H "X-API-Key: demo-analyst-key" \
  -d '{"question":"How many remote days are allowed each week?","conversation_id":"demo"}'
```

The result includes answer text, route, selected tool, citations, query latency,
request ID, and similarity-based score. Scores are not calibrated answer confidence.

## Evaluation results

The following results were measured locally on December 15, 2026, using Python 3.12
with hash embeddings and the mock LLM:

| Check | Result |
|---|---:|
| Automated Python tests | 17 passed |
| Application line coverage | 93% |
| Synthetic documents | 8 |
| Labeled retrieval questions | 16 |
| Hit rate at 4 | 100% (16/16) |
| Hit rate at 1 | 81.25% (13/16) |
| MRR at 4 | 0.906 |
| Forbidden retrieval chunks in 32 viewer/analyst queries | 0 |

These are **retrieval-only, small synthetic dataset** results, not production
accuracy or generated-answer accuracy. The benchmark is repeatable with
`python scripts/evaluate.py`. Coverage concerns Python application lines; it
does not measure frontend or external model calls. See [docs/VALIDATION.md](docs/VALIDATION.md).

## Optional OpenAI mode

To explicitly enable paid external calls, set `OPENAI_API_KEY` in the ignored
local `.env`, then set:

```dotenv
LLM_PROVIDER=openai
EMBEDDING_PROVIDER=openai
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
OPENAI_MODEL=gpt-4.1-mini
```

Re-index documents into the new model-specific collection using **a new relational
database** (duplicate protection is per relational database). OpenAI calls transmit
question and retrieved text to the selected external model provider; use only
authorized information. The adapter reconstruction is covered by a mocked unit test,
not a real external inference test.

## Docker configuration (optional, unvalidated here)

Copy `.env.example` to `.env`, then run:

```bash
docker compose up --build
```

The app is exposed only on host loopback port 8000; PostgreSQL is private to the
Compose network. The fixed Compose database password is for this network-isolated
synthetic-data demonstration only. Version 2 uses a new schema and collection naming
scheme. If reusing data from v1, back it up and migrate it separately; do not delete
existing data. The local SQLite default has a new filename.

## Project layout

```text
app/
  agent/        LangGraph state, workflow, guardrails
  api/          FastAPI routes
  rag/          Chunking, embeddings, vector search
  services/     Document parsing, ingestion, LLM, query service
  storage/      Relational data models
  static/       Web interface and synthetic sample dataset
sample_data/    Eight fictional enterprise documents
scripts/        Seed, demo query, retrieval evaluation
tests/          Unit and API integration tests
docs/           Validation report
.github/        Continuous integration workflow
```

License: MIT. Contributions and security reporting: see CONTRIBUTING.md and SECURITY.md.
