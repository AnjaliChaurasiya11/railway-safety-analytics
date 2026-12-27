# Railway Safety Intelligence
**National incident trend reporting · Data reconciliation · Decision-support analytics**

[![Analytics quality gates](https://github.com/AnjaliChaurasiya11/railway-safety-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/AnjaliChaurasiya11/railway-safety-analytics/actions/workflows/ci.yml)

A portfolio case study for data, BI, reporting and operations analytics. It transforms a one-off exploratory notebook into a reproducible analysis of supplied national consequential train accident counts for 2000–01 through 2021–22.

**[Live historical dashboard](https://railway-safety-intelligence-anjali.springybunting16.chatgpt.site)** · [Historical dashboard source](docs/index.html) · [Power BI project](historical/PowerBI/RailwaySafety.pbip) · [Data dictionary](docs/data_dictionary.md) · [Source audit](historical/audit.json)

## Executive findings

| 3,186 | 22 | 8 | 176 |
|:---:|:---:|:---:|:---:|
| Summed reported counts | Fiscal years | Broad cause categories | Year × cause records |

- Reported counts in the supplied table moved from 473 in 2000–01 to 35 in 2021–22; the last fiscal year increased by 13 compared with 2020–21 (+59.1%). No exposure-adjusted rate or causal claim is made.
- “Failure of railway staff” accounts for 1,980 of the supplied reported counts (62.15%). These are broad reported classifications, not independently verified causes or individual findings of responsibility.
- The workbook and its PDF copy agree on 174 cells, with two missing workbook cells recovered from the PDF. Seven annual totals were checked against the Indian Railways Year Book 2023–24: four agree and three differ. The dashboard preserves these differences rather than silently replacing values.

> Counts are taken from the authorized supplied historical tables, not independently certified official statistics. The unit of analysis is a national fiscal-year × broad-cause aggregate, not a row for each accident. For missing exposure, severity and incident-level details, see the limitations below.

## Dashboard preview

The interactive historical dashboard has year/cause filters, an annual trend with a trailing three-year mean, signed YoY bars, Pareto contribution analysis, a year-by-cause count/share heatmap with cell drill-through, signed change drivers, benchmark variance checks, and filtered CSV export. The photographic railway context is AI-generated illustration only, not evidence from the source records. The screenshots below are captured in Chromium from the actual HTML dashboard by the repository workflow, **not Power BI screenshots**.

![National safety overview](docs/screenshots/overview.png)

<details>
<summary>Cause contribution analysis and data quality</summary>

![Cause contribution analysis](docs/screenshots/causes.png)

![Data quality and source reconciliation](docs/screenshots/quality.png)

</details>

## What this solves

A safety reporting team needs consistent fiscal-year totals, a view of broad reported cause categories, and a record of discrepancies before management uses the numbers. The original project combined national counts and enriched records at different grains. This redesign prevents that error: the additive fact is the national fiscal year × broad cause.

## Architecture

```mermaid
flowchart LR
  A[National workbook + PDF] --> B[Normalize and reconcile]
  B --> C[Validate grain and coverage]
  C --> D[Fact and dimension tables]
  D --> E[SQL reporting views]
  E --> F[Interactive dashboard]
  D --> G[CSV data extracts]
  G --> H[Power BI model / DAX]
  C --> I[Audit and source lineage]
```

- **Python/Pandas:** normalize multiline workbook cells, recover verified PDF entries, reject conflicts and incomplete keys.
- **SQL/PostgreSQL:** star-schema-style model, five reporting views, joins, CTEs, window functions and controlled denominators.
- **Power BI:** editable PBIP with four tables, three relationships, 11 DAX measures and 15 visual definitions.
- **Quality gates:** Python tests, real PostgreSQL load, snapshot reconciliation, DOM and browser interaction tests.

## Reproduce the project

Python 3.11+ recommended. From the repository root:

```bash
python -m venv .venv
# Activate: Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m rail_safety.cli --mode source --workbook source_data/national_consequential_accidents.xlsx --pdf source_data/national_consequential_accidents.pdf --out build/historical --public-source
python -m unittest discover -s tests -v
node tests/dashboard_smoke.cjs build/historical/dashboard.html
```

Open `build/historical/dashboard.html` in a browser. Review `audit.json`, `powerbi_data/` and `reports/`. The reproducible public release contains the two authorized aggregate source files. The optional enriched workbook and legacy mixed-grain export are excluded from the reporting model and repository.

### PostgreSQL

Install `requirements-postgres.txt`, set `RAIL_DB_PASSWORD`, start `docker compose up -d`, and set `RAIL_POSTGRES_DSN` to your connection string. Run the historical CLI command above with `--postgres`. It replaces the model tables in a dedicated `rail_safety` schema; use a development database, not production. Set `search_path` to `rail_safety` and run `sql/analyst_queries.sql`. The GitHub Actions workflow also exercises the live database.

### Power BI Desktop (Windows)

Open [historical/PowerBI/RailwaySafety.pbip](historical/PowerBI/RailwaySafety.pbip) in a compatible current Power BI Desktop, refresh the embedded snapshot, and inspect the three report pages. The PBIP includes the semantic model and visual definitions, not a verified PBIX binary. Structural checks verify columns, relationships, visual bindings and exact embedded CSV snapshots; the Desktop refresh/render requires Windows and manual confirmation.

```bash
python powerbi/build_pbip.py --data build/historical/powerbi_data --out build/historical/PowerBI --mode historical
python powerbi/validate_pbip.py --project build/historical/PowerBI --data build/historical/powerbi_data
```

Compare a full-period total of 3,186, latest count 35, fact cells 176, and two recovered cells against the audited source. See [Power BI handoff](powerbi/README.md) for the Power Query import, DAX and acceptance checklist.

### Synthetic regression example

`python -m rail_safety.cli --mode demo --out build/demo` creates a fictional dataset suitable for testing. Files in `demo/` are intentionally synthetic and never evidence about actual railways.

## Business questions and decisions

| Question | KPI / analysis | Decision use |
|---|---|---|
| How did reported counts move? | Annual count, previous FY, YoY change | Identify periods for investigation |
| Which categories dominate? | Reported count, cause share, cumulative share | Prioritize evidence review |
| What contributed to the latest change? | Latest-minus-previous counts by category | Identify where to request further records |
| Are inputs reliable enough to brief stakeholders? | Completeness, lineage, benchmark comparison | Resolve differences before external safety reporting |

Counts cannot establish accident risk, severity, causal effects or regional allocation without independently verified event/zone records and exposure (train-km). Changes in counts do not necessarily establish changes in underlying safety. No prediction or unsupported risk score is included.

## Repository layout

| Directory | Purpose |
|---|---|
| `source_data/` | Authorized national aggregate workbook and reference PDF |
| `historical/` | Reconciled historical dataset, SQL outputs, audit, dashboard and PBIP |
| `rail_safety/` | Ingestion, validation, warehouse and dashboard generator |
| `sql/` | Database schema, reporting views and analyst queries |
| `powerbi/` | Power BI project generator, DAX, Power Query and verifier |
| `docs/` | Dashboard web entry point, browser screenshots, data dictionary and methodology |
| `demo/` | Explicitly fictional sample for regression tests |
| `tests/` | Data/SQL and browser regression tests |

## Attribution and sources

Original team project: [ShrutiVerma3008/Train_accident](https://github.com/ShrutiVerma3008/Train_accident). The submitted report credits Alok Kumar, Anjali Chaurasiya, Anurag Jaiswal, Rajyavardhan S. Shekhawat and Shruti Verma; faculty advisor Vipul Kumar Mishra. This separate analytics redesign is for Anjali Chaurasiya's portfolio, not a claim of sole authorship of the original project.

The national aggregate inputs are included with the portfolio owner's permission. Their source hashes are recorded in [audit.json](historical/audit.json). Reference check: [Indian Railways Year Book 2023–24, page 52](https://rb.indianrailways.gov.in/public/ourOrganization/public/pdf/IR%20Year%20Book%202023-24-English_f937bf20_1762054799339.pdf#page=54). No license is asserted over upstream materials; see [source notes](source_data/README.md).
