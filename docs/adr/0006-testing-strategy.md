# 0006. Test with fakes, recorded HTTP responses and a real PostgreSQL

- **Status:** accepted
- **Date:** 2026-12-04

## Plain-language summary

Tests will rely on real data, recorded once from open data published by the French government.
They will also run against a real, dedicated and disposable database. This allows us to test real
behavior and catch bugs that matter, rather than merely confirming our own hypotheses.
Furthermore, automated testing avoids reliance on a public service that may change or be
discontinued unannounced. The downside is that attention must be given to the validity of the
records, as they can drift from what the service actually returns, and automated testing will
require Docker for the database.

## Context

`aquiflux` reads data from an external HTTP API (Hub'Eau), will store it in PostgreSQL from
phase 2, and is built test-first for domain and parsing logic (`AGENTS.md`). The hexagonal design
([ADR 0005](0005-hexagonal-design-pattern.md)) already splits the code into layers that do not
carry the same risks:

| Layer         | What can go wrong                                                                | What a test needs                                       |
|---------------|----------------------------------------------------------------------------------|---------------------------------------------------------|
| `domain`      | Wrong validation or calculation (a `BssCode`, a `DepartmentCode`, a time series) | Nothing: plain Python objects                           |
| `services`    | Wrong orchestration (pagination loop, what is saved, in which order)             | Something that *behaves* like a client and a repository |
| `adapters`    | The API's JSON is not what we think; the SQL or the mapping is wrong             | The real JSON shape; the real database engine           |
| `entrypoints` | Wrong wiring, wrong arguments or exit codes                                      | A few smoke tests                                       |

Constraints:

- Tests must run **offline**, locally and in CI (`task qa`), and give the same result every time.
- The Hub'Eau API is a public service: it is slow at times, paginated, may change, and must not be
  hammered by a test suite run on every commit.
- This is a Python and pytest learning project: the approach must keep tests short and readable, and
  fit a red-green-refactor rhythm.
- PostgreSQL runs in Docker Compose from phase 2 ([ADR 0003](0003-native-python-with-uv-services-in-docker.md)).

*PHP parallel:* the same trade-off as choosing between PHPUnit `createMock()` everywhere, a
SQLite database standing in for MySQL, or a real MySQL in a container for Doctrine repository
tests.

## Options considered

### Option A: mock everything (HTTP client, database session)

Replace `httpx` and the SQLAlchemy `Session` with `unittest.mock` objects, and assert which
methods were called with which arguments.

**Pros:** fast, no setup, no Docker. **Cons:** the mocks encode *our assumptions* about Hub'Eau and about SQL, so they
pass precisely when those
assumptions are wrong (a renamed JSON field, a constraint violation, a wrong join): the regressions we most want
to catch go unseen. Tests assert *how* the code works (call sequences) rather than *what* it produces, so every
refactor breaks them. Mocking a SQLAlchemy session is notoriously verbose, a poor first contact with
pytest.

### Option B: recorded HTTP responses, real test database, in-memory fakes for the core

Each layer is tested with the cheapest thing that is still *real enough* for it:

- **`domain`**: plain unit tests, written first (TDD). No fixture, no fake.
- **`services`**: hand-written in-memory **fakes** of the domain's `Protocol` interfaces (e.g. a
  repository backed by a `dict`). A fake is a small working implementation, not a mock: tests
  check the resulting state ("these stations are now stored"), not the calls made.
- **HTTP adapters**: real Hub'Eau responses, captured once and saved as JSON files under
  `tests/fixtures/`, replayed with [pytest-httpx](https://colin-b.github.io/pytest_httpx/). Its
  `httpx_mock` fixture intercepts every `httpx` request, so a test that tries to reach the
  network fails instead of silently calling the live API.
- **Repository adapters** (phase 2): a real, disposable PostgreSQL in Docker, the same major
  version as the one used by the application, with each test isolated (for instance inside a
  transaction rolled back at the end).

**Pros:** parsing is tested against the JSON the API actually returns; SQL is tested by the
engine that will run it; the core stays fast and needs neither network nor Docker; fakes are
plain Python classes, easy to read and to write test-first. **Cons:** recorded fixtures age: if Hub'Eau changes its
format, tests stay green until the fixtures
are refreshed. Repository tests need Docker running, and CI needs a PostgreSQL service. Fakes are
extra code to maintain, and must stay faithful to the real adapters.

### Option C: end-to-end tests against the live Hub'Eau API

Run the client, and possibly the full ingestion, against the real API.

**Pros:** the only option that notices a change in the live API. **Cons:** breaks the offline
constraint; slow; results change with the data (new measurements every day), so assertions are
vague or flaky; a red build may mean "Hub'Eau is down" rather than "the code is wrong"; it puts
load on a public service at every commit. Unusable as the TDD loop.

## Decision

Option B.

It is the only option that catches the regressions that matter (JSON shape, SQL) while keeping
`task qa` offline and deterministic. It also follows the layers of ADR 0005: the further from the
domain, the more real the test double, and the domain itself needs none.

Rules that follow:

- **Fakes over mocks.** `unittest.mock` is a last resort (e.g. simulating a timeout), never the
  way to stand in for a repository or a client.
- **No network in the default test run.** HTTP fixtures are real responses, trimmed to what a
  test needs, stored under `tests/fixtures/` with a note of the URL they came from and the date
  they were captured.
- **No SQLite stand-in.** Repository tests run against PostgreSQL, the engine used in
  production.
- Tests mirror the source tree (`tests/domain`, `tests/services`, `tests/adapters`,
  `tests/entrypoints`).

## Consequences

- `pytest-httpx` joins the dev dependencies when the first Hub'Eau adapter is written (phase 1).
- Phase 2 must decide how the test database is started: the Compose service also used for
  development, a dedicated Compose profile, or a library such as
  [testcontainers](https://testcontainers-python.readthedocs.io/); and how CI provides it (GitHub Actions service
  container or Compose).
  Worth its own issue.
- Tests needing Docker should be identifiable (a pytest marker or a separate directory), so the
  core suite can still run in seconds without it.
- Fixtures can drift from the live API. A small opt-in check against the real Hub'Eau (a pytest
  marker excluded by default, run by hand or on a schedule, never in `task qa`) could flag it:
  to revisit once the client exists.
- Each fake must behave like its real adapter. If they diverge, the same contract tests can be
  run against both: to consider if it becomes a real problem.
