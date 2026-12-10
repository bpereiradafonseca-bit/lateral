# Reporting outputs

## SQL views (in `data/analytical/worldbank.sqlite`)

| View | Answers |
| --- | --- |
| `v_missing_values` | Country-indicator-year rows that are missing/incomplete (`value` NULL) |
| `v_yoy_change` | Year-over-year `value_change` and `pct_change` |
| `v_latest_by_indicator` | Country comparison for each indicator’s latest available non-null year |
| `v_by_income_group_year` | Avg/min/max and country counts by income group, indicator, and year |

### YoY rules

- `prior_value` comes from the previous year for the same country + indicator (`LAG`)
- `pct_change` is **NULL** when `prior_value` is NULL or `0` (safe handling of missing/zero priors)
- `value_change` is NULL when current or prior value is NULL

## Files

After a pipeline run:

| Path | Description |
| --- | --- |
| `data/reports/indicators_report.html` | Interactive HTML presentation (tabs, charts, filterable detail tables) |
| `data/reports/missing_values.csv` | Sample extract of `v_missing_values` |
| `data/reports/yoy_change.csv` | Sample extract of `v_yoy_change` |
| `data/reports/latest_by_indicator.csv` | Sample extract of `v_latest_by_indicator` |
| `data/reports/by_income_group_year.csv` | Sample extract of `v_by_income_group_year` |

Open the HTML in a browser:

```bash
open data/reports/indicators_report.html
```
