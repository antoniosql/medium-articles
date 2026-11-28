# Apache Ossie on Databricks: metric views are datasets, not semantic models

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Databricks](https://img.shields.io/badge/Databricks-Unity%20Catalog%20metric%20views-FF3621.svg)](https://docs.databricks.com/aws/en/metric-views/)
[![Apache Ossie](https://img.shields.io/badge/Apache%20Ossie-0.3.0.dev0-6E4C9E.svg)](https://github.com/apache/ossie)

Companion code for the Medium article **[Apache Ossie Meets Databricks Metric Views: What Survives the Trip](https://medium.com/@antoniosql/apache-ossie-meets-databricks-metric-views-what-survives-the-trip-1def936e9aa7)**.
<!-- TODO: before publishing, run `bash scripts/convert.sh && ossie-dbx deploy --converter-output build` against a workspace and record the date and runtime here -->

> FraSoHome, a fictional home-furnishing retailer, has three correct "net sales" figures in the same table.
> This repository writes the official one once in Apache Ossie, sends it to Databricks two ways, and checks
> that the metric view returns the same number as plain SQL.

## What this repository demonstrates

```text
                        ┌──────────────────────────────────────────────┐
                        │ ossie/frasohome_sales.ossie.yaml (0.3.0.dev0)│
                        │ datasets · relationships · metrics (SQL+DAX) │
                        └───────────────┬──────────────────────────────┘
          Path A: Ossie first           │                  Path B: Databricks native
          scripts/convert.sh            │                  metric_views/sales_mv.yaml
          (apache/ossie-converters)     ▼
  build/metric_views/movimientos.yaml  ─┐       joins + window measures + agent metadata
  build/metric_views/productos.yaml     ├─►  Unity Catalog metric views  ◄─┘
  build/metric_views/tiendas.yaml      ─┘       (MEASURE(net_sales))
  + ossie-dbx relationships  ──► ALTER VIEW ... MANY TO ONE RELATIONSHIP (Beta)
```

| Ossie object | What it becomes on Databricks |
| --- | --- |
| Dataset | One metric view (`source` unchanged) |
| Field | Dimension |
| Dataset-scoped metric with SQL | Measure |
| Metric with DAX only | Nothing: no SQL expression, no measure |
| Model-scoped metric | Stays in the Ossie file |
| Relationship | Stays in the Ossie file; `ossie-dbx relationships` writes the UC relationship (Beta) |

The mapping follows the README and source of the reference converter at
[apache/ossie-converters@62a61ba](https://github.com/apache/ossie-converters/tree/62a61ba/databricks).
`ossie-dbx portability` prints the same table for your own model, and `scripts/convert.sh` runs the real
converter for the authoritative answer.

## Quick start

### 1. Install

```bash
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

### 2. Everything that needs no Databricks

```bash
python -m pytest -q          # 18 tests: figures, Ossie schema, portability, SQL generation
ossie-dbx figures            # the three net sales figures quoted in the article
ossie-dbx portability        # what each Ossie object becomes in Databricks and in Fabric
ossie-dbx relationships      # Ossie relationships as UC metric view relationships
ossie-dbx deploy --dry-run   # every statement the deployment would run
```

```text
1. Gross sales (sale lines)    : 1,791,175.72
2. Net sales (gross - returns) : 1,654,433.28   <- the official definition
3. Sum of signed amount        : 1,640,580.02
   Sale lines with a negative amount: 66
```

### 3. Run the Ossie reference converter (Path A, still offline)

Needs `git` and [uv](https://docs.astral.sh/uv/).

```bash
bash scripts/convert.sh          # Windows: scripts\convert.ps1
```

It clones `apache/ossie-converters` into `.vendor/` (pinned to the commit the article was written against,
override with `OSSIE_CONVERTERS_REF`) and writes `build/metric_views/*.yaml` plus the rewritten model.
Read its warnings: the DAX-only metric should be reported with `NO_SQL_EXPRESSION`.

### 4. Deploy to Databricks

Requirements:

- A Unity Catalog workspace and a **SQL warehouse** (metric view YAML 1.1 needs Databricks Runtime 17.3+;
  relationships between metric views are **Beta** and need a SQL warehouse or Runtime 19+).
- `CREATE SCHEMA` on the catalog (or an existing schema with `CREATE TABLE` and `CREATE VOLUME`).
- Databricks auth the SDK can read: `databricks auth login`, or `DATABRICKS_HOST` + `DATABRICKS_TOKEN`.

```bash
export DATABRICKS_WAREHOUSE_ID=<warehouse-id>
export DATABRICKS_CATALOG=main                 # default: main
export DATABRICKS_SCHEMA=frasohome_semantics   # default: frasohome_semantics

ossie-dbx deploy                                # Path B only: tables + sales_mv + checks
ossie-dbx deploy --converter-output build       # Path A as well: converter views + relationships
```

The deployment uploads the CSVs to a volume, builds `fact_movimientos`, `dim_productos` and `dim_tiendas`
(cleaning the dataset's intentional errors in SQL), creates the metric views and then compares them with
plain SQL. Expected output (the figures are the ones `ossie-dbx figures` computes offline):

```text
PASS  gross_sales     plain SQL   1,791,175.72   metric view   1,791,175.72
PASS  returns_amount  plain SQL     136,742.44   metric view     136,742.44
PASS  net_sales       plain SQL   1,654,433.28   metric view   1,654,433.28
INFO  signed_amount   plain SQL   1,640,580.02   (not net sales)
```

followed by net sales by channel and the 2025 year-over-year series from the window measures.

### 5. Clean up

```bash
ossie-dbx teardown     # DROP SCHEMA ... CASCADE
rm -rf build .vendor     # converter output and the cloned converters
```

## Repository layout

```text
.
├── ossie/frasohome_sales.ossie.yaml   # the model, written once (Ossie 0.3.0.dev0)
├── metric_views/sales_mv.yaml         # the Databricks-native metric view (YAML 1.1)
├── sql/01_tables.sql                  # tables from the CSVs, with the data fixes
├── sql/02_checks.sql                  # plain SQL vs MEASURE(), by channel, YoY
├── scripts/convert.sh | convert.ps1   # runs apache/ossie-converters (databricks)
├── src/ossie_dbx/                     # CLI: figures, portability, relationships, deploy
├── vendor/ossie-schema-0.3.0.dev0.json
├── data/                              # FraSoHome CSVs (see data/README.md)
└── tests/
```

## Notes and limits

- **Two spec versions.** The converters validate against Ossie `0.3.0.dev0`; Fabric semantic views publish
  only `0.2.0.dev0`. The same file cannot feed both today, and a test in this repo proves the first half.
- **Metrics have no `label`** in Ossie `0.3.0.dev0` (fields do). Display names for measures live in the
  native metric view.
- **The converter does not connect to a workspace** and writes metric view YAML `1.1` only. Its per-dataset
  views for `productos` and `tiendas` have dimensions and no measures.
- **Relationships between metric views are Beta.** Databricks stores them as metadata and does not enforce
  them; Genie and BI tools read them to choose joins.
- `vendor/ossie-schema-0.3.0.dev0.json` is copied from [apache/ossie](https://github.com/apache/ossie)
  (Apache License 2.0) so the schema tests run offline.

## License

MIT for this repository's code. FraSoHome data is synthetic.
