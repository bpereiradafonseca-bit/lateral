# Data model

## Layers

```text
Raw        data/raw/*.json
           Full World Bank API responses (source format)

Cleaned    country_metadata
           indicator_observations
           Flattened rows + provenance (still close to ingest)

Analytics  indicator_values
           Analyst-friendly table (use this for queries)
```

Raw stays separate from cleaned and analytics-ready data. Analysts should query **`indicator_values`** and do not need to understand the World Bank JSON shape.

## Analytics-ready table: `indicator_values`

| Column | Meaning |
| --- | --- |
| `country_code` | ISO3 code (e.g. `USA`) |
| `country_name` | Readable country name |
| `indicator_code` | World Bank indicator code |
| `indicator_name` | Readable name from config |
| `year` | Calendar year |
| `value` | Numeric value, or `NULL` if missing |
| `is_missing` | `1` when `value` is `NULL`, else `0` |

- **Grain:** one row per country + indicator + year  
- **Business key:** `(country_code, indicator_code, year)`  
- **Missing data:** never stored as `0`; use `value IS NULL` / `is_missing = 1`

## Cleaned tables (supporting)

### `country_metadata`

- **Grain:** one row per country  
- **Business key:** `iso3`

### `indicator_observations`

- **Grain:** one row per country + indicator + year  
- **Business key:** `(country_iso3, indicator_code, year)`  
- Includes provenance columns (`source_request_url`, `source_raw_path`, etc.)

## Relationships

```text
indicator_values.country_code  →  country_metadata.iso3
indicator_values               ← built from indicator_observations + config names
```

Example:

```sql
SELECT
  v.country_name,
  v.indicator_name,
  v.year,
  v.value
FROM indicator_values AS v
JOIN country_metadata AS c
  ON c.iso3 = v.country_code
WHERE v.country_code = 'USA'
ORDER BY v.indicator_code, v.year;
```

## Extending scope (no code copy)

Edit [`config/pipeline.yaml`](../config/pipeline.yaml) only:

1. **Add a country** — append an ISO3 code under `scope.countries`  
2. **Add an indicator** — add the code and a `name` under `scope.indicators`  
3. **Change years** — update `year_start` / `year_end`

Then re-run the pipeline. The same assets loop over config; you do not copy pipeline code.

## Reporting

SQL views and the interactive HTML report are documented in [`REPORTS.md`](REPORTS.md).
