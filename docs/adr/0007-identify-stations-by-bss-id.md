# 0007. Identify stations by their `bss_id`, not their old BSS code

- **Status:** accepted
- **Date:** 2026-12-11

## Plain-language summary

Every groundwater station in France is registered in a national database of wells, which gives
it a reference number. It has two: an old one, built from map coordinates and a free label, and
a new one, introduced in 2016, that is a plain serial number and never changes. We decided that
`aquiflux` identifies a station by the new number. It is simpler to check, it cannot change
over time, and it is the one the national database now treats as the reference. The old number
is still kept and shown, because people know it and many documents use it, but the application
never relies on it.

## Context

A station is a well (*ouvrage*) of the *Banque du Sous-Sol* (BSS), run by the BRGM. Hub'Eau
returns, and filters on, two identifiers for it (details and sources in
[`docs/hubeau-api.md`](../hubeau-api.md#bss-identifiers)):

- **`code_bss`**, the old national code, `index/designation`: a 10-character index that encodes
  the geological map sheet and its eighth (`07004X0046`), then a free-text designation (`F1`,
  `D6-20`, `FOR-D`…). Wells created since November 2016 get their `bss_id` followed by `/X`
  instead (`BSS004JCEA/X`).
- **`bss_id`**, the national identifier since 15 November 2016: `BSS`, 3 digits, 4 uppercase
  letters (`BSS001TTQQ`). The BRGM introduced it because the old code was neither stable, nor
  unique, nor free of meaning, and re-coded every existing well. The old code is kept for
  compatibility only.

The domain needs one value object to identify a station (issue #13): the measurements client
takes it, and later phases will use it as a key in PostgreSQL and Elasticsearch. Checked in
December 2026 on 732 stations across 01, 2A, 33, 75 and 974: every station has a `bss_id`
matching the format above, and `/chroniques` returns the same series whichever identifier
filters it.

*PHP parallel:* the classic choice between a surrogate key (an opaque `id`) and a natural key
(an `ISBN`, an email address) for a Doctrine entity.

## Options considered

### Option A: `BssId`, the new identifier

The domain identifies a station by a `BssId` value object. `code_bss` stays an attribute of
`Station`, mapped and displayed but never validated nor used as a key.

**Pros:** one fixed format, so validation is short and exact; stable over time, so safe as a
database key; carries no meaning, so no code is tempted to parse it; follows the BRGM's own
reference. **Cons:** the codes people know, and most published documents, use the old format:
a user of the CLI must look up the `bss_id` first.

### Option B: `BssCode`, the old code

Keep `code_bss` as the identifier, as issue #13 first planned.

**Pros:** the code people recognise; the one used so far in our docs and fixtures.
**Cons:** two grammars to validate (old index, and `bss_id` + `/X`) plus a free-text designation
with `-` and `_`; the BRGM states it is not guaranteed stable; it builds the application on a
format kept only for compatibility.

### Option C: accept both

A value object, or a parsing function, that takes either format and resolves it to one
identifier.

**Pros:** the friendliest for a CLI user. **Cons:** resolving an old code to a `bss_id` needs
the API or the BRGM correspondence table, so the domain could no longer validate on its own;
two formats to test everywhere an identifier is read.

## Decision

Option A.

The identifier is what every other layer keys on, so it must be stable and simple to validate;
`bss_id` is both, and it is the BRGM's reference. The cost for users is real but belongs to the
entry point, not to the domain.

## Consequences

- `CONTEXT.md` defines `bss_id` as the station identifier and `bss_code` as the old code, for
  display only. `docs/architecture.md` lists `BssId` among the value objects.
- Issue #13 builds a `BssId` value object; its tests reject an old-format `code_bss`.
- Our docs and test fixtures still name stations by their old code (`02465X0061/F`). That is
  fine for display, but new examples should use the `bss_id`.
- If CLI users find the `bss_id` hard to get, an entry point can look it up from an old code
  (Hub'Eau `/stations?code_bss=…`), without changing the domain. To revisit when the CLI exists.
