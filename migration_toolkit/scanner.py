"""Scan legacy T-SQL / Oracle scripts for Databricks Spark SQL and Snowflake migration effort."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Rule:
    rule_id: str
    pattern: str
    severity: str  # LOW | MEDIUM | HIGH
    penalty: int
    databricks_hint: str
    snowflake_hint: str


RULES: tuple[Rule, ...] = (
    Rule("TSQL_ISNULL", r"\bISNULL\s*\(", "LOW", 4, "Replace ISNULL(a, b) with COALESCE(a, b).", "Replace ISNULL(a, b) with COALESCE(a, b) or IFNULL(a, b)."),
    Rule("ORACLE_NVL", r"\bNVL\s*\(", "LOW", 4, "Replace NVL(a, b) with COALESCE(a, b).", "NVL is supported, or standardize on COALESCE(a, b)."),
    Rule("TSQL_GETDATE", r"\bGETDATE\s*\(\s*\)", "LOW", 4, "Use CURRENT_TIMESTAMP().", "Use CURRENT_TIMESTAMP()."),
    Rule("TSQL_TOP_N", r"\bSELECT\s+TOP\s+\d+", "LOW", 5, "Move TOP N to trailing LIMIT N.", "Move TOP N to LIMIT N (or keep Snowflake TOP N)."),
    Rule("TSQL_TEMP_TABLE", r"#[A-Za-z_]\w*", "MEDIUM", 10, "Convert #temp tables to CTEs or TEMP VIEWs.", "Convert #temp tables to CTEs or CREATE TEMPORARY TABLE."),
    Rule("TSQL_CONVERT", r"\bCONVERT\s*\(", "MEDIUM", 8, "Rewrite CONVERT(type, expr) to CAST(expr AS type).", "Rewrite CONVERT(type, expr) to CAST(expr AS type) or TRY_CAST."),
    Rule("IDENTITY_COL", r"\bIDENTITY\s*\(\s*\d+\s*,\s*\d+\s*\)", "MEDIUM", 10, "Use GENERATED ALWAYS AS IDENTITY in Delta Lake.", "Use AUTOINCREMENT / IDENTITY in Snowflake."),
    Rule("PROCEDURAL_VAR", r"\bDECLARE\s+@[A-Za-z_]\w*", "HIGH", 15, "Move procedural variables into PySpark or SQL scripting widgets.", "Move variables to Snowflake Scripting DECLARE or dbt vars."),
    Rule("CURSOR_LOOP", r"\bDECLARE\s+\w+\s+CURSOR\b", "HIGH", 25, "Refactor row-by-row CURSOR into set-based Spark SQL / DataFrame transforms.", "Refactor CURSOR into set-based SQL / MERGE operations."),
)


def assess_sql_directory(sql_dir: Path, target: str = "databricks") -> dict[str, Any]:
    target = target.lower()
    if target not in {"databricks", "snowflake"}:
        raise ValueError("target must be 'databricks' or 'snowflake'")

    findings: list[dict[str, Any]] = []
    files_scanned = 0
    for path in sorted(sql_dir.rglob("*.sql")):
        files_scanned += 1
        lines = path.read_text(encoding="utf-8").splitlines()
        for line_no, line in enumerate(lines, start=1):
            stripped = line.strip()
            if stripped.startswith("--"):
                continue
            for rule in RULES:
                if re.search(rule.pattern, line, re.IGNORECASE):
                    findings.append(
                        {
                            "file": path.name,
                            "line": line_no,
                            "rule_id": rule.rule_id,
                            "severity": rule.severity,
                            "penalty": rule.penalty,
                            "snippet": stripped[:120],
                            "recommendation": rule.databricks_hint if target == "databricks" else rule.snowflake_hint,
                        }
                    )

    total_penalty = sum(f["penalty"] for f in findings)
    score = max(0, 100 - total_penalty)
    tier = "READY" if score >= 85 else ("MODERATE_EFFORT" if score >= 60 else "HIGH_EFFORT")
    return {
        "target_platform": target,
        "files_scanned": files_scanned,
        "readiness_score": score,
        "complexity_tier": tier,
        "finding_count": len(findings),
        "findings": findings,
    }


def write_migration_report(result: dict[str, Any], out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    j = out_dir / "migration_report.json"
    m = out_dir / "migration_report.md"
    j.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    lines = [
        f"# SQL Migration Assessment ({result['target_platform'].title()})",
        "",
        f"- **Files scanned:** `{result['files_scanned']}`",
        f"- **Readiness score:** **`{result['readiness_score']}/100`** (`{result['complexity_tier']}`)",
        f"- **Findings:** `{result['finding_count']}`",
        "",
        "| File:Line | Rule | Severity | Recommendation |",
        "| --- | --- | --- | --- |",
    ]
    for f in result["findings"]:
        lines.append(f"| `{f['file']}:{f['line']}` | `{f['rule_id']}` | **{f['severity']}** | {f['recommendation']} |")
    m.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return j, m
