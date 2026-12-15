# Security and data handling

This is a local portfolio demonstration, not a production-ready security product.

- The demo credentials are deliberately public. Never ingest confidential or personal
  data while running with these credentials. Development binds to localhost by default.
- Configure unique server-owned identities and keys before sharing an instance.
  Production configuration rejects short and demo keys; role selection is server-side.
- Query history is partitioned by authenticated subject and assigned role.
- Restricted document retrieval is permission-filtered. Pattern-based prompt guardrails
  are a limited control and must not be relied on as the only defense.
- The database stores document metadata, queries, answers and audit information.
  Protect and retain those records appropriately; audit storage is mutable.
- Do not commit real documents, secrets, tokens, API keys, local databases or credentials.
- Optional OpenAI mode sends retrieved document text and questions outside the local
  system; enable it only with authorized data and appropriate policies.
- Deploy with TLS, a formal authentication system, rate limiting, file scanning,
  data retention and a security review before using actual enterprise data.

Report suspected vulnerabilities privately to the repository owner rather than opening
a public issue containing exploit details or sensitive information.

## Local Ollama provider

Only loopback HTTP origins are accepted; cloud model names and remote registries are
rejected. Turn off cloud features in the Ollama runtime itself and never expose its
unauthenticated server to the internet. The app has no automatic hosted-model fallback.
Local inference does not guarantee prompt-injection resistance or factual correctness.
