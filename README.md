# Enterprise Agentic AI Knowledge Assistant

**Access-aware retrieval-augmented generation (RAG) for searching internal policies, runbooks and operational documentation.**

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-agent%20workflow-242938)
![ChromaDB](https://img.shields.io/badge/ChromaDB-vector%20search-F2A900)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
[![CI](https://github.com/Raghavendrahtml/enterprise-agentic-ai-knowledge-assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/Raghavendrahtml/enterprise-agentic-ai-knowledge-assistant/actions/workflows/ci.yml)
[![Local LLM validation](https://github.com/Raghavendrahtml/enterprise-agentic-ai-knowledge-assistant/actions/workflows/local-llm.yml/badge.svg)](https://github.com/Raghavendrahtml/enterprise-agentic-ai-knowledge-assistant/actions/workflows/local-llm.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

Portfolio project by **Raghavendra Huliyurdurga Mallesha**.

**Free real LLM option:** run a small downloaded model locally through Ollama with no paid API key.
The model-free demo remains the default. [Local LLM setup](docs/OLLAMA.md).

**33 passing automated tests · 94% Python line coverage · 40-question extended evaluation**

[Quick start](#quick-start) · [How it works](#how-it-works) · [Evaluation](#evaluation) · [API](#rest-api) · [Design notes](docs/DESIGN.md)

## Business problem

Employees frequently spend time searching scattered internal policies, operational runbooks and
technical documentation. A general-purpose chatbot can produce unsupported answers or surface
documents an employee should not see. This assistant addresses that problem by searching approved
knowledge, grounding responses in cited passages, and enforcing document-level permissions **before
retrieval**. Administrators can manage the knowledge base and inspect operational audit events.

## What the assistant does

| Capability | Implementation |
|---|---|
| Knowledge ingestion | Multipart file upload or JSON; parsing, SHA-256 deduplication, overlapping chunks |
| Agent workflow | Seven LangGraph processing nodes; route to knowledge search, catalog or guardrail refusal |
| Evidence retrieval | ChromaDB cosine search with normalized lexical embeddings, role-aware filters and configurable top-k |
| Answer generation | Offline deterministic excerpts, free local Ollama generation, or optional OpenAI generation and semantic embeddings |
| Access control | Server-resolved API-key identity; viewer, analyst and administrator roles |
| Web workspace | Document upload, question answering, expandable source citations, audit events, responsive layout |
| Persistence | SQLAlchemy with SQLite for local demo or PostgreSQL through Docker Compose |
| Engineering quality | Automated tests, CI, reproducible labeled evaluation, browser/API smoke scripts |

## Demonstration

![Actual dashboard running in GitHub Actions with a cited policy answer](docs/demo/dashboard.png)

*Captured from the real browser end-to-end test against Docker/PostgreSQL, using fictional policies.*

The responsive dashboard is served by the actual FastAPI backend, not a static mockup.
It lets an administrator load synthetic company documents, ask a question, expand citations,
inspect audit activity and switch to a viewer to demonstrate restricted visibility.

**Example interaction:** An employee asks *“How many remote days are allowed each week?”*.
The response retrieves the fictional Remote Work Policy, which states that employees may
work remotely up to three days per week with manager approval. Selecting a citation reveals
the underlying policy excerpt. [Actual local API example](docs/demo/api-example.json).

[Viewer access](docs/demo/viewer.png) · [Audit events](docs/demo/audit.png) · [Guardrail refusal](docs/demo/guardrail.png) · [Mobile view](docs/demo/mobile.png) · [Swagger API](docs/demo/swagger.png).

See the [passing CI validation run](https://github.com/Raghavendrahtml/enterprise-agentic-ai-knowledge-assistant/actions/runs/49671503594)
and [full walkthrough](docs/DEMO.md). No public backend deployment is currently available.

## Quick start

The default is a local, no-cost demo with synthetic documents, deterministic lexical
embeddings and excerpt-based answer generation. It does **not** need an OpenAI key,
a model download, PostgreSQL or Docker. Python 3.11–3.13 is specified; Python 3.12 is tested.

### Windows PowerShell

```powershell
git clone https://github.com/Raghavendrahtml/enterprise-agentic-ai-knowledge-assistant.git
cd enterprise-agentic-ai-knowledge-assistant
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### macOS / Linux

```bash
git clone https://github.com/Raghavendrahtml/enterprise-agentic-ai-knowledge-assistant.git
cd enterprise-agentic-ai-knowledge-assistant
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
cp .env.example .env
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

1. Open [http://localhost:8000](http://localhost:8000).
2. Select **Administrator** and **Load sample documents**.
3. Ask **How many remote days are allowed each week?** Expand a citation.
4. Inspect **View audit events**, then disconnect and select **Viewer**.
5. List available sources to verify that only public documents are visible.

Interactive Swagger UI: [http://localhost:8000/docs](http://localhost:8000/docs).
Use only the included synthetic data with the public demo keys.

### Docker / PostgreSQL

Copy `.env.example` to `.env` and run:

```bash
docker compose -p knowledge-v21 up --build
```

This starts the FastAPI service and PostgreSQL. ChromaDB persists in a named volume.
The API is exposed on loopback port 8000, and PostgreSQL is private to the Compose
network. Version 2.1 updates the hash embedding algorithm and uses a new default SQLite
database and vector collection. For existing installations, preserve existing data, stop
the old Compose project and re-ingest authorized documents into a fresh database and new
collection; do not delete old volumes. The fixed Compose database password is a demonstration-only value; do not
use it for a real deployment. Run the HTTP smoke test against the running service:

```bash
python scripts/smoke_http.py
```

## How it works

```mermaid
flowchart TD
    UI[Browser workspace or API client] --> API[FastAPI]
    API --> Identity[Resolve authenticated identity and role]
    Identity --> Actions{Request type}
    Actions -->|Admin ingestion| Parse[Parse and SHA-256 deduplicate]
    Parse --> Split[Split with overlap]
    Split --> Embed[Embedding provider]
    Embed --> V[(ChromaDB vectors + access metadata)]
    Parse --> DB[(SQL metadata, history, audit)]
    Actions -->|Question| Guard[1 · Guardrail]
    Guard -->|Blocked| Refuse[6 · Refuse]
    Guard -->|Allowed| Route[2 · Select tool]
    Route -->|Search| Search[3 · Role-filtered retrieval]
    Route -->|Catalog| Catalog[4 · Accessible sources]
    Search -.-> V
    Catalog -.-> V
    Search --> Answer[5 · Evidence-grounded answer or abstention]
    Answer --> Final[7 · Finalize]
    Catalog --> Final
    Refuse --> Final
    Final --> DB
    Final --> API
    API --> UI
```

**Ingestion:** extract text from UTF-8 text, Markdown, CSV, JSON, logs and text-extractable
PDFs; detect duplicate content; split into configurable 800-character chunks with 120-character
overlap; index 768-dimensional normalized lexical embeddings and access tags. Metadata and audit events live in the SQL database.

**Querying:** resolve a server-side principal from the API key, then invoke LangGraph.
The rule-based router selects search, catalog or a refusal. Search passes access filters
into ChromaDB, applies a minimum similarity threshold and sends only retrieved evidence to
the answer provider. If no evidence passes the threshold, the assistant abstains.

**Persistence:** save the query, citations count, route and latency. Conversation history
is isolated by authenticated subject and role. Each request returns a unique ID for tracing.

See [engineering design](docs/DESIGN.md) for the sequence diagram, database entities, design
trade-offs, testing approach and security boundaries.

## Authorization

| Role | Public | Internal | Restricted | Upload / audit |
|---|:---:|:---:|:---:|:---:|
| Viewer | Yes | — | — | — |
| Analyst | Yes | Yes | — | — |
| Admin | Yes | Yes | Yes | Yes |

Keys are mapped to roles on the server; clients cannot upgrade permissions through an
`X-Role` header. A mismatched legacy header returns HTTP 403. The public local keys
`demo-viewer-key`, `demo-analyst-key` and `demo-admin-key` work only for the synthetic demo.
Production configuration rejects them and requires unique keys of at least 32 characters.
See [SECURITY.md](SECURITY.md).

## Evaluation

**CI validation:** Both the test/benchmark and Docker/PostgreSQL browser/API jobs passed in
[run #3](https://github.com/Raghavendrahtml/enterprise-agentic-ai-knowledge-assistant/actions/runs/49671503594).
The six screenshots are captured directly from that run.

**Reproducible measurements, not claimed production accuracy.** Both benchmarks use hash
embeddings, deterministic mock answers and fictional documents.

| Metric | Baseline retrieval | Extended end-to-end API benchmark |
|---|---:|---:|
| Documents / questions | 8 / 16 | 12 / 40 |
| Indexed chunks | — | 25 |
| Source Hit@4 | 16/16 (100%) | 39/40 (97.5%) |
| Source Hit@1 | 16/16 (100%) | 39/40 (97.5%) |
| Source MRR@4 | 1.000 | 0.975 |
| Role-filtered queries | 32 | 80 |
| Forbidden chunks / citations | 0 | 0 |

The longer benchmark includes five multi-chunk documents. The expected evidence phrase appeared
in the cited source excerpt in **28/40** cases and in both the mock answer and source excerpt in
**24/40** cases. Median local TestClient request latency was **20.19 ms** and p95 **31.10 ms**
(one run; hardware-dependent, not a network or production latency claim).

The first extended run with the earlier hash implementation scored 36/40 (90%) at top four;
normalizing common function words and simple word forms and increasing vectors from 384 to
768 dimensions improved the same development cases to 39/40 (97.5%). This is an iterative
development comparison, not an independent model-selection test.

The gap between source retrieval and phrase presence matters: finding the correct source
does not guarantee the answer has surfaced the relevant passage. These labeled development
cases include straightforward and longer-document questions; they are not an independent
holdout or a generated-answer accuracy benchmark.

```bash
python -m pytest --cov=app --cov-report=term-missing
python scripts/evaluate.py
python scripts/evaluate_extended.py
```

See [validation report](docs/VALIDATION.md) and [per-question extended results](docs/extended-benchmark-results.json).
Tests and benchmarks use isolated temporary databases, never the demo database.

## REST API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Operational status |
| GET | `/v1/me` | Authenticated identity and role |
| POST | `/v1/documents` | Admin JSON ingestion |
| POST | `/v1/documents/upload` | Admin multipart upload |
| GET | `/v1/documents` | Role-filtered document list |
| POST | `/v1/query` | Questions with cited answers |
| GET | `/v1/audit` | Admin audit events |

Seed the knowledge base before querying:

```bash
python scripts/seed_documents.py
python scripts/demo_query.py
```

Example API request (local synthetic demo):

```bash
curl http://localhost:8000/v1/query \
  -H "Content-Type: application/json" \
  -H "X-API-Key: demo-analyst-key" \
  -d '{"question":"How many remote days are allowed each week?","conversation_id":"demo"}'
```

The response includes the answer, route, selected tool, citations, request ID, latency and
retrieval-based score. The score is not a calibrated answer-confidence probability.

## Free local LLM with Ollama

For real generative inference without paid API calls, install Ollama from the official
[Windows download](https://ollama.com/download/windows) and disable its cloud features
(`OLLAMA_NO_CLOUD=1` on the Ollama server). Download the small local model:

```bash
ollama pull qwen2.5:1.5b
```

Update your ignored local `.env`:

```dotenv
LLM_PROVIDER=ollama
EMBEDDING_PROVIDER=hash
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=qwen2.5:1.5b
```

Run the native FastAPI app as shown in Quick start. For a real local provider smoke
test on isolated fictional data, run `python scripts/check_ollama.py`.
The model adapter uses loopback only, no inherited proxy or redirect, and no automatic
fallback to a paid model. A disconnected runtime receives HTTP 503. Keep the Ollama
port local; the app does not expose it. See [full setup and limitations](docs/OLLAMA.md).

## Optional semantic embedding and OpenAI answer generation

Set an actual `OPENAI_API_KEY` securely in your ignored local `.env` or shell environment.
Enable optional providers:

```dotenv
LLM_PROVIDER=openai
EMBEDDING_PROVIDER=openai
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
OPENAI_MODEL=gpt-4.1-mini
```

Re-index documents into the model-specific collection using a new relational database to
avoid duplicate protection against the existing corpus. External requests transmit questions
and retrieved context; only send information you have permission to share. Paid requests are
not part of automated CI. To explicitly validate both provider adapters using one fictional
example, set your key securely in the shell, then run:

```bash
python scripts/check_openai.py --allow-paid-api
```

## Project structure

```text
app/
  agent/        LangGraph workflow, state and guardrails
  api/          FastAPI endpoints
  rag/          Document chunking, embeddings, ChromaDB
  services/     Parsing, ingestion, LLM and query orchestration
  storage/      SQLAlchemy schema and session management
  static/       Responsive dashboard and synthetic policies
benchmarks/     Longer fictional documents and labeled questions
docs/           Design, demo walkthrough and validation evidence
sample_data/    Eight short fictional enterprise policies
scripts/        Seed, query, evaluation, browser and API smoke tests
tests/          Python unit and integration tests
.github/        Reproducible GitHub Actions CI workflow
```

## Scope and roadmap

This is a portfolio reference implementation, not a hardened enterprise deployment.
The default generator returns deterministic excerpts rather than using a generative model,
and lexical embeddings are not learned semantic embeddings. Rule-based tool selection
is not autonomous multi-agent reasoning. Live paid inference is entirely optional and requires a user-supplied key
and has not been validated here. The CI badge and workflow runs show actual completed job
status; do not interpret workflow configuration alone as proof of deployment.

Next steps: semantic-model comparison on a held-out dataset, citation passage ranking,
larger-corpus/load tests, OIDC/JWT, rate limiting, document scanning, immutable audit logging,
observability and production deployment with secure secrets and authorized data.

MIT licensed. See [SECURITY.md](SECURITY.md), [CONTRIBUTING.md](CONTRIBUTING.md) and
[CHANGELOG.md](CHANGELOG.md).
