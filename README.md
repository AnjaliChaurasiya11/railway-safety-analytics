# Railway Safety Intelligence
**National incident trend reporting · Data reconciliation · Decision-support analytics**

A portfolio case study for data, BI, reporting and operations analytics. It replaces a one-off exploratory notebook with a repeatable, auditable reporting workflow that a safety or planning analyst could hand over to another analyst.

> **Public demo:** The checked-in dashboard and Power BI snapshot use deliberately fictional years and counts. They are not Indian Railways statistics. The supplied historical project data and its derived outputs are kept outside this repository.

## What this solves

A safety reporting team needs consistent fiscal-year totals, a view of broad reported cause categories, and a record of discrepancies before management uses the numbers. The original project mixed aggregate and enriched data at different grains. This redesign prevents that error: a fact row represents **one national fiscal year × one broad cause category**, not a train accident or a zone-level incident. The count is an additive measure.

**Open the demo:** [Interactive dashboard](demo/dashboard.html) (download and open in a browser, no server or network required). Filter by year and cause, examine YoY movement, explore contributions, and download the filtered results. Use the data-quality page to see source lineage; benchmark reconciliation is available in source mode.

## Highlights
- Python/Pandas ingestion with multiline-workbook normalization and reference-PDF reconciliation.
- Explicit primary keys, count checks, complete dimensional coverage, missing-cell recovery with recorded provenance, and rejection of conflicting or unsupported records.
- SQL fact/dimension model, JOINs, CTEs, subqueries, window functions, five reusable reporting views and query examples.
- Reproducible snapshots for SQLite and PostgreSQL; CSV outputs for reporting and Power BI.
- Editable three-page Power BI Project (PBIP): four imported tables, three relationships, eleven DAX measures and fifteen visual definitions.
- Local regression tests and a GitHub Actions workflow (including PostgreSQL) ready to run in the destination repository.

## Architecture

```mermaid
flowchart LR
  A[Workbook + PDF] --> B[Normalize and reconcile]
  X[Fictional demo generator] --> B
  B --> C[Validate grain and coverage]
  C --> D[Fact and dimension tables]
  D --> E[SQL reporting views]
  E --> F[Interactive offline dashboard]
  D --> G[CSV data extracts]
  G --> H[Power BI model / DAX]
  C --> I[Audit and source lineage]
```

## Run it

Python 3.11+ recommended. From this folder:

```bash
python -m venv .venv
# Activate: Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m rail_safety.cli --mode demo --out build/demo
python -m unittest discover -s tests -v
node tests/dashboard_smoke.cjs build/demo/dashboard.html
```

Open `build/demo/dashboard.html`. Review `audit.json`, the tables in `powerbi_data/` and the five reports in `reports/`.

### PostgreSQL (optional)

The default build requires no database server. For PostgreSQL, install `requirements-postgres.txt`, set `RAIL_DB_PASSWORD`, start `docker compose up -d`, and set `RAIL_POSTGRES_DSN` to the appropriate connection string (see `compose.yaml`). Run the same CLI with `--postgres`. It replaces the model tables in a dedicated `rail_safety` schema; use a dedicated development database, not production. In your SQL client, set `search_path` to `rail_safety` and run `sql/analyst_queries.sql`. PostgreSQL execution is included in the workflow; the local test environment exercised SQLite rather than a live PostgreSQL service.

### Power BI (Windows)

Open `demo/PowerBI/RailwaySafety.pbip` in a compatible current Power BI Desktop, refresh the embedded synthetic snapshot and validate the three pages. The source-controlled PBIP includes the semantic model and visual definitions, not a verified PBIX binary. No Desktop runtime was available for this delivery; confirm rendering and measures on Windows before describing the report as validated.

For a new snapshot:

```bash
python powerbi/build_pbip.py --data build/demo/powerbi_data --out build/demo/PowerBI --mode demo
python powerbi/validate_pbip.py --project build/demo/PowerBI --data build/demo/powerbi_data
```

See [Power BI handoff](powerbi/README.md) for table relationships, a refreshable Power Query recipe, DAX definitions, theme and acceptance checks.

### Original source (private only)

With authorized source files locally, run:

```bash
python -m rail_safety.cli --mode source --workbook "path/to/aggregate.xlsx" --pdf "path/to/reference.pdf" --enriched "path/to/enriched.xlsx" --legacy "path/to/legacy.csv" --out build/private_actual
python powerbi/build_pbip.py --data build/private_actual/powerbi_data --out build/private_actual/PowerBI --mode private
```

The enriched and legacy paths are optional audit inputs; they are never used to create the reporting fact. The source workbook/PDF parser targets the supplied table format. Keep the private build, database, model cache, extracts and source notes outside version control. Do not publish the source-mode data without permission.

## Business decisions supported

| Question | KPI / analysis | Decision use |
|---|---|---|
| How have reported counts moved? | Annual count, previous year, YoY absolute and percent change | Identify years to investigate |
| Which reported categories dominate? | Reported incidents, share and cumulative share | Prioritize evidence review, not blame assignment |
| Which categories contribute to the latest change? | Latest minus previous count by category | Determine where to seek additional operational records |
| Are the inputs trustworthy enough to brief stakeholders? | Completeness, source lineage, publicly published benchmark comparison | Resolve differences before external reporting |

Counts cannot establish accident risk, severity, causal effects or regional allocation without independently verified event/zone records and exposure data (e.g. train-km). A change in reported counts is not necessarily a change in underlying safety. No prediction or unsupported risk score is included.

## Documentation and repository layout

- [Data contract and KPI dictionary](docs/data_dictionary.md)
- [Analysis methodology and reporting controls](docs/analysis_methodology.md)
- [GitHub publishing checklist](docs/publish.md)
- `rail_safety/`: ingestion, validation, database load, CLI and dashboard
- `sql/`: schema, reporting views and analyst SQL queries
- `powerbi/`: PBIP generator and verifier, Power Query, DAX, theme
- `demo/`: safely shareable synthetic outputs and editable Power BI model
- `tests/`: Python and dashboard interaction regression checks

## Attribution

Original team project: [ShrutiVerma3008/Train_accident](https://github.com/ShrutiVerma3008/Train_accident). The submitted report credits Alok Kumar, Anjali Chaurasiya, Anurag Jaiswal, Rajyavardhan S. Shekhawat and Shruti Verma; faculty advisor Vipul Kumar Mishra. This separate analytics redesign is prepared for Anjali Chaurasiya's portfolio, not a claim of sole authorship of the original project or ownership of the original data. Obtain team/mentor permission before distributing original or derived historical data. No license is asserted for the upstream materials.
