# Engineering design

## Use case and boundaries

An employee searches an approved internal knowledge base for policies and procedures.
The assistant returns relevant evidence and, optionally, a generated answer. An
administrator can ingest a document and classify its visibility. Viewers and analysts
receive only sources their server-assigned role can read. The repository uses fictional
documents so the demonstration can run without customer information or an API key.

This is a modular portfolio reference implementation, not a certified enterprise system.

## Request lifecycle

```mermaid
sequenceDiagram
    participant U as Employee
    participant A as FastAPI
    participant G as LangGraph
    participant V as ChromaDB
    participant L as Answer provider
    participant D as SQL database
    U->>A: Question + API key
    A->>A: Resolve authenticated identity and role
    A->>D: Read history scoped to identity and role
    A->>G: Invoke workflow
    G->>G: Guardrail and tool selection
    alt Guardrail blocks request
        G-->>A: Refusal without citations
    else Source catalog
        G->>V: List role-filtered source metadata
        V-->>G: Authorized catalog
        G-->>A: Catalog answer
    else Knowledge search
        G->>V: Similarity query with access metadata filter
        V-->>G: Authorized top-k chunks
        alt Evidence available
            G->>L: Authorized context and scoped history
            L-->>G: Answer
        else Insufficient context
            G->>G: Return abstention without calling provider
        end
        G-->>A: Answer and citations
    end
    A->>D: Record query and audit event
    A-->>U: Answer, citations, route, latency and request ID
```

## Data model

| Store | Entity | Responsibility |
|---|---|---|
| SQLAlchemy / SQL | `knowledge_documents` | Document identity, title, source, class, tags, digest, chunk count |
| SQLAlchemy / SQL | `query_runs` | Request and scoped conversation IDs, role, question, answer, latency |
| SQLAlchemy / SQL | `audit_events` | Ingestion/query event, role, time, request reference and operational metadata |
| ChromaDB | Vector collection | Chunk text and embeddings with document ID, location and access level |

Relational metadata and document chunks are linked through a UUID; no foreign-key
constraint spans the SQL database and vector store. Ingestion attempts compensating
cleanup if either write fails. A durable outbox and reconciliation job would improve
recovery from a crash between stores. Schema changes require a migration strategy.

## Decisions and trade-offs

| Decision | Why | Limitation |
|---|---|---|
| LangGraph | Explicit routing and inspectable state rather than one opaque prompt | Rule-based routes; no autonomous planning |
| FastAPI | Typed request/response validation and generated API documentation | Needs authentication, rate-control and operational hardening for public hosting |
| Local Ollama provider | Real downloaded LLM generation without paid API calls; loopback only, no paid fallback | Requires local model storage and compute; small-model quality varies |
| Hash embedding default | Normalized 768-dimensional lexical hashing; no downloads or paid calls | Lexical matching misses paraphrases; optional semantic OpenAI adapter is not live-validated by default |
| Separate SQL and Chroma stores | Structured metadata and similarity search have different access patterns | Cross-store failure recovery needs stronger consistency guarantees |
| Role-bound API keys | Simple and testable for a local synthetic demo | Not SSO; replace with OIDC in real deployments |
| Evidence-first mock answers | Enables deterministic tests and distinguishes retrieval from generation | Not a generative model; phrase presence does not establish answer accuracy |

## Test strategy

- Unit tests cover parsers, guardrails, configuration, lexical embeddings and role mapping.
- API integration tests exercise ingestion, duplicate handling, citations, authorization,
  identity isolation and audit access.
- The baseline retrieval benchmark labels 16 questions across eight short policies.
- The extended benchmark sends actual FastAPI requests for 40 questions across 12 documents,
  includes multi-chunk synthetic handbooks, checks source rank and visible evidence phrases,
  and also issues viewer/analyst requests to detect forbidden citations.
- The workflow runs the Docker/PostgreSQL service and browser smoke script; job results
  and screenshot artifacts are available under GitHub Actions.
- An opt-in, paid provider check uses a single fictional question and embedding. It is
  separate from CI and requires a locally configured secret.

## Threat model and next steps

The local demo prevents client role escalation, uses metadata filtering before retrieval,
and isolates history by authenticated identity and role. It does not guarantee immunity
from prompt injection (especially malicious documents), data exfiltration or abuse.
Before handling real company information, implement OIDC/JWT verification, TLS,
rate limiting, access revocation, document scanning, immutable audit logging, retention
controls, secure deployment, and independent security review.

See [SECURITY.md](../SECURITY.md) for the security scope and [VALIDATION.md](VALIDATION.md)
for measured results and reproduction steps.
