# aquiflux

[![Quality](https://github.com/JMaxant/aquiflux/actions/workflows/qa.yml/badge.svg?branch=main)](https://github.com/JMaxant/aquiflux/actions/workflows/qa.yml?query=branch%3Amain)

**From rainfall to groundwater: French open data explorer.**

`aquiflux` collects groundwater levels from the [Hub'Eau](https://hubeau.eaufrance.fr) API
(and, later, Météo-France weather data) for a French *département*, stores them, and shows how
aquifers respond to rain.

It is also a learning project: built step by step to learn Python, FastAPI, SQLAlchemy,
PostgreSQL and Elasticsearch. See [`docs/learning/`](docs/learning/) for the journey.

## Status

| Phase | Scope | Status |
|---|---|---|
| 0 | Foundations: uv, Taskfile, tooling, CI, first TDD exercise | 🚧 in progress |
| 1 | CLI: fetch stations and measurements from Hub'Eau | ⏳ |
| 2 | Storage: PostgreSQL, SQLAlchemy, Alembic, incremental ingestion | ⏳ |
| 3 | Read-only API with FastAPI | ⏳ |
| 4 | Dashboard: server-rendered pages, HTMX, ECharts | ⏳ |
| 5 | Météo-France data and rainfall/groundwater analysis | ⏳ |
| 6 | Elasticsearch: station search and geographic queries | ⏳ |

## Quick start

Requirements: [uv](https://docs.astral.sh/uv/getting-started/installation/) and
[Task](https://taskfile.dev). uv downloads the right Python version by itself.
[Docker](https://docs.docker.com/get-docker/) is needed from phase 2, for the database.

```sh
task init   # install dependencies and the Git pre-commit hook
task qa     # run every check: format, lint, types, tests
task fix    # apply lint fixes and formatting
```

`task --list` shows every task. The pre-commit hook ([lefthook](https://lefthook.dev)) runs
`task fmt` and `task lint` and refuses a commit that fails them; it never changes your files.

## Documentation

- [`CONTEXT.md`](CONTEXT.md): the domain and its vocabulary
- [`docs/architecture.md`](docs/architecture.md): how the code is organised
- [`docs/dev-setup.md`](docs/dev-setup.md): setting up a development environment
- [`docs/hubeau-api.md`](docs/hubeau-api.md): the Hub'Eau piezometry API, as we use it
- [`docs/adr/`](docs/adr/): architecture decision records
- [`docs/learning/`](docs/learning/): learning journal, one page per phase

## License

[MIT](LICENSE)
