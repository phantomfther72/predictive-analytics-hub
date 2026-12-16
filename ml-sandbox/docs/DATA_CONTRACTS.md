# PULSE QUANT Data Contracts

**Contract version:** 1.0.0  
**Status:** Initial specification

## 1. Contract principles

- Raw source files are immutable and stored locally or in an approved private store.
- A manifest describes a dataset; an observation describes one value and its availability.
- The period a value describes is not necessarily the time the value became knowable.
- Every transformed panel records parent dataset versions and transformation code/configuration.
- Missingness, revisions, unit changes, and source changes are explicit states—not values to silently repair.
- Contract examples are illustrative and must not be mistaken for research observations.

## 2. Dataset manifest

Required identity and semantics:
- `schema_version`, `dataset_id`, `version`, `domain`, `geography`, `target_name`
- `source.name`, `source.url` (nullable only while under review), `source.licence_status`
- `frequency`, `timezone`, `unit`, `date_column`, `value_column`
- `availability_policy`, `extraction.retrieved_at`, `integrity.raw_sha256`
- `transformations`, `quality_status`

The manifest must also record optional release calendar, revision/vintage policy, currency, market session, and notes.

## 3. Observation record

Each record represents one scalar observation:

| Field | Type | Meaning |
|---|---|---|
| dataset_id | string | Registered dataset identity |
| dataset_version | string | Exact manifest version |
| observation_time | timestamp | Time/period the value describes |
| available_at | timestamp | Earliest safe feature availability |
| published_at | timestamp/null | Source publication time, if known |
| retrieved_at | timestamp | Retrieval time |
| value | number/null | Numeric observation; null requires explicit missing status |
| unit | string | Unit of measure |
| revision_id | string/null | Source vintage or revision identity |
| source_url | string | Source evidence |
| quality_status | enum | accepted, review_required, rejected, missing |

For market bars, `available_at` is the bar-close/receipt time, not the bar's opening timestamp. For macro series, it is the actual release time. If release time is unknown, the observation is not eligible for a feature that would require precise intraday availability; use a conservative documented lag instead.

## 4. Point-in-time join rule

For forecast origin `t0`, an observation may be used only when:

```
observation.available_at <= t0
```

For revised series, select the latest vintage that was available at `t0`, not the latest value currently stored. A period label such as 2026-01 is not proof that a January value was available during January.

Cross-frequency alignment uses an explicit as-of join, retaining:
- source observation timestamp,
- source availability timestamp,
- age of the feature at forecast origin,
- missing/stale status,
- transformation and lag.

Never forward-fill without a documented feature-specific rule and a maximum staleness threshold. Do not interpolate official macro releases.

## 5. Experiment record

Every run records:
- immutable experiment ID and schema version;
- hypothesis, research track, target, unit, forecast horizon;
- dataset IDs, manifest versions, and raw hashes;
- feature definitions and availability policy;
- model family, parameters, random seed if applicable;
- validation protocol, cut points, and test windows;
- code commit, package versions, runtime/hardware profile;
- baseline and candidate metrics, per-fold metrics, and prediction artifact path;
- quality warnings, limitations, and decision status.

A metric without the target unit, horizon, test window, and baseline context is not sufficient evidence.

## 6. Forecast record

Each prediction records:
- forecast ID, target ID, instrument/geography, unit;
- forecast origin, target timestamp, horizon;
- model ID/version and experiment ID;
- training-data cutoff and feature-data cutoff;
- point prediction and optional quantiles/intervals/probabilities;
- generation timestamp, status, and limitations.

Forecasts remain research-only until an independent approval process exists. No database adapter is enabled by these contracts.

## 7. Data quality states

- `accepted`: passes structural checks and provenance requirements for the intended experiment.
- `review_required`: structurally usable but source, licence, units, availability, revisions, or gaps require review.
- `rejected`: invalid or unsuitable; excluded from modelling.
- `missing`: an expected observation is absent; retained in quality reporting.

An unknown source URL/licence may be recorded only with `quality_status: review_required`; an accepted dataset requires a source URL and `verified_permitted` licence status. A structural pass does not prove scientific validity.

## 8. Proxy and unit policy

- A proxy must have `is_proxy: true`, a documented proxy target, and a reason.
- USD/ZAR must never be labelled NAD/USD. It may be used as a regional proxy with explicit caveats.
- CPI should normally be an index or rate-derived measure, not currency by default.
- Repo rate should be represented in percentage points or percent according to the source definition, not NAD.
- Every transformation between levels, percentage points, percentages, returns, log returns, and index points must be explicit.

## 9. Illustrative observation

```json
{
  "dataset_id": "us_10y_real_yield_daily",
  "dataset_version": "1.0.0",
  "observation_time": "2026-12-15T00:00:00Z",
  "available_at": "2026-12-15T20:00:00Z",
  "published_at": "2026-12-15T20:00:00Z",
  "retrieved_at": "2026-12-16T06:00:00Z",
  "value": 1.85,
  "unit": "percent",
  "revision_id": "initial",
  "source_url": "https://example.org/source",
  "quality_status": "review_required"
}
```

The values and URL above are placeholders only; they are not source data.
