# 0003. Run Python natively with uv, services in Docker, driven by Task

- **Status:** accepted
- **Date:** 2026-12-03

> **Revised before implementation.** The first version of this ADR (2026-11-24) chose to run
> everything, Python included, inside Docker. It was rewritten on 2026-12-03, before any of it
> was built, once bootstrapping the project showed that uv already covers what Docker brought for
> Python. The original text is in the git history.

## Plain-language summary

The project's Python code runs directly on the developer's computer, in an isolated folder
managed by a tool called uv, which also downloads the right Python version. The heavier pieces
of software it relies on, the database and later the search engine, run in isolated containers
(Docker) so nobody has to install them. A single command tool ("Task") gives short, memorable
commands such as `task test`, and the automated checks on GitHub run the same commands.

## Context

The owner does not want to install and manage Python versions by hand. The project needs a
PostgreSQL database from phase 2 and Elasticsearch in phase 6. Continuous integration (CI) must
behave like the local environment. The owner already uses and likes [Task](https://taskfile.dev).

Bootstrapping the project (issue #2) through one-off `docker run` commands showed the cost of
running Python in containers: files owned by root, a user without a home directory, a lost
package cache, long commands. It also showed that uv solves the problems Docker was meant to
solve for Python, unlike in PHP where the interpreter, its extensions and `php.ini` are
machine-wide:

- **Python version**: uv downloads and pins a standalone interpreter (`.python-version`),
  without touching the system.
- **Isolation**: dependencies live in the project's `.venv`, the equivalent of `vendor/`.
- **Reproducibility**: `uv.lock` pins every dependency, like `composer.lock`.

## Options considered

### Option A: everything in Docker Compose, wrapped by Task (first version of this ADR)

**Pros:** only Docker and Task on the host. **Cons:** user and permission workarounds, slower
commands, and the IDE needs a Docker interpreter (a paid JetBrains feature) or a second `.venv`
kept "for indexing only".

### Option B: everything native (uv + locally installed PostgreSQL and Elasticsearch)

**Pros:** fastest feedback. **Cons:** installing and upgrading PostgreSQL and Elasticsearch on
the host is heavy and drifts between machines and CI.

### Option C: Python native with uv, services in Docker Compose, wrapped by Task

**Pros:** fast commands, the IDE uses the project's `.venv` directly, no permission
workarounds; heavy services stay isolated and versioned in `compose.yaml`. **Cons:** uv must be
installed on the host; packaging the application as an image is postponed.

### Option D: Makefile instead of Task

**Pros:** available everywhere. **Cons:** awkward syntax, poor variable handling; the owner
prefers Task.

## Decision

Option C.

- Python and every Python tool run through uv (`uv sync`, `uv run …`), from the project's
  `.venv`. The Python version comes from `.python-version`.
- Backing services run in Docker Compose on **official images** (`postgres`, then
  `elasticsearch`). `compose.yaml` is introduced when the first service is needed (phase 2), not
  before.
- Task wraps both: `task test`, `task lint`, `task fmt`, and later `task up` / `task down` for
  the services.
- CI installs uv and Task with their official GitHub Actions and runs the same `task qa` (for `test`,
  `lint` and `fmt`)
  as a developer.

## Consequences

- Prerequisites on a machine: uv and Task; Docker from phase 2.
- The IDE points at `.venv` as a regular local interpreter: completion, debugger and test runner
  work without extra setup.
- Writing a Dockerfile for the application is no longer part of phase 0. Packaging the app as a
  production image (multi-stage build, non-root user) is a topic for a later deployment phase,
  with its own ADR.
- If a dependency ever needs system libraries that are painful to install natively (e.g. GDAL
  for geospatial work), this decision should be revisited.
