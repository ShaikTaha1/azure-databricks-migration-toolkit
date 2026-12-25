import unittest
from pathlib import Path

from migration_toolkit.scanner import assess_sql_directory

SAMPLE = Path(__file__).resolve().parent.parent / "sample_legacy_sql"


class TestMigrationScanner(unittest.TestCase):
    def test_detects_legacy_tsql_patterns_for_databricks(self) -> None:
        res = assess_sql_directory(SAMPLE, target="databricks")
        self.assertEqual(res["files_scanned"], 1)
        rules = {f["rule_id"] for f in res["findings"]}
        self.assertTrue({"TSQL_ISNULL", "TSQL_GETDATE", "TSQL_TOP_N", "TSQL_TEMP_TABLE", "TSQL_CONVERT", "IDENTITY_COL", "PROCEDURAL_VAR", "CURSOR_LOOP"}.issubset(rules))
        self.assertEqual(res["complexity_tier"], "HIGH_EFFORT")

    def test_supports_snowflake_target_hints(self) -> None:
        res = assess_sql_directory(SAMPLE, target="snowflake")
        self.assertEqual(res["target_platform"], "snowflake")
        self.assertTrue(any("AUTOINCREMENT" in f["recommendation"] for f in res["findings"]))


if __name__ == "__main__":
    unittest.main()
