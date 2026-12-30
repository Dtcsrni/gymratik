import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts import validate_repository
from scripts.validate_repository import android_baseline_errors, validate_requirement_traceability


class RequirementTraceabilityTests(unittest.TestCase):
    def test_android_baseline_text_hash_ignores_windows_checkout_line_endings(self):
        with TemporaryDirectory() as directory:
            lf_path = Path(directory) / "source-lf.js"
            crlf_path = Path(directory) / "source-crlf.js"
            lf_path.write_bytes(b"const ready = true;\nconsole.log(ready);\n")
            crlf_path.write_bytes(b"const ready = true;\r\nconsole.log(ready);\r\n")

            expected = validate_repository.canonical_text_sha256(lf_path)
            self.assertEqual(validate_repository.canonical_text_sha256(crlf_path), expected)

    def test_android_baseline_rejects_changed_pwa_source(self):
        baseline = {
            "schemaVersion": 1,
            "referenceCommit": "a" * 40,
            "pwaVersion": "0.10.1",
            "sourceSha256": {"index.html": "0" * 64},
        }
        errors = android_baseline_errors(baseline, {"index.html": "1" * 64}, "0.10.1")
        self.assertEqual(
            errors,
            ["Deriva de referencia PWA en index.html: revisar baseline antes de migrar"],
        )

    def test_android_baseline_accepts_exact_frozen_product_hash(self):
        baseline = {
            "schemaVersion": 1,
            "referenceCommit": "a" * 40,
            "pwaVersion": "0.10.1",
            "sourceSha256": {"index.html": "0" * 64},
        }
        self.assertEqual(
            android_baseline_errors(baseline, {"index.html": "0" * 64}, "0.10.1"), []
        )

    def test_repository_validation_ignores_generated_tmp_checkouts(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "docs").mkdir()
            (root / "tmp" / "vendor").mkdir(parents=True)
            (root / "docs" / "guide.md").write_text("# Repository guide\n", encoding="utf-8")
            (root / "tmp" / "vendor" / "README.md").write_text("[broken](missing.md)\n", encoding="utf-8")
            (root / "tmp" / "vendor" / "broken.json").write_text("{", encoding="utf-8")

            with patch.object(validate_repository, "ROOT", root):
                link_errors = []
                json_errors = []
                validate_repository.validate_markdown_links(link_errors)
                validate_repository.validate_json(json_errors)

            self.assertEqual(link_errors, [])
            self.assertEqual(json_errors, [])

    def test_valid_requirement_matrix_has_no_errors(self):
        srs = "- **FUN-PRO-001 · P0:** requirement\n- **NFR-REL-001 · P0:** requirement"
        matrix = """| Requisito | Riesgo | Diseño/ADR | Prueba prevista | Estado |
|---|---|---|---|---|
| FUN-PRO-001 | RISK-001 | SDD-001 | TST-PRO-001 | Planned |
| NFR-REL-001 | RISK-001 | SDD-001 | TST-REL-001 | Planned |
"""
        errors = []
        validate_requirement_traceability(errors, srs, matrix)
        self.assertEqual(errors, [])

    def test_missing_and_duplicate_matrix_rows_are_rejected(self):
        srs = "- **FUN-PRO-001 · P0:** requirement\n- **FUN-PRO-002 · P1:** requirement"
        matrix = """| Requisito | Riesgo | Diseño/ADR | Prueba prevista | Estado |
|---|---|---|---|---|
| FUN-PRO-001 | RISK-001 | SDD-001 | TST-PRO-001 | Partial |
| FUN-PRO-001 | RISK-001 | SDD-001 | TST-PRO-001 | Planned |
"""
        errors = []
        validate_requirement_traceability(errors, srs, matrix)
        self.assertIn("Requisito duplicado en TRACEABILITY.md: FUN-PRO-001 (2 filas)", errors)
        self.assertIn("Requisito SRS sin fila en TRACEABILITY.md: FUN-PRO-002", errors)

    def test_duplicate_srs_requirement_is_rejected(self):
        srs = "- **FUN-PRO-001 · P0:** first\n- **FUN-PRO-001 · P0:** duplicate"
        matrix = "| FUN-PRO-001 | RISK-001 | SDD-001 | TST-PRO-001 | Planned |"
        errors = []
        validate_requirement_traceability(errors, srs, matrix)
        self.assertIn("Requisito SRS definido 2 veces: FUN-PRO-001", errors)


if __name__ == "__main__":
    unittest.main()
