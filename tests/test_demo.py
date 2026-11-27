from __future__ import annotations

import io
import unittest
import zipfile

from app.audit_report import build_masked_audit_payload, render_audit_html
from app.comparator import run_config_comparison
from app.config import Settings
from app.fbdi import generate_fbdi_package, mask_pii
from app.main import compare_configs, export_audit, health, preview_fbdi, run_migration
from app.migrator import MigrationEngine


class DemoSuiteTests(unittest.TestCase):
    def test_1520_table_migration_and_reconciliation(self) -> None:
        settings = Settings(total_tables=1520, max_workers=8)
        engine = MigrationEngine(settings)

        initial = engine.run_migration(reconcile_drifts=False)
        self.assertEqual(initial["total_tables"], 1520)
        self.assertEqual(initial["status_counts"]["VALIDATED"], 1517)
        self.assertEqual(len(initial["issues"]), 3)
        self.assertGreater(initial["row_delta"], 0)

        reconciled = engine.run_migration(reconcile_drifts=True)
        self.assertEqual(reconciled["total_tables"], 1520)
        self.assertEqual(reconciled["status_counts"]["VALIDATED"], 1520)
        self.assertEqual(reconciled["pass_rate_pct"], 100.0)
        self.assertEqual(reconciled["row_delta"], 0)
        self.assertEqual(reconciled["amount_delta"], 0.0)

    def test_config_comparison_detects_drift_and_remediates(self) -> None:
        before = run_config_comparison(apply_remediation=False)
        self.assertEqual(before["total_configs"], 10)
        self.assertEqual(before["counts"]["DRIFT"], 2)
        self.assertEqual(before["counts"]["MISSING"], 1)

        after = run_config_comparison(apply_remediation=True)
        self.assertEqual(after["parity_pct"], 100.0)
        self.assertEqual(after["counts"]["DRIFT"], 0)
        self.assertEqual(after["counts"]["MISSING"], 0)

    def test_fbdi_package_zip_and_quarantine(self) -> None:
        pkg = generate_fbdi_package()
        self.assertEqual(pkg["fbdi_ready_count"], 2)
        self.assertEqual(pkg["quarantined_count"], 1)

        with zipfile.ZipFile(io.BytesIO(pkg["zip_bytes"]), "r") as zf:
            names = set(zf.namelist())
            self.assertEqual(names, {"ApInvoicesInterface.csv", "ApInvoiceLinesInterface.csv"})
            header_csv = zf.read("ApInvoicesInterface.csv").decode("utf-8")
            self.assertIn("TOR-2026-00412", header_csv)
            self.assertNotIn("123456789RT0001", header_csv)

    def test_pii_masking_and_audit_report(self) -> None:
        self.assertEqual(mask_pii("123456789RT0001"), "***********0001")
        engine = MigrationEngine(Settings(total_tables=1520, max_workers=8))
        mig = engine.run_migration(reconcile_drifts=True)
        cfg = run_config_comparison(apply_remediation=True)
        fbdi = generate_fbdi_package()
        payload = build_masked_audit_payload("Canadian Client", mig, cfg, fbdi)
        self.assertFalse(payload["security_attestation"]["vendor_prod_access"])
        html_doc = render_audit_html(payload)
        self.assertIn("VENDOR PROD ACCESS: FALSE", html_doc)
        self.assertNotIn("123456789RT0001", html_doc)

    def test_api_handlers(self) -> None:
        h = health()
        self.assertEqual(h["status"], "ok")
        self.assertFalse(h["vendor_prod_access"])
        self.assertEqual(h["total_catalog_tables"], 1520)

        mig = run_migration(reconcile=True, workers=8)
        self.assertEqual(mig["pass_rate_pct"], 100.0)

        cfg = compare_configs(remediate=True)
        self.assertEqual(cfg["parity_pct"], 100.0)

        fbdi = preview_fbdi()
        self.assertEqual(fbdi["fbdi_ready_count"], 2)

        resp = export_audit(format="html", reconcile=True)
        self.assertEqual(resp.status_code, 200)


if __name__ == "__main__":
    unittest.main()
