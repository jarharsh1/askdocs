# LLMOps

## What it is
LLMOps is the practice of running applications built on large language models
reliably in production. It extends DevOps and MLOps with concerns that are
specific to LLMs: prompts, retrieval, evaluation, token cost and safety.

## The lifecycle
1. **Build** — design prompts, choose a model, and connect your data (for
   example with RAG).
2. **Evaluate** — measure answer and retrieval quality on a fixed set of test
   questions before shipping a change.
3. **Deploy** — package the app as containers or serverless functions and release
   it through CI/CD.
4. **Monitor** — track latency, errors, token usage, cost and answer quality in
   production.
5. **Improve** — use what monitoring reveals to refine prompts, retrieval and data.

## Key practices
- **Configuration over code:** model names, endpoints and keys come from
  environment variables, so the same build runs everywhere.
- **Provider abstraction:** code against one interface, such as the
  OpenAI-compatible API, so you can switch between providers like Groq and
  NVIDIA NIM without rewriting the app.
- **Graceful degradation:** if the LLM provider fails, times out or is
  rate-limited, fall back to a simpler answer instead of showing an error page.
  AskDocs falls back to an extractive answer and shows a warning.
- **Evaluation sets:** keep question and expected-answer pairs, and run them in
  CI to catch regressions when you change chunking, embeddings or prompts.
- **Cost control:** count prompt and completion tokens per request and watch
  free-tier limits.

## Secrets
API keys must never be committed to git or sent to the browser. Store them in
the platform's secret manager (Kubernetes Secrets, Vercel environment variables)
and read them only on the server.
