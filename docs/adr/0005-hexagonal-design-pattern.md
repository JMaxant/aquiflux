# 0005. Use a hexagonal design pattern

- **Status:** accepted
- **Date:** 2026-12-04

## Plain-language summary

Aquiflux tracks groundwater levels using open data published by the French government, and will
later add weather data to study how drought and rainfall affect underground water. Over the life
of the project, where the data comes from, where it is stored and how people consult it will all
change. What the project knows about groundwater (a monitoring station or a measurement for
instance) will not.
Therefore, we keep that knowledge in its own part of the code, apart from the parts that fetch,
store or display data, so that any of those can be replaced or added without touching the rest.
This takes a little more work upfront, but the changes it prepares for are already planned, and
the core can be checked on its own, without a network or a database.

## Context

`aquiflux` grows in phases, and almost every phase changes something at the edge of the
application rather than at its core:

- phase 1 ingests Hub'Eau data, driven from a command-line interface (Typer);
- phase 2 stores it in PostgreSQL, through SQLAlchemy;
- phase 3 exposes it through an HTTP API (FastAPI) and a dashboard;
- phase 5 adds a second source, Météo-France CSV files;
- phase 6 adds Elasticsearch as a second store, for search.

In other words, each outer part of the application will have at least two implementations. The
domain itself (stations, measurements, BSS codes, département codes, see `CONTEXT.md`) is stable,
but thin: there is little business logic beyond validating identifiers and shaping time series.

Constraints:

- This is a learning project. The structure should make visible what belongs to Python itself,
  to SQLAlchemy and to FastAPI, instead of hiding it inside framework conventions.
- Domain and parsing logic are developed test-first (see `AGENTS.md`), they must run without
  a network or a database.
- The project is small and maintained by one person: every layer and every interface has a cost.

## Options considered

### Option A: flat modules

One module per concern (`hubeau.py`, `db.py`, `models.py`, `cli.py`), each calling the others
directly. **Pros:** the least code and the fewest files; easy to find your way at first. **Cons:** the CLI commands end
up holding the logic, so the API of phase 3 has to extract or
duplicate it; the HTTP client and the database are imported wherever they are needed, so testing
anything means mocking `httpx` or running PostgreSQL; nothing stops the coupling from growing.

### Option B: framework-centred structure

Everything organised around FastAPI: routers, dependencies, and SQLAlchemy or Pydantic models
used directly as the domain objects. **Pros:** matches the official documentation and most examples; FastAPI's
dependency injection
comes for free. **Cons:** FastAPI only arrives in phase 3, so phase 1 has no natural home; the domain becomes
ORM or Pydantic classes, tied to both libraries; the CLI would have to import from the web
application. *PHP parallel:* business logic living in Symfony controllers that call the `EntityManager`
directly, with Doctrine entities doubling as the domain model.

### Option C: light hexagonal design pattern (ports and adapters)

Four packages, `domain`, `services`, `adapters` and `entrypoints`, with dependencies pointing
inwards only (see [`docs/architecture.md`](../architecture.md)). The domain declares the
interfaces it needs as `typing.Protocol` classes, adapters implement them, and entry points build
the adapters and hand them to the services. Unlike a PHP `interface`, a `Protocol` is
structural: a class satisfies it by having the right methods, checked by mypy, without declaring
`implements`.

"Light" means no extra layers (no command bus, no separate application layer) and an interface
only where the roadmap plans a second implementation or a test needs a fake.

**Pros:** the CLI and the API call the same services; a new source or store is a new adapter;
the domain and the services are tested with simple in-memory fakes. **Cons:** more files and wiring than the other
options; domain objects and database rows must
be mapped to each other; the temptation to create interfaces "just in case".

## Decision

Option C, a light hexagonal design pattern.

While such a pattern comes with a higher upfront cost, it is mostly paid once, while building the
first version (the phase 1 command-line tool). After that, each addition on the roadmap (a new data
source, a new way to store or display the data) is a new piece plugged into the existing structure,
without rewriting what already works.

Since this is a learning project, the separation also has value of its own. Each layer maps to
one thing to learn (plain Python in `domain`, SQLAlchemy and httpx in `adapters`, Typer and
FastAPI in `entrypoints`), and the domain can be developed test-first without faking a network
or a database.

- `domain` imports nothing from the other layers, nor any framework or I/O library (SQLAlchemy,
  httpx, FastAPI, Typer).
- Interfaces are `typing.Protocol` classes in `domain`, added only when a second implementation
  is planned or a test needs a fake.
- `entrypoints` are the only place where concrete adapters are built and wired.

## Consequences

- Phase 3 adds FastAPI routes next to the CLI commands; the services and the domain do not
  change.
- Phases 5 and 6 are new adapters, behind existing or new interfaces.
- Domain and service tests run without Docker. Adapters get their own integration tests against
  the real services, from phase 2.
- Domain entities and SQLAlchemy models are separate classes, so adapters map one to the other.
  This is the main boilerplate cost, accepted to keep SQLAlchemy out of the domain.
- Wiring is written by hand in `entrypoints`, with no dependency injection container. FastAPI's
  `Depends` may take over part of it in phase 3.
- The dependency rule is enforced by review only. A tool such as
  [import-linter](https://import-linter.readthedocs.io/) could check it in CI: worth a follow-up
  issue once the layers hold real code.
- To revisit if, after phase 3, the services are mostly empty pass-throughs: that would mean the
  domain is too thin to justify the layers.
