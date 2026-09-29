# Kubernetes

## What it is
Kubernetes (K8s) is a system for running and managing containers across many
machines. You describe the *desired state* ("run 3 copies of this app"), and
Kubernetes continuously works to make reality match that state.

## Core objects
- **Pod** — the smallest unit; one or more containers running together.
- **Deployment** — manages a set of identical Pods; handles rollouts and
  self-healing (restarts crashed Pods, replaces failed ones).
- **Service** — a stable network address that load-balances across Pods.
- **ConfigMap** — non-secret configuration injected as env vars or files.
- **Secret** — like a ConfigMap but for sensitive values (API keys, passwords).
- **HorizontalPodAutoscaler (HPA)** — automatically adds/removes Pods based on
  load (e.g. CPU usage).

## Health probes
Kubernetes checks container health with probes:
- **livenessProbe** — "is the app alive?" If it fails, K8s restarts the container.
- **readinessProbe** — "is the app ready to receive traffic?" If it fails, the
  Pod is temporarily removed from the Service load balancer.
AskDocs exposes `/health` for liveness and `/ready` for readiness.

## Why teams use it
Self-healing, easy scaling, zero-downtime rollouts, and a consistent way to run
workloads across cloud providers or on-prem.
