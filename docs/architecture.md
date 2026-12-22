# Architecture

`aquiflux` uses a light **hexagonal design pattern** (also called "ports and adapters"): business
concepts live in the middle and know nothing about HTTP, databases or the CLI. Outer layers
plug into them. The decision is recorded in
[ADR 0005](adr/0005-hexagonal-design-pattern.md).

## Layers

```
src/aquiflux/
  domain/        Entities (Station, Measurement), value objects (BssId, DepartmentCode),
                 repository interfaces (typing.Protocol). Pure Python, no I/O.
  services/      Use cases: ingest a département, get a station time series…
                 Orchestrate domain objects through the interfaces.
  adapters/      Implementations of the interfaces: Hub'Eau HTTP client, SQLAlchemy
                 repositories, later Météo-France files and Elasticsearch.
  entrypoints/   How the outside world calls the use cases: Typer CLI, then FastAPI.
```

## Dependency rule

Dependencies only point inwards.

```mermaid
flowchart LR
    E[entrypoints<br/>CLI, FastAPI] --> S[services<br/>use cases]
    A[adapters<br/>Hub'Eau, SQLAlchemy, ES] --> D
    S --> D[domain<br/>entities, value objects, interfaces]
    E -. wires .-> A
```

- `domain` imports nothing from the project's other layers, nor any framework or I/O library.
- `services` depend on `domain` only. They receive adapters through the domain interfaces
  (dependency injection), never by importing them.
- `entrypoints` build the concrete adapters and pass them to the services.

*PHP parallel:* this is the same idea as keeping your Symfony entities free of Doctrine calls
and coding services against interfaces.

## Entities, value objects and models

The same concept, a station for example, appears in several shapes. Each shape belongs to one
layer and changes for its own reason.

| Kind | Example | Layer | Defined by | Changes when |
|---|---|---|---|---|
| **Entity** | `Station` | `domain` | Its identity (`BssId`): it stays the same station when its attributes change | Our understanding of the domain changes |
| **Value object** | `BssId`, `DepartmentCode` | `domain` | Its value: two equal values are interchangeable, and it is immutable | A domain rule changes |
| **Transport model** (DTO) | `HubeauStation` | `adapters` | The shape of an external payload: field names, sentinels, raw types | The external API changes |
| **Persistence model** | phase 2 | `adapters` | The shape of a table | The database schema changes |

Adapters translate their models into domain entities, so that neither Hub'Eau's field names nor
the database schema leak into the domain.

*PHP parallel:* in Symfony, "entity" usually means a Doctrine entity, a class mapped to a table.
Here the word has its Domain-Driven Design meaning (Eric Evans, 2003): an object with an
identity, independent of any storage. A Doctrine entity mapped through XML, with no ORM
attributes, comes close to it; `HubeauStation` plays the role of a Serializer input DTO.

## Data flow (target)

```mermaid
flowchart LR
    H[Hub'Eau API] --> C[Hub'Eau client] --> I[ingest use case] --> P[(PostgreSQL)]
    M[Météo-France CSV] -.phase 5.-> I
    P --> Q[query use cases] --> API[FastAPI + HTMX dashboard]
    P -.phase 6.-> ES[(Elasticsearch)] --> API
```
