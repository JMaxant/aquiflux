# Hub'Eau piezometry API

Base URL: `https://hubeau.eaufrance.fr/api/v1/niveaux_nappes/`, no key, version `1.4.3` at the
time of writing. Facts below come from the [documentation](https://hubeau.eaufrance.fr/page/api-piezometrie),
its [Swagger spec](https://hubeau.eaufrance.fr/api/v1/niveaux_nappes/api-docs), and calls made
in December 2026. Recorded responses live in `tests/fixtures/hubeau/`. Domain vocabulary is in
[`CONTEXT.md`](../CONTEXT.md); this page maps the API onto it.

## Endpoints

| Endpoint | Gives | Time step | Depth |
|---|---|---|---|
| `/stations` | Monitoring stations, filterable by `code_departement` | – | – |
| `/chroniques` | The **long historical series** from the national ADES database, updated daily | One value per day (the **daily maximum**) | Whole station history (since 1993 for some stations in 35) |
| `/chroniques_tr` | **Recent raw data** from telemetered stations only (~1,400 in France) | One value per hour | Rolling window, about 3 months (observed: 2 Sept → 6 Dec 2026) |

`/chroniques` is the source for recharge analysis. `/chroniques_tr` only matters for "what is
happening right now", and only for some stations: in 35, `02465X0061/F` has it, while
`02087X0003/F15` does not.

## Useful parameters

- `/stations`: `code_departement` (comma-separated, max 100), `code_bss`, `bss_id`,
  `nb_mesures_piezo_min` (skip stations without data), `date_recherche` (stations active on a
  date), `format=json|geojson` (`json` is the default: the client does not send it).
- `/chroniques` and `/chroniques_tr`: `code_bss` or `bss_id` (comma-separated, max 200),
  `date_debut_mesure` / `date_fin_mesure` (`yyyy-MM-dd`), `sort=asc|desc` on the measurement
  date. **The default order is ascending** (oldest first); the client still sends `sort=asc`,
  so the order it relies on is stated in the request.
- Every endpoint: `page`, `size`, and `fields` to trim the payload. `pretty` only indents
  the JSON: the client must not send it.
- A URL is limited to 2,083 characters.

## BSS identifiers

A station is a well (*ouvrage*) of the *Banque du Sous-Sol* (BSS), run by the BRGM, but most
wells are not stations. The BSS registers every underground work (boreholes, dug wells,
springs, geotechnical surveys): 851,552 rows in the 2016 correspondence table. Hub'Eau only
knows the wells monitored for groundwater level in ADES: 23,415 stations (December 2026). In
Rennes (`35238`), for instance, the table lists about 2,160 wells and `/stations?code_commune=35238`
returns none. A valid `bss_id` with no Hub'Eau station is therefore normal, not an error.

Every well carries two identifiers, and every Hub'Eau endpoint returns and filters on both.
Sources: the BRGM notes [*Le nouveau code BSS*](https://www.siges.fr/sites/default/files/documents/2025-02/Le%20nouveau%20code%20BSS-novembre%202016.pdf)
and its [correspondence table description](https://www.siges.fr/sites/default/files/documents/2025-02/BSS-%20Table%20de%20correspondance-anciencode-nouvel%20identifiant-15112016.pdf)
(November 2016), the [SIGES news item](https://www.siges.fr/fr/actualite/nouveau-code-bss-depuis-15-novembre-2016)
(which links the old→new CSV table), and [ADES](https://ades.eaufrance.fr/Actualites/14).

- **`bss_id`, the reference since 15 November 2016.** Always 10 characters: `BSS`, 3 digits,
  4 uppercase letters (`BSS001TTQQ`). It is meant to be stable, unique and **non-meaningful**:
  the BRGM replaced the old code because it was none of those. Every existing well was
  re-coded.
- **`code_bss`, the old national code, kept for compatibility.** Shape `index/designation`:
  - Old wells: a 10-character index (5 digits, 1 letter, 4 digits, e.g. `07004X0046`) whose
    digits encode the geological map sheet (1/50,000) and its eighth. The meaning of the letter
    is not documented in the sources above. The designation is free text: `F1`, `SC1`, `S2`,
    `PZ`, `D6-20`, `FOR-D`…
  - Wells created since November 2016: the `bss_id` followed by `/X` (`BSS004JCEA/X`). The `X`
    is added automatically so that systems keyed on `code_bss` keep working.
- Observed in December 2026, on 732 stations across 01, 2A, 33, 75 and 974: every station has
  a `bss_id` matching `BSS\d{3}[A-Z]{4}`. `/chroniques` gives the same result filtered by
  `bss_id` or by `code_bss`, and returns both fields.

## Pagination

- A response is an envelope: `count` (total matches), `first`, `prev`, `next`, `last` (full
  URLs, `null` when absent), `api_version`, and `data` (the records).
- HTTP **206** means more pages remain; **200** means the response holds everything.
- Default `size` is 5,000; the maximum is 20,000. The Swagger spec claims a default of 20:
  wrong in practice, so always send `size` explicitly.
- **Depth limit: `page × size` may not exceed 20,000 records.** Past it, the API answers 400.
  A station series beyond 20,000 values must be split by date range
  (`date_debut_mesure` / `date_fin_mesure`), not paged further.
- The client follows `next` until it is `null`, and keeps the `data` of the last page.
  It never computes page numbers from `count`.

## Errors

- httpx does not raise on 4xx/5xx by itself: the client calls `raise_for_status()`.
- Any `httpx.HTTPError` (error status or transport failure, such as a timeout) is re-raised as
  `HubeauError`, with the httpx error as its `__cause__`. Its message names the failing URL,
  which a transport error alone does not.
- A malformed payload still surfaces as a Pydantic `ValidationError`: not wrapped yet (#30).

## Fields we keep

Everything not listed is dropped at the adapter boundary (URNs, producer, continuity, `geometry`
which duplicates `x`/`y`, water-body codes…).

| Endpoint | Hub'Eau field | Glossary name | Notes |
|---|---|---|---|
| `/stations` | `code_bss` | `bss_code` | Old national code, `index/designation`. See [BSS identifiers](#bss-identifiers). |
| | `bss_id` | `bss_id` | National identifier since 2016 (`BSS000TPNY`). See [BSS identifiers](#bss-identifiers). |
| | `code_departement` | `department_code` | |
| | `code_commune_insee`, `nom_commune` | `municipality_code`, `municipality_name` | |
| | `x`, `y` | `longitude`, `latitude` | WGS84 degrees. |
| | `altitude_station` | `ground_elevation` | A **string**; `"-999.0"` means unknown. |
| | `date_debut_mesure`, `date_fin_mesure` | `first_measured_on`, `last_measured_on` | `null` when the station has no data. |
| | `nb_mesures_piezo` | `measurement_count` | `0` for stations without data. |
| | `codes_bdlisa` | `aquifer_codes` | BDLISA entities: which aquifer the station taps. |
| `/chroniques` | `code_bss` | `bss_code` | |
| | `bss_id` | `bss_id` | Also the query parameter the client filters on (ADR 0007). |
| | `date_mesure` | `measured_on` | A date (`2026-12-03`). `timestamp_mesure` is redundant and dropped. |
| | `niveau_nappe_eau` | `groundwater_level` | |
| | `profondeur_nappe` | `depth_to_water` | |
| | `statut` | `validation_status` | See [Status and quality values](#status-and-quality-values). |
| | `qualification` | `quality` | See [Status and quality values](#status-and-quality-values). |
| `/chroniques_tr` | `code_bss` | `bss_code` | |
| | `date_mesure` | `measured_at` | An ISO datetime in UTC (`2026-12-06T08:00:00Z`). |
| | `niveau_eau_ngf` | `groundwater_level` | Same concept as `niveau_nappe_eau`, different name. |
| | `profondeur_nappe` | `depth_to_water` | |

## Status and quality values

The labels match two closed lists published by the Sandre, the French reference for water data.
"Seen" means found in a sample of about 60,000 `/chroniques` records (01, 33, 35, 75, 974,
December 2026).

| Hub'Eau field | Sandre list | Values |
|---|---|---|
| `statut` | [446](https://api.sandre.eaufrance.fr/referentiels/v1/nsa/446.json) | *Donnée brute*, *Donnée contrôlée niveau 1*, *Donnée contrôlée niveau 2*, *Donnée interprétée* (all seen). The Sandre adds "(données contrôlées)" to level 1 and "(données validées)" to level 2; Hub'Eau does not. |
| `qualification` | [414](https://api.sandre.eaufrance.fr/referentiels/v1/nsa/414.json) | *Correcte*, *Incertaine*, *Non qualifié* (seen); *Incorrecte*, *Qualification non definissable* (not seen, so their exact Hub'Eau spelling is unconfirmed). |

These lists give no definition of the values.

## Quirks and open questions (for #11 to #13)

- **Stations without data.** 13 of the first 20 stations in 35 have `nb_mesures_piezo: 0` and
  `null` dates; others stopped long ago (`03514X0081/PZ`, last value in 2012). Filter at the
  source (`nb_mesures_piezo_min=1`) or keep them and decide in the domain?
- **`ground_elevation` sentinel.** Done in #11: the adapter parses `"-999.0"` to `None`, so the
  domain never sees a fake altitude.
- **Missing aquifer codes.** In the 35 fixture, `codes_bdlisa` is `null` for 9 stations out of
  20 and never `[]`. The adapter keeps both as received (`None` and `[]`); whether the domain
  tells "unknown" from "none" is decided in #14.
- **One concept, two shapes.** `/chroniques` gives a daily maximum on a date; `/chroniques_tr`
  gives an hourly value at a datetime. #14 models only the daily one; whether real-time values
  share its type is decided in #35, which also adds the `bss_id` missing from
  `HubeauRealtimeMeasurement` (the API returns it).
- **Late data.** `count` for `02465X0061/F` grew from 7,855 to 7,858 in a day, while the last
  date did not move: values can arrive or be corrected after the fact. An incremental import
  that resumes "from the last known date" would miss them.
- **Data status changes.** A value starts as *Donnée brute* and may later become *contrôlée*,
  possibly with a different level. Re-import a recent window on each run?
- **Long series.** `03884X0021/TF1PR` has 10,657 values, under the 20,000 limit today. Split
  by date range from the start, or only when `count` exceeds it?
