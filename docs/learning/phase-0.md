# Phase 0

### What I built:
* Base project scaffolding (uv).
* Tooling (Taskfile) for local env setup
* Tooling (CI): use SHA for pinning the versions of actions to prevent supply chain attacks.

### New Python concepts:
* Environment & dependencies management (uv).
* static typing (mypy) and unit test framework (pytest)
* `--locked` option for uv run, to ensure compliance with version declared in uv.lock

### What surprised me or what I got wrong:
* Contrary to PHP where Docker is pretty much required, uv makes it redundant both for python (@.python-version) and dependencies (@pyproject.toml).

### Open questions

