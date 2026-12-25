# Azure & Databricks SQL Migration Toolkit

<p align="center"><img src="./assets/migration-matrix.svg" alt="SQL Migration Toolkit — Legacy to Cloud Readiness" width="100%" /></p>


[![CI](https://github.com/ShaikTaha1/azure-databricks-migration-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/ShaikTaha1/azure-databricks-migration-toolkit/actions)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Dependencies](https://img.shields.io/badge/Runtime%20Deps-Zero-success?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)

Zero-dependency **legacy SQL migration scanner** for planning migrations from **T-SQL / SQL Server / Oracle** to **Azure Databricks Spark SQL** or **Snowflake**. Scans entire script directories, flags dialect-specific constructs with line numbers and severity weights, computes a **migration readiness score (0–100)**, recommends target-specific rewrites, and exports Markdown + JSON assessment reports.

## How It Works

```mermaid
flowchart LR
    A["Legacy SQL Scripts\n(T-SQL / Oracle)"] --> B["Dialect Rule Engine\n(9 compatibility checks)"]
    B --> C["Target Rewrite Map\n(Databricks Spark SQL / Snowflake)"]
    C --> D["Readiness Score (0–100)\nREADY / MODERATE / HIGH_EFFORT"]
    D --> E["Reports\nmigration_report.md & .json"]
```

## Supported Compatibility Rules

| Rule ID | Severity | Penalty | Databricks Spark SQL Rewrite | Snowflake Rewrite |
| --- | --- | --- | --- | --- |
| `TSQL_ISNULL` | `LOW` | 4 | `COALESCE(a, b)` | `COALESCE(a, b)` / `IFNULL(a, b)` |
| `ORACLE_NVL` | `LOW` | 4 | `COALESCE(a, b)` | `COALESCE(a, b)` (or keep `NVL`) |
| `TSQL_GETDATE` | `LOW` | 4 | `CURRENT_TIMESTAMP()` | `CURRENT_TIMESTAMP()` |
| `TSQL_TOP_N` | `LOW` | 5 | Trailing `LIMIT N` | `LIMIT N` (or keep `TOP N`) |
| `TSQL_CONVERT` | `MEDIUM` | 8 | `CAST(expr AS type)` | `CAST(expr AS type)` / `TRY_CAST` |
| `TSQL_TEMP_TABLE` | `MEDIUM` | 10 | CTEs or `TEMP VIEW`s | CTEs or `CREATE TEMPORARY TABLE` |
| `IDENTITY_COL` | `MEDIUM` | 10 | `GENERATED ALWAYS AS IDENTITY` | `AUTOINCREMENT` / `IDENTITY` |
| `PROCEDURAL_VAR` | `HIGH` | 15 | PySpark / SQL scripting widgets | Snowflake Scripting `DECLARE` / dbt vars |
| `CURSOR_LOOP` | `HIGH` | 25 | Set-based Spark SQL / DataFrame | Set-based SQL / `MERGE` |

## Readiness Tiers

- **`85–100` (`READY`):** Mostly portable ANSI SQL; minor mechanical rewrites.
- **`60–84` (`MODERATE_EFFORT`):** Temp tables, type conversions, or identity DDL need targeted updates.
- **`0–59` (`HIGH_EFFORT`):** Procedural variables or row-by-row cursors require refactoring into set-based pipelines.

## Quick Start

Requires only **Python 3.11+**:

```bash
# Assess legacy scripts for Databricks Spark SQL
python3 -m migration_toolkit.cli assess --sql-dir sample_legacy_sql --target databricks --out artifacts

# Assess the same scripts for Snowflake
python3 -m migration_toolkit.cli assess --sql-dir sample_legacy_sql --target snowflake --out artifacts

# Run automated tests
python3 -m unittest discover -s tests -v
```

## Sample Report Output

Running against `sample_legacy_sql/` with `--target databricks` produces:

```markdown
# SQL Migration Assessment (Databricks)

- **Files scanned:** `1`
- **Readiness score:** **`9/100`** (`HIGH_EFFORT`)
- **Findings:** `9`

| File:Line | Rule | Severity | Recommendation |
| --- | --- | --- | --- |
| `etl_load.sql:1` | `PROCEDURAL_VAR` | **HIGH** | Move procedural variables into PySpark or SQL scripting widgets. |
| `etl_load.sql:2` | `TSQL_TOP_N` | **LOW** | Move TOP N to trailing LIMIT N. |
| `etl_load.sql:4` | `TSQL_ISNULL` | **LOW** | Replace ISNULL(a, b) with COALESCE(a, b). |
| `etl_load.sql:5` | `TSQL_GETDATE` | **LOW** | Use CURRENT_TIMESTAMP(). |
| `etl_load.sql:5` | `TSQL_CONVERT` | **MEDIUM** | Rewrite CONVERT(type, expr) to CAST(expr AS type). |
| `etl_load.sql:6` | `TSQL_TEMP_TABLE` | **MEDIUM** | Convert #temp tables to CTEs or TEMP VIEWs. |
| `etl_load.sql:10` | `IDENTITY_COL` | **MEDIUM** | Use GENERATED ALWAYS AS IDENTITY in Delta Lake. |
| `etl_load.sql:14` | `TSQL_TEMP_TABLE` | **MEDIUM** | Convert #temp tables to CTEs or TEMP VIEWs. |
| `etl_load.sql:14` | `CURSOR_LOOP` | **HIGH** | Refactor row-by-row CURSOR into set-based Spark SQL / DataFrame transforms. |
```

## Repository Structure

```text
azure-databricks-migration-toolkit/
├── .github/workflows/ci.yml      # GitHub Actions CI (tests + CLI smoke check)
├── migration_toolkit/
│   ├── cli.py                    # CLI entrypoint (`assess`)
│   └── scanner.py                # Rule engine, scoring, and report writers
├── sample_legacy_sql/etl_load.sql
├── tests/test_scanner.py
├── LICENSE
└── pyproject.toml
```

## Author & License

MIT License — **Taha Shaik** ([LinkedIn](https://www.linkedin.com/in/shaiktaha) · [GitHub](https://github.com/ShaikTaha1))

## Production Hygiene (`v1.0.0`)

- [`Dockerfile`](Dockerfile) · [`docs/ADR-001.md`](docs/ADR-001.md) · [`SECURITY.md`](SECURITY.md) · [`CONTRIBUTING.md`](CONTRIBUTING.md)
- Python `3.11` / `3.12` / `3.13` GitHub Actions matrix CI
