"""Reporting views, CSV export, and interactive HTML generation."""

from __future__ import annotations

import csv
import html
import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

VIEW_DEFINITIONS: Sequence[Tuple[str, str]] = (
    (
        "v_missing_values",
        """
        CREATE VIEW v_missing_values AS
        SELECT
            country_code,
            country_name,
            indicator_code,
            indicator_name,
            year,
            value,
            is_missing
        FROM indicator_values
        WHERE value IS NULL OR is_missing = 1
        ORDER BY country_code, indicator_code, year
        """,
    ),
    (
        "v_yoy_change",
        """
        CREATE VIEW v_yoy_change AS
        WITH ordered AS (
            SELECT
                country_code,
                country_name,
                indicator_code,
                indicator_name,
                year,
                value,
                LAG(value) OVER (
                    PARTITION BY country_code, indicator_code
                    ORDER BY year
                ) AS prior_value
            FROM indicator_values
        )
        SELECT
            country_code,
            country_name,
            indicator_code,
            indicator_name,
            year,
            value,
            prior_value,
            CASE
                WHEN value IS NULL OR prior_value IS NULL THEN NULL
                ELSE value - prior_value
            END AS value_change,
            CASE
                WHEN value IS NULL OR prior_value IS NULL OR prior_value = 0 THEN NULL
                ELSE (value - prior_value) * 1.0 / prior_value
            END AS pct_change
        FROM ordered
        ORDER BY country_code, indicator_code, year
        """,
    ),
    (
        "v_latest_by_indicator",
        """
        CREATE VIEW v_latest_by_indicator AS
        WITH latest AS (
            SELECT
                indicator_code,
                MAX(year) AS latest_year
            FROM indicator_values
            WHERE value IS NOT NULL
            GROUP BY indicator_code
        )
        SELECT
            v.country_code,
            v.country_name,
            v.indicator_code,
            v.indicator_name,
            v.year AS latest_year,
            v.value
        FROM indicator_values AS v
        INNER JOIN latest AS l
            ON v.indicator_code = l.indicator_code
           AND v.year = l.latest_year
        WHERE v.value IS NOT NULL
        ORDER BY v.indicator_code, v.value DESC
        """,
    ),
    (
        "v_by_income_group_year",
        """
        CREATE VIEW v_by_income_group_year AS
        SELECT
            COALESCE(c.income_level, 'Unknown') AS income_level,
            v.indicator_code,
            v.indicator_name,
            v.year,
            AVG(v.value) AS avg_value,
            MIN(v.value) AS min_value,
            MAX(v.value) AS max_value,
            COUNT(*) AS n_countries
        FROM indicator_values AS v
        LEFT JOIN country_metadata AS c
            ON c.iso3 = v.country_code
        WHERE v.value IS NOT NULL
        GROUP BY
            COALESCE(c.income_level, 'Unknown'),
            v.indicator_code,
            v.indicator_name,
            v.year
        ORDER BY v.year, income_level, v.indicator_code
        """,
    ),
)

REPORT_SPECS: Sequence[Dict[str, str]] = (
    {
        "view": "v_missing_values",
        "csv": "missing_values.csv",
        "title": "Missing / incomplete combinations",
        "question": "Which country-indicator-year combinations are missing or incomplete?",
    },
    {
        "view": "v_yoy_change",
        "csv": "yoy_change.csv",
        "title": "Year-over-year change",
        "question": "What is the year-over-year change for each available indicator?",
    },
    {
        "view": "v_latest_by_indicator",
        "csv": "latest_by_indicator.csv",
        "title": "Latest available year comparison",
        "question": "How do the selected countries compare for the latest available year of each indicator?",
    },
    {
        "view": "v_by_income_group_year",
        "csv": "by_income_group_year.csv",
        "title": "Indicators by income group and year",
        "question": "How do the indicators compare across income groups, by year?",
    },
)


def create_reporting_views(conn: sqlite3.Connection) -> List[str]:
    created: List[str] = []
    for name, ddl in VIEW_DEFINITIONS:
        conn.execute(f"DROP VIEW IF EXISTS {name}")
        conn.execute(ddl)
        created.append(name)
    conn.commit()
    return created


def fetch_all(conn: sqlite3.Connection, view_name: str) -> Tuple[List[str], List[Dict[str, Any]]]:
    cur = conn.execute(f"SELECT * FROM {view_name}")
    columns = [desc[0] for desc in cur.description]
    rows = [dict(zip(columns, row)) for row in cur.fetchall()]
    return columns, rows


def write_csv(path: Path, columns: Sequence[str], rows: Sequence[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(columns))
        writer.writeheader()
        for row in rows:
            writer.writerow({col: row.get(col) for col in columns})


def _fmt(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.6g}"
    return str(value)


def _table_html(section_id: str, columns: Sequence[str], rows: Sequence[Dict[str, Any]]) -> str:
    head = "".join(f"<th>{html.escape(col)}</th>" for col in columns)
    body_parts: List[str] = []
    for row in rows:
        cells = "".join(
            f"<td>{html.escape(_fmt(row.get(col)))}</td>" for col in columns
        )
        body_parts.append(f"<tr>{cells}</tr>")
    body = "\n".join(body_parts) if body_parts else "<tr><td colspan='99'>No rows</td></tr>"
    return f"""
    <div class="table-wrap">
      <input class="filter" data-target="{html.escape(section_id)}" placeholder="Filter table..." />
      <table id="{html.escape(section_id)}" class="data-table">
        <thead><tr>{head}</tr></thead>
        <tbody>
          {body}
        </tbody>
      </table>
    </div>
    """


def _metric_cards(spec: Dict[str, str], rows: Sequence[Dict[str, Any]]) -> str:
    cards = [f'<div class="metric"><div class="label">Rows</div><div class="value">{len(rows)}</div></div>']
    view = spec["view"]
    if view == "v_missing_values":
        countries = {r.get("country_code") for r in rows}
        cards.append(
            f'<div class="metric"><div class="label">Countries affected</div>'
            f'<div class="value">{len(countries)}</div></div>'
        )
    elif view == "v_yoy_change":
        with_pct = sum(1 for r in rows if r.get("pct_change") is not None)
        cards.append(
            f'<div class="metric"><div class="label">Rows with pct_change</div>'
            f'<div class="value">{with_pct}</div></div>'
        )
    elif view == "v_latest_by_indicator":
        indicators = {r.get("indicator_code") for r in rows}
        cards.append(
            f'<div class="metric"><div class="label">Indicators</div>'
            f'<div class="value">{len(indicators)}</div></div>'
        )
    elif view == "v_by_income_group_year":
        groups = {r.get("income_level") for r in rows}
        cards.append(
            f'<div class="metric"><div class="label">Income groups</div>'
            f'<div class="value">{len(groups)}</div></div>'
        )
    return '<div class="metrics">' + "".join(cards) + "</div>"


def _chart_payload(spec: Dict[str, str], rows: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    view = spec["view"]
    if view == "v_latest_by_indicator" and rows:
        # One chart per first indicator group for interactivity
        first_indicator = rows[0].get("indicator_code")
        subset = [r for r in rows if r.get("indicator_code") == first_indicator][:12]
        return {
            "type": "bar",
            "title": f"Latest values: {first_indicator}",
            "labels": [r.get("country_code") for r in subset],
            "values": [r.get("value") for r in subset],
        }
    if view == "v_by_income_group_year" and rows:
        # Average of first indicator across years for first income group series
        indicators = sorted({r.get("indicator_code") for r in rows})
        indicator = indicators[0] if indicators else None
        subset = [r for r in rows if r.get("indicator_code") == indicator]
        labels = [f"{r.get('income_level')} {r.get('year')}" for r in subset[:20]]
        values = [r.get("avg_value") for r in subset[:20]]
        return {
            "type": "bar",
            "title": f"Avg by income group/year: {indicator}",
            "labels": labels,
            "values": values,
        }
    if view == "v_yoy_change" and rows:
        subset = [r for r in rows if r.get("pct_change") is not None][:20]
        return {
            "type": "bar",
            "title": "Sample YoY pct_change",
            "labels": [
                f"{r.get('country_code')} {r.get('indicator_code')} {r.get('year')}"
                for r in subset
            ],
            "values": [r.get("pct_change") for r in subset],
        }
    if view == "v_missing_values":
        by_indicator: Dict[str, int] = {}
        for row in rows:
            code = str(row.get("indicator_code") or "unknown")
            by_indicator[code] = by_indicator.get(code, 0) + 1
        labels = list(by_indicator.keys())
        values = [by_indicator[k] for k in labels]
        return {
            "type": "bar",
            "title": "Missing rows by indicator",
            "labels": labels,
            "values": values,
        }
    return {"type": "bar", "title": "No chart data", "labels": [], "values": []}


def build_html_report(
    sections: Sequence[Dict[str, Any]],
    output_path: Path,
) -> Path:
    nav = "".join(
        f'<button class="tab" data-tab="sec-{i}">{html.escape(s["title"])}</button>'
        for i, s in enumerate(sections)
    )
    bodies: List[str] = []
    charts_js: List[str] = []
    for i, section in enumerate(sections):
        section_id = f"table-{i}"
        chart_id = f"chart-{i}"
        chart = section["chart"]
        table = _table_html(section_id, section["columns"], section["rows"])
        metrics = _metric_cards(section["spec"], section["rows"])
        active = "active" if i == 0 else ""
        bodies.append(
            f"""
            <section class="panel {active}" id="sec-{i}">
              <h2>{html.escape(section['title'])}</h2>
              <p class="question">{html.escape(section['question'])}</p>
              {metrics}
              <canvas id="{chart_id}" height="120"></canvas>
              <h3>Metric details</h3>
              {table}
            </section>
            """
        )
        charts_js.append(
            f"""
            (() => {{
              const ctx = document.getElementById('{chart_id}');
              const payload = {json.dumps(chart)};
              if (!ctx || !payload.labels.length) return;
              new Chart(ctx, {{
                type: payload.type,
                data: {{
                  labels: payload.labels,
                  datasets: [{{
                    label: payload.title,
                    data: payload.values,
                    backgroundColor: 'rgba(37, 99, 235, 0.55)'
                  }}]
                }},
                options: {{
                  responsive: true,
                  plugins: {{ legend: {{ display: false }}, title: {{ display: true, text: payload.title }} }},
                  scales: {{ y: {{ beginAtZero: false }} }}
                }}
              }});
            }})();
            """
        )

    document = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>World Bank Indicators Report</title>
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
  <style>
    :root {{
      --bg: #f4f7fb;
      --card: #ffffff;
      --ink: #0f172a;
      --muted: #64748b;
      --accent: #2563eb;
      --line: #e2e8f0;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Segoe UI", system-ui, sans-serif;
      color: var(--ink);
      background: linear-gradient(180deg, #eef4ff 0%, var(--bg) 40%, #f8fafc 100%);
    }}
    header {{
      padding: 2rem 1.5rem 1rem;
      max-width: 1100px;
      margin: 0 auto;
    }}
    h1 {{ margin: 0 0 0.4rem; font-size: 1.8rem; }}
    .subtitle {{ color: var(--muted); margin: 0; }}
    .tabs {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.5rem;
      max-width: 1100px;
      margin: 0 auto 1rem;
      padding: 0 1.5rem;
    }}
    .tab {{
      border: 1px solid var(--line);
      background: var(--card);
      color: var(--ink);
      border-radius: 999px;
      padding: 0.45rem 0.9rem;
      cursor: pointer;
    }}
    .tab.active {{
      background: var(--accent);
      border-color: var(--accent);
      color: white;
    }}
    main {{
      max-width: 1100px;
      margin: 0 auto 2rem;
      padding: 0 1.5rem;
    }}
    .panel {{
      display: none;
      background: var(--card);
      border: 1px solid var(--line);
      border-radius: 16px;
      padding: 1.25rem;
      box-shadow: 0 10px 30px rgba(15, 23, 42, 0.04);
    }}
    .panel.active {{ display: block; }}
    .question {{ color: var(--muted); }}
    .metrics {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
      gap: 0.75rem;
      margin: 1rem 0 1.25rem;
    }}
    .metric {{
      background: #f8fbff;
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 0.8rem;
    }}
    .metric .label {{ color: var(--muted); font-size: 0.85rem; }}
    .metric .value {{ font-size: 1.4rem; font-weight: 700; margin-top: 0.2rem; }}
    .filter {{
      width: 100%;
      margin: 0.75rem 0;
      padding: 0.55rem 0.75rem;
      border: 1px solid var(--line);
      border-radius: 8px;
    }}
    .table-wrap {{ overflow-x: auto; }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.92rem;
    }}
    th, td {{
      border-bottom: 1px solid var(--line);
      padding: 0.55rem 0.45rem;
      text-align: left;
      white-space: nowrap;
    }}
    th {{ background: #f8fafc; position: sticky; top: 0; }}
    canvas {{ margin: 0.5rem 0 1rem; max-height: 280px; }}
  </style>
</head>
<body>
  <header>
    <h1>World Bank Indicators Report</h1>
    <p class="subtitle">Interactive presentation of reporting views with metric details. Generated locally from SQLite views.</p>
  </header>
  <div class="tabs">{nav}</div>
  <main>
    {''.join(bodies)}
  </main>
  <script>
    document.querySelectorAll('.tab').forEach((btn) => {{
      btn.addEventListener('click', () => {{
        document.querySelectorAll('.tab').forEach((b) => b.classList.remove('active'));
        document.querySelectorAll('.panel').forEach((p) => p.classList.remove('active'));
        btn.classList.add('active');
        document.getElementById(btn.dataset.tab).classList.add('active');
      }});
    }});
    document.querySelector('.tab')?.classList.add('active');

    document.querySelectorAll('.filter').forEach((input) => {{
      input.addEventListener('input', () => {{
        const q = input.value.toLowerCase();
        const table = document.getElementById(input.dataset.target);
        table.querySelectorAll('tbody tr').forEach((tr) => {{
          tr.style.display = tr.innerText.toLowerCase().includes(q) ? '' : 'none';
        }});
      }});
    }});

    {''.join(charts_js)}
  </script>
</body>
</html>
"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(document, encoding="utf-8")
    return output_path


def generate_reports(conn: sqlite3.Connection, reports_dir: Path) -> Dict[str, Any]:
    create_reporting_views(conn)
    reports_dir.mkdir(parents=True, exist_ok=True)

    sections: List[Dict[str, Any]] = []
    csv_paths: List[str] = []
    view_counts: Dict[str, int] = {}

    for spec in REPORT_SPECS:
        columns, rows = fetch_all(conn, spec["view"])
        csv_path = reports_dir / spec["csv"]
        write_csv(csv_path, columns, rows)
        csv_paths.append(str(csv_path))
        view_counts[spec["view"]] = len(rows)
        sections.append(
            {
                "spec": spec,
                "title": spec["title"],
                "question": spec["question"],
                "columns": columns,
                "rows": rows,
                "chart": _chart_payload(spec, rows),
            }
        )

    html_path = build_html_report(sections, reports_dir / "indicators_report.html")
    return {
        "views": [name for name, _ in VIEW_DEFINITIONS],
        "view_counts": view_counts,
        "csv_paths": csv_paths,
        "html_path": str(html_path),
    }
