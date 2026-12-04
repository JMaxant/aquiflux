# Phase 0

### What I built:
* Base project scaffolding (uv).
* Tooling (Taskfile) for local env setup
* Tooling (CI): use SHA for pinning the versions of actions to prevent supply chain attacks.
* Lefthook pre-commit using uv (lefthook binary is published on PyPI)
* * check only: file modification is a developer responsibility and should always be double checked.
* ADR 006: chosing a testing strategy in an API based python project

### New Python concepts:
* Environment & dependencies management (uv).
* static typing (mypy) and unit test framework (pytest)
* `--locked` option for uv run, to ensure compliance with version declared in uv.lock
* ADR on hexagonal design patterns:
* * ADR write-ups
* * Hexagonal design pattern/architecture concepts (domain, ports, adapters etc)


### What surprised me or what I got wrong:
* Contrary to PHP where Docker is pretty much required, uv makes it redundant both for python (@.python-version) and dependencies (@pyproject.toml).
* Taskfile vars inheritance (variable declared in a Taskfile is provided to included taskfiles)

### Open questions

