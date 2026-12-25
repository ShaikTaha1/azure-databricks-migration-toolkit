"""CLI for SQL migration assessment."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .scanner import assess_sql_directory, write_migration_report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sql-migrate-assess", description="Assess legacy SQL for Databricks or Snowflake migration.")
    sub = parser.add_subparsers(dest="command", required=True)
    cmd = sub.add_parser("assess", help="Scan SQL scripts and generate readiness report.")
    cmd.add_argument("--sql-dir", type=Path, required=True)
    cmd.add_argument("--target", choices=["databricks", "snowflake"], default="databricks")
    cmd.add_argument("--out", type=Path, default=Path("artifacts"))
    args = parser.parse_args(argv)

    result = assess_sql_directory(args.sql_dir, target=args.target)
    j, m = write_migration_report(result, args.out)
    print(json.dumps({"target": result["target_platform"], "readiness_score": result["readiness_score"], "tier": result["complexity_tier"], "findings": result["finding_count"], "markdown": str(m), "json": str(j)}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
