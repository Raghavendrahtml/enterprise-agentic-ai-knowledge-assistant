# Run a real language model for free with Ollama

The assistant supports three answer providers:

| Provider | What runs | API billing |
|---|---|---|
| `mock` (default) | Deterministic retrieved excerpts | None |
| `ollama` | A downloaded model on a local Ollama server | No paid API calls |
| `openai` | Optional hosted model | Requires a separately configured API key |

Local Ollama inference is optional, and the default demo remains available without
any model download. Ollama uses your own CPU/GPU, memory, disk space and electricity.
Use the included synthetic documents, not confidential data, for this demonstration.

## Windows setup

These steps apply to the native local app, not the Docker Compose configuration.

1. Install the official [Ollama for Windows](https://ollama.com/download/windows).
2. In PowerShell, set local-only mode for Ollama. Then completely quit Ollama
   from its Windows tray icon and relaunch it so the configuration takes effect.

   ```powershell
   setx OLLAMA_NO_CLOUD 1
   ```

   Ollama also supports setting `disable_ollama_cloud` to `true` in its
   `~/.ollama/server.json` configuration. See the [official local FAQ](https://docs.ollama.com/faq).

3. Open a new PowerShell window and pull the small model:

   ```powershell
   ollama pull qwen2.5:1.5b
   ollama list
   ```

   The model is approximately 986 MB, in addition to Ollama's binary installation
   and Python dependencies. If desired, verify the model interactively with
   `ollama run qwen2.5:1.5b` (exit with `/bye`).

4. Clone the repository and install it if not already installed. For an existing
   working copy, run `git pull` first and then reinstall the editable package.

   ```powershell
   git clone https://github.com/Raghavendrahtml/enterprise-agentic-ai-knowledge-assistant.git
   cd enterprise-agentic-ai-knowledge-assistant
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -e ".[dev]"
   Copy-Item .env.example .env
   ```

5. In your **local ignored** `.env` file, update the existing provider settings.
   Keep the other database and synthetic-demo settings unchanged.

   ```dotenv
   EMBEDDING_PROVIDER=hash
   LLM_PROVIDER=ollama
   OLLAMA_BASE_URL=http://127.0.0.1:11434
   OLLAMA_MODEL=qwen2.5:1.5b
   OLLAMA_TIMEOUT_SECONDS=180
   ```

   No OpenAI API key is needed. Existing local lexical embeddings remain compatible:
   changing only the answer provider requires no re-indexing or new database.

6. Start the FastAPI application:

   ```powershell
   python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```

   Open [http://localhost:8000](http://localhost:8000), use Administrator,
   load the sample documents and ask about the remote-work policy. The dashboard
   identifies the selected provider as local Ollama. Citations are returned from the RAG
   pipeline, not inferred from the generated text.

## Test real generation

With Ollama running and the model installed, run this from the repository:

```powershell
python scripts/check_ollama.py
```

The script uses an isolated temporary SQLite/vector store and a fictional
public and restricted policy. It invokes the real FastAPI query endpoint,
checks the generated answer contains the expected number of remote days and a
citation index, checks that only authorized source citations were returned,
and checks the guardrail refusal. It does not modify your demo database or use paid API calls.

The [Local LLM validation workflow](https://github.com/Raghavendrahtml/enterprise-agentic-ai-knowledge-assistant/actions/workflows/local-llm.yml)
runs the same smoke check on a standard CPU-only runner with Ollama cloud features disabled.
Actual completed workflow results, rather than workflow configuration alone, establish
whether the real-generation test succeeded.

## Security and performance

- The local provider accepts only loopback HTTP origins, disables proxy inheritance
  and redirects, and rejects cloud model names. Configure Ollama itself with
  cloud features disabled, as above. Do not expose its unauthenticated port to the internet.
- The app requires hash embeddings in Ollama mode to avoid accidental paid embedding
  requests and deliberately does not fall back to OpenAI or another paid provider. If
  the local runtime is unavailable, the query returns HTTP 503.
- The adapter uses the authorized retrieved chunks and identity-scoped conversation
  history already established by the application. Small language models still
  can hallucinate, misread citations or fail to follow prompts; inspect the evidence.
- Generation uses a 4,096-token context setting and up to 256 output tokens; the
  runtime is asked to unload the model after a response to limit ongoing RAM use.
  Longer prompts/history may be truncated by the runtime. Responses may be slow on CPU.
- The default lexical embedding remains deterministic and offline; this is not a
  learned semantic embedding. No additional model download is required for retrieval.
- The software is not a hardened hosted multi-tenant service. The no-authentication
  local Ollama endpoint is only appropriate behind the local application.

For troubleshooting, check `ollama list`, confirm Ollama is running, and try
`ollama run qwen2.5:1.5b`. Change `LLM_PROVIDER=mock` to return to the model-free
demo immediately, then restart FastAPI.

Official references: [Ollama Windows](https://docs.ollama.com/windows),
[chat API](https://docs.ollama.com/api/chat), [local authentication](https://docs.ollama.com/api/authentication),
[model page](https://ollama.com/library/qwen2.5:1.5b).
