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
