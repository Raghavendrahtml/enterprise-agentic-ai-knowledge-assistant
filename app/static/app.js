const $ = (id) => document.getElementById(id);
let apiKey = "";
let identity = null;
let conversationId = crypto.randomUUID();
let demoMode = false;
let busy = false;
let connectionId = 0;
const create = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};

async function api(path, options = {}, key = apiKey) {
  const headers = new Headers(options.headers || {});
  if (key) headers.set("X-API-Key", key);
  if (options.body && !(options.body instanceof FormData)) headers.set("Content-Type", "application/json");
  const response = await fetch(path, { ...options, headers });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail || {});
    throw new Error(detail === "{}" ? `Request failed (${response.status})` : detail);
  }
  return data;
}

async function checkHealth() {
  try {
    const health = await api("/health", {}, "");
    $("status").textContent = health.status === "ok" ? "Service online" : health.status;
    $("mode").textContent = health.llm_provider === "mock"
      ? "Offline demo · deterministic answers from retrieved evidence"
      : health.llm_provider === "ollama"
        ? "Local Ollama · no paid API required"
        : `Model provider: ${health.llm_provider}`;
    demoMode = health.environment === "development" && ["mock", "ollama"].includes(health.llm_provider);
    $("demo").hidden = !demoMode;
  } catch (error) {
    $("status").textContent = "Service unavailable";
    $("status").classList.add("offline");
    $("login-error").textContent = error.message;
  }
}

async function refreshDocuments() {
  const active = connectionId;
  const docs = await api("/v1/documents");
  if (active !== connectionId) return;
  $("documents").replaceChildren();
  if (!docs.length) $("documents").append(create("p", "No accessible documents yet.", "muted"));
  for (const doc of docs) {
    const item = create("div", undefined, "document");
    item.append(create("strong", doc.title), create("span", `${doc.access_level} · ${doc.chunk_count} chunks`));
    $("documents").append(item);
  }
}

function resetChat() {
  conversationId = crypto.randomUUID();
  $("messages").replaceChildren();
  const empty = create("div", undefined, "empty");
  empty.append(create("h3", "Find answers in your knowledge base"), create("p", "Ask about documents available to your role, then inspect the citations."));
  const suggestions = create("div", undefined, "suggestions");
  for (const [label, question] of [["Remote work policy", "How many remote days are allowed each week?"], ["List sources", "What documents are available?"]]) {
    const button = create("button", label, "secondary");
    button.addEventListener("click", () => { empty.remove(); ask(question); });
    suggestions.append(button);
  }
  empty.append(suggestions);
  $("messages").append(empty);
}

async function connect(key) {
  $("login-error").textContent = "";
  try {
    const me = await api("/v1/me", {}, key);
    apiKey = key;
    identity = me;
    connectionId += 1;
    $("key").value = "";
    $("role").textContent = identity.role;
    $("identity").textContent = identity.subject;
    $("admin").hidden = identity.role !== "admin";
    $("seed").hidden = !demoMode;
    $("login").hidden = true;
    $("workspace").hidden = false;
    resetChat();
    await refreshDocuments();
    $("question").focus();
  } catch (error) {
    $("login-error").textContent = error.message;
    $("sidebar-error").textContent = error.message;
  }
}

function appendAnswer(data) {
  const item = create("div", data.answer, "message assistant");
  item.append(create("div", `${data.route.replaceAll("_", " ")} · ${data.latency_ms} ms · retrieval score ${data.confidence.toFixed(2)}`, "meta"));
  const refs = create("div", undefined, "citations");
  for (const citation of data.citations) {
    const details = create("details", undefined, "citation");
    details.append(
      create("summary", `[${citation.index}] ${citation.title} · score ${citation.score.toFixed(2)}`),
      create("p", citation.excerpt),
      create("p", citation.source, "muted"),
    );
    refs.append(details);
  }
  item.append(refs);
  $("messages").append(item);
}

async function ask(question) {
  if (!identity || busy || question.trim().length < 3) return;
  busy = true;
  $("messages").querySelector(".empty")?.remove();
  $("send").disabled = true;
  $("reset").disabled = true;
  const active = connectionId;
  $("messages").append(create("div", question, "message user"));
  $("question").value = "";
  const loading = create("div", "Searching authorized documents…", "message assistant");
  $("messages").append(loading);
  $("messages").scrollTop = $("messages").scrollHeight;
  try {
    const data = await api("/v1/query", { method: "POST", body: JSON.stringify({ question, conversation_id: conversationId }) });
    if (connectionId !== active) return;
    loading.remove();
    appendAnswer(data);
  } catch (error) {
    if (connectionId === active) loading.textContent = error.message;
  } finally {
    busy = false;
    $("send").disabled = false;
    $("reset").disabled = false;
    $("messages").scrollTop = $("messages").scrollHeight;
  }
}

$("login-form").addEventListener("submit", (event) => { event.preventDefault(); connect($("key").value.trim()); });
document.querySelectorAll("[data-demo]").forEach((button) => button.addEventListener("click", () => connect(`demo-${button.dataset.demo}-key`)));
$("query-form").addEventListener("submit", (event) => { event.preventDefault(); ask($("question").value.trim()); });
document.querySelectorAll("[data-question]").forEach((button) => button.addEventListener("click", () => ask(button.dataset.question)));
$("reset").addEventListener("click", resetChat);
$("logout").addEventListener("click", () => {
  connectionId += 1;
  apiKey = "";
  identity = null;
  $("workspace").hidden = true;
  $("login").hidden = false;
  $("documents").replaceChildren();
  $("messages").replaceChildren();
  $("audit-dialog").close();
  $("audit-entries").replaceChildren();
  $("sidebar-error").textContent = "";
  $("login-error").textContent = "";
  $("key").focus();
});
$("upload-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const submit = event.target.querySelector("button[type=submit]");
  submit.disabled = true;
  $("sidebar-error").textContent = "";
  try {
    await api("/v1/documents/upload", { method: "POST", body: new FormData(event.target) });
    event.target.reset();
    await refreshDocuments();
  } catch (error) { $("sidebar-error").textContent = error.message; }
  finally { submit.disabled = false; }
});
$("seed").addEventListener("click", async () => {
  $("seed").disabled = true;
  $("sidebar-error").textContent = "";
  try {
    const samples = await fetch("/static/samples.json").then((response) => response.json());
    for (const sample of samples) {
      try { await api("/v1/documents", { method: "POST", body: JSON.stringify(sample) }); }
      catch (error) { if (!error.message.toLowerCase().includes("duplicate")) throw error; }
    }
    await refreshDocuments();
  } catch (error) { $("sidebar-error").textContent = error.message; }
  finally { $("seed").disabled = false; }
});
$("audit").addEventListener("click", async () => {
  const active = connectionId;
  try {
    const entries = await api("/v1/audit?limit=30");
    if (active !== connectionId) return;
    $("audit-entries").replaceChildren();
    if (!entries.length) $("audit-entries").append(create("p", "No audit events yet."));
    for (const entry of entries) {
      const item = create("div", undefined, "audit-entry");
      item.append(create("strong", entry.event_type.replaceAll("_", " ")), create("p", `${entry.actor_role} · ${new Date(entry.created_at).toLocaleString()}`, "muted"), create("pre", JSON.stringify(entry.details, null, 2)));
      $("audit-entries").append(item);
    }
    $("audit-dialog").showModal();
  } catch (error) { $("sidebar-error").textContent = error.message; }
});
$("close-audit").addEventListener("click", () => $("audit-dialog").close());
checkHealth();
