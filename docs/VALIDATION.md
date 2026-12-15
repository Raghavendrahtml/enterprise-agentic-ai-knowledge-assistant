# Validation report — December 15, 2026

Environment: Python 3.12.16; FastAPI 0.139.2; ChromaDB 1.5.9; LangGraph 1.2.25;
SQLAlchemy 2.1.10. Hash embeddings, deterministic mock answer generation, SQLite.
No external OpenAI calls were made.

## Automated validation

```bash
python -m ruff check app tests scripts
python -m ruff format --check app tests scripts
python -m pytest --cov=app --cov-report=term-missing
python scripts/evaluate.py
```

Result: 17 passing tests; 93% application line coverage. Tests cover ingestion,
duplicate handling, authorization, role escalation, document-list filtering,
conversation isolation, source catalog, citations, prompt guardrails and audit access.
A mocked adapter test checks OpenAI configuration reconstruction without storing the
API key. The isolated evaluation script ingests eight fictional documents and
checks 16 labeled retrieval questions plus 32 access-filtered viewer/analyst queries.

| Metric | Result |
|---|---:|
| Hit@4 | 16/16 (100%) |
| Hit@1 | 13/16 (81.25%) |
| MRR@4 | 0.906 |
| Forbidden-role chunks | 0 |

These metrics concern retrieval of labeled sources, not generated-answer accuracy
or large-scale enterprise performance. No production deployment, paid inference,
or security certification is claimed.

The dashboard JavaScript passed `node --check app/static/app.js`. The optional
Playwright browser smoke test is provided, but could not be executed here because
a working Chromium binary was unavailable.

To run the optional smoke test locally, install the browser extra with
`pip install -e ".[dev,browser]"`, run `python -m playwright install chromium`,
start the demo app on port 8000 with the default development configuration, and
run `python scripts/smoke_ui.py` against a fresh demo database.

## Version 2.1 validation and extended development benchmark

Local lint and formatting checks passed. The expanded Python suite passed **19 tests**
with **94% application line coverage**; an additional test verifies the OpenAI answer
adapter's messages and citation context using a mocked client, not live inference. A lexical normalization regression test
checks related word forms, and the live local HTTP smoke passed health, ingestion,
query/citation, upload, access, audit and refusal checks.

The second corpus adds four longer fictional handbooks to the eight original documents.
The actual FastAPI API is exercised through TestClient with isolated SQLite/ChromaDB
storage, hash embeddings and the mock answer provider. All 40 labeled cases are
published in `benchmarks/extended_cases.json`; the corpus is publicly reproducible.

| Metric | Measured result |
|---|---:|
| Corpus | 12 documents, 25 chunks; 5 multi-chunk documents |
| Source Hit@4 | 39/40 (97.5%) |
| Source Hit@1 | 39/40 (97.5%) |
| Source MRR@4 | 0.975 |
| Evidence phrase in expected source citation excerpt | 28/40 (70%) |
| Evidence phrase in mock answer and source excerpt | 24/40 (60%) |
| Viewer or analyst filtered API questions | 80 |
| Forbidden citations | 0 |
| Median local request latency | 20.19 ms |
| p95 local request latency | 31.10 ms |

The normalized 768-dimensional hash model also achieved 16/16 Hit@4 and Hit@1 on
the original 16 questions. The earlier 384-dimensional hash baseline achieved 36/40
source Hit@4 on the 40-case extended dataset; 39/40 after normalization compares the
same development dataset and should not be treated as a held-out result.

The exact-match phrase checks are strict literal evidence checks, not an answer-quality
judge or a measure of semantic correctness. Latency includes local TestClient HTTP handling,
SQL access and retrieval, not a production network or external model. See
[per-question results](extended-benchmark-results.json).

```bash
python scripts/evaluate_extended.py
```

The CI workflow includes an extended evaluation artifact and a separate Docker/PostgreSQL
job that installs Chromium, performs real browser interactions, captures screenshots,
and runs live HTTP checks. Actual completion status is available under GitHub Actions.
The optional provider check requires an explicitly supplied key and explicit paid-call flag;
it is not run in CI.

## Verified GitHub Actions integration run

[CI run #3](https://github.com/Raghavendrahtml/enterprise-agentic-ai-knowledge-assistant/actions/runs/49671503594)
completed successfully on the corrected application commit `924b3fb`. Both jobs passed:
Python installation, lint, tests, baseline and extended benchmark; Docker build, PostgreSQL
startup, real Playwright browser interactions, live HTTP API smoke, screenshot artifact upload,
and disposable container cleanup. The [six screenshots](DEMO.md#actual-browser-test-screenshots)
were downloaded directly from that run and are committed unmodified. An earlier workflow
failed on the demo citation, exposing a lexical similarity issue that was resolved and
revalidated on the corrected commit. Live external OpenAI inference remains untested.

## Version 2.2 local Ollama integration

Local automated test suite: **33 passing tests, 94% application line coverage**;
Ruff lint/format and JavaScript syntax checks passed. The additional tests mock
the Ollama HTTP response and verify the evidence prompt, loopback-only origin,
cloud and paid embedding configuration rejection, sanitized timeout/model errors,
no model request without evidence and HTTP 503 on provider failure. These local
unit tests do not prove real model inference. The separate
[Local LLM validation workflow](https://github.com/Raghavendrahtml/enterprise-agentic-ai-knowledge-assistant/actions/workflows/local-llm.yml)
uses a downloaded Qwen 2.5 1.5B model on a standard CPU-only runner with cloud
features disabled and checks a synthetic end-to-end RAG answer.
