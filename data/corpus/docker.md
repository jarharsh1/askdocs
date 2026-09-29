# Docker & Containers

## What a container is
A container packages an application together with everything it needs to run —
code, runtime, system libraries, and dependencies — into a single, isolated
unit. Unlike a virtual machine, a container shares the host operating system
kernel, so it is lightweight and starts in seconds.

## Why containers matter
The core promise is *"it runs the same everywhere."* A container that works on
a laptop works identically in CI and in production, because the environment
travels with the app. This removes the classic "works on my machine" problem.

## Images vs containers
- An **image** is the immutable blueprint (a snapshot of the filesystem + config).
- A **container** is a running instance of an image.
You build an image once and run many containers from it.

## Dockerfile
A `Dockerfile` is the recipe for building an image. Good practices:
- Use a small base image such as `python:3.12-slim`.
- Use **multi-stage builds** to keep the final image small.
- Run as a **non-root** user for security.
- Add a `HEALTHCHECK` so the platform knows when the app is healthy.

## Key commands
- `docker build -t myapp .` — build an image.
- `docker run -p 8000:8000 myapp` — run a container and map a port.
- `docker push registry/myapp:tag` — publish an image to a registry.
