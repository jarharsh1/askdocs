# CI/CD

## Definitions
- **CI (Continuous Integration):** every code change is automatically built and
  tested, so problems are caught early — before they reach the main branch.
- **CD (Continuous Delivery/Deployment):** every change that passes CI is
  automatically packaged (and optionally released) so shipping is routine, not
  risky.

## GitHub Actions
GitHub Actions runs **workflows** — YAML files in `.github/workflows/`. A
workflow has **jobs**, and each job has **steps**. Common triggers are `push`
and `pull_request`.

A typical pipeline for this project:
1. **Lint** — check code style (e.g. `ruff`).
2. **Test** — run the test suite (`pytest`).
3. **Build** — build the Docker image.
4. **Push** — publish the image to a registry.

## Container registries
A registry stores built images. **GitHub Container Registry (ghcr.io)** is free
for public images and integrates with GitHub Actions, so CI can build an image
and push it to `ghcr.io/<owner>/<repo>` automatically.

## Why it matters
CI/CD turns "deploying is scary and manual" into "every green commit is
shippable", giving fast, reliable, repeatable releases.
