from __future__ import annotations

import html
from datetime import datetime, timezone
from typing import Any


def build_masked_audit_payload(
    client_name: str,
    migration_summary: dict[str, Any],
    config_report: dict[str, Any],
    fbdi_report: dict[str, Any],
) -> dict[str, Any]:
    """Create a vendor-safe, zero-PII audit summary for sign-off without prod access."""
    return {
        "report_type": "ZERO_VENDOR_ACCESS_MIGRATION_AUDIT",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "client_name": client_name,
        "security_attestation": {
            "vendor_prod_access": False,
            "execution_boundary": "Client VPC / On-Premise Container",
            "pii_redaction": "SHA-256 / Last-4 Masked (No raw taxpayer/bank/supplier PII exported)",
        },
        "database_migration": {
            "total_tables": migration_summary["total_tables"],
            "validated_tables": migration_summary["status_counts"]["VALIDATED"],
            "pass_rate_pct": migration_summary["pass_rate_pct"],
            "total_source_rows": migration_summary["total_source_rows"],
            "total_target_rows": migration_summary["total_target_rows"],
            "row_delta": migration_summary["row_delta"],
            "amount_delta": migration_summary["amount_delta"],
            "open_issues": [
                {
                    "table_name": i["table_name"],
                    "module": i["module"],
                    "status": i["status"],
                    "detail": i["detail"],
                }
                for i in migration_summary["issues"]
            ],
        },
        "configuration_comparison": {
            "total_configs": config_report["total_configs"],
            "passed": config_report["passed"],
            "parity_pct": config_report["parity_pct"],
            "counts": config_report["counts"],
        },
        "fbdi_readiness": {
            "package_name": fbdi_report["package_name"],
            "fbdi_ready_count": fbdi_report["fbdi_ready_count"],
            "quarantined_count": fbdi_report["quarantined_count"],
            "preview_rows_masked": fbdi_report["preview_rows"],
        },
    }


def render_audit_html(payload: dict[str, Any]) -> str:
    """Render a standalone printable HTML audit report safe to share outside prod."""
    db = payload["database_migration"]
    cfg = payload["configuration_comparison"]
    fbdi = payload["fbdi_readiness"]
    sec = payload["security_attestation"]

    issues_html = "".join(
        f"<tr><td>{html.escape(i['table_name'])}</td><td>{html.escape(i['module'])}</td>"
        f"<td>{html.escape(i['status'])}</td><td>{html.escape(i['detail'])}</td></tr>"
        for i in db["open_issues"]
    ) or "<tr><td colspan='4'>Zero open table discrepancies. All tables reconciled.</td></tr>"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Client-Hosted Migration Audit Report</title>
<style>
  body {{ font-family: Segoe UI, Arial, sans-serif; margin: 32px; color: #1e293b; background: #f8fafc; }}
  .card {{ background: #fff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 20px; margin-bottom: 20px; }}
  h1, h2 {{ margin-top: 0; color: #0f172a; }}
  .badge {{ display: inline-block; background: #dcfce7; color: #166534; padding: 4px 10px; border-radius: 999px; font-weight: 600; font-size: 12px; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 10px; }}
  th, td {{ border: 1px solid #e2e8f0; padding: 8px 10px; text-align: left; font-size: 13px; }}
  th {{ background: #f1f5f9; }}
</style>
</head>
<body>
  <div class="card">
    <span class="badge">VENDOR PROD ACCESS: FALSE &bull; PII MASKED</span>
    <h1>Oracle EBS to Fusion Cloud — Migration &amp; Validation Audit Report</h1>
    <p><strong>Client:</strong> {html.escape(payload['client_name'])} |
       <strong>Generated:</strong> {html.escape(payload['generated_at'])} |
       <strong>Boundary:</strong> {html.escape(sec['execution_boundary'])}</p>
  </div>
  <div class="card">
    <h2>1. 1,500+ Table Database Migration &amp; Reconciliation</h2>
    <p>Tables Validated: <strong>{db['validated_tables']} / {db['total_tables']} ({db['pass_rate_pct']}%)</strong> |
       Row Delta: <strong>{db['row_delta']}</strong> |
       Financial Delta: <strong>{db['amount_delta']}</strong></p>
    <table>
      <thead><tr><th>Table</th><th>Module</th><th>Status</th><th>Detail</th></tr></thead>
      <tbody>{issues_html}</tbody>
    </table>
  </div>
  <div class="card">
    <h2>2. Pre/Post Configuration Comparison (EBS vs. Fusion FSM)</h2>
    <p>Config Parity: <strong>{cfg['passed']} / {cfg['total_configs']} ({cfg['parity_pct']}%)</strong> |
       Counts: {html.escape(str(cfg['counts']))}</p>
  </div>
  <div class="card">
    <h2>3. FBDI Package &amp; Zero-PII Attestation</h2>
    <p>Package: <strong>{html.escape(fbdi['package_name'])}</strong> |
       Ready: <strong>{fbdi['fbdi_ready_count']}</strong> |
       Quarantined: <strong>{fbdi['quarantined_count']}</strong></p>
    <p><em>{html.escape(sec['pii_redaction'])}</em></p>
  </div>
</body>
</html>"""
