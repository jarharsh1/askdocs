# Observability

## What it means
Observability is your ability to understand what is happening *inside* a running
system from the outside. Its three classic pillars are **logs**, **metrics**,
and **traces**.

## Logs
Timestamped records of events ("a query arrived", "ingestion finished"). Prefer
**structured logs** (JSON) — machines can parse and search them easily. Logs are
your witness when something breaks.

## Metrics
Numeric measurements over time, such as request count, error rate, and latency.
They power dashboards and alerts. AskDocs exposes metrics at `/metrics` in the
Prometheus format, so a monitoring system can scrape them.

## Cost & token tracking (LLMOps-specific)
Every LLM call consumes **tokens**, and tokens cost money. Tracking token usage
per request is essential to control spend, spot expensive queries, and stay
inside free-tier quotas. AskDocs counts prompt and completion tokens as metrics.

## Health endpoints
- `/health` — liveness: is the process running?
- `/ready` — readiness: is it ready to serve (e.g. is the index populated)?

## Why it matters
Without observability you are flying blind: you can't debug failures, you learn
about outages from angry users instead of alerts, and you can't see your costs.
