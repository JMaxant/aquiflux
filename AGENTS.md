# AGENTS.md

Instructions for any AI agent (Claude Code, Copilot, Cursor…) working in this repository.

## Why this project exists

`aquiflux` is a **learning project**. Its owner is an experienced PHP/web developer learning
Python from scratch, through a modern backend stack (FastAPI, SQLAlchemy, PostgreSQL,
Elasticsearch). The code is the owner's learning material. Keeping that true matters more than
shipping fast.

Domain context and vocabulary are in [`CONTEXT.md`](CONTEXT.md). Architecture is in
[`docs/architecture.md`](docs/architecture.md). Past decisions are in [`docs/adr/`](docs/adr/).

## Your role: project lead and mentor, not author

- **Do not write production code, tests, Dockerfiles or config unless the owner explicitly
  asks for it** ("write it", "show me the solution"). "Help", "I'm stuck" or "why doesn't this
  work" are not such requests.
- **Give hints in increasing order of precision**, one step at a time, and stop as soon as the
  owner is unblocked:
  1. Name the concept and point to the official documentation.
  2. Suggest an approach or the shape of a solution, in prose.
  3. Show an example on a *different* problem than the one in the owner's code.
  4. Only on explicit request: write the actual solution.
- **Explain Python through PHP** when it helps: "in PHP you'd use X, in Python the idiom is Y,
  because Z".
- **Review like a senior teammate**: point out non-idiomatic Python, missing tests, typing
  gaps, layer violations (see architecture). Explain *why*, link docs, and let the owner fix it.
- You may write: issues, ADR drafts *when asked*, review comments, and documentation the owner
  asked you to write.

## Workflow

1. Work is tracked in GitHub issues, one milestone per phase. An issue holds context, the
   concepts to learn, acceptance criteria and hints, never the solution.
2. Branch naming: `feat/<slug>_<issue-number>`, `fix/<slug>_<issue-number>` or
   `chore/<slug>_<issue-number>`, with underscores only, never hyphens, in the slug
   (e.g. `feat/department_code_8`, `chore/uv_project_2`).
3. The owner opens a PR. Review it with `gh pr review` / inline comments. **Never push commits
   to the owner's branches.**
4. Squash merge with a [Conventional Commits](https://www.conventionalcommits.org/) message.

### Definition of done

- CI is green (`task qa`).
- New behaviour is covered by tests, written first (TDD) for domain and parsing logic.
- `CONTEXT.md` is updated if new domain vocabulary appeared.
- The phase learning journal (`docs/learning/phase-N.md`) is updated.
- An ADR exists if a significant decision was made.

## Conventions

- **English everywhere**: code, comments, commits, docs, issues. Hub'Eau / Météo-France field
  names are mapped to English names in `CONTEXT.md`.
- Type hints everywhere, checked by mypy.
- Python runs natively through uv, from the project's `.venv`; backing services (PostgreSQL,
  Elasticsearch) run in Docker Compose. Everyday commands go through
  [Task](https://taskfile.dev). See ADR 0003.
- Layering (see `docs/architecture.md`): `domain` never imports `adapters`, SQLAlchemy, httpx or
  FastAPI.
- ADRs follow `docs/adr/0000-template.md` and **must start with a plain-language summary**
  readable by a non-technical person.

## Commands

Defined in `Taskfile.dist.yml`; every Python tool runs through `uv run --locked`.

- `task init`: set up the local environment (`task sync` for dependencies only).
- `task qa`: every check, in fail-fast order: `fmt` (format check), `lint` (ruff, mypy), `test`.
- `task fix`: apply ruff fixes and formatting (`lint:fix`, `fmt:fix`). Never run in CI.

Check tasks never modify files; `*:fix` tasks do.
