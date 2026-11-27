from __future__ import annotations

import csv
import io
import zipfile
from datetime import datetime, timezone
from typing import Any

from app.catalog import get_sample_ebs_ap_invoices


def mask_pii(value: str) -> str:
    """Redact PII identifiers before emitting vendor-visible logs or reports."""
    if len(value) <= 4:
        return "****"
    return "*" * (len(value) - 4) + value[-4:]


def generate_fbdi_package() -> dict[str, Any]:
    """Validate EBS AP invoice rows and package Fusion FBDI CSVs into a ZIP archive."""
    rows = get_sample_ebs_ap_invoices()
    validation_errors: list[dict[str, Any]] = []
    valid_rows: list[dict[str, Any]] = []

    supported_terms = {"Net 30", "Net 60", "Immediate"}
    for row in rows:
        if row["TERMS_NAME"] not in supported_terms:
            validation_errors.append(
                {
                    "invoice_num": row["INVOICE_NUM"],
                    "field": "TERMS_NAME",
                    "value": row["TERMS_NAME"],
                    "error": "Payment term not yet mapped in Fusion FSM; quarantined before FBDI load.",
                }
            )
            continue
        valid_rows.append(row)

    headers_buf = io.StringIO()
    header_fields = [
        "INVOICE_ID",
        "OPERATING_UNIT",
        "SOURCE",
        "INVOICE_NUM",
        "INVOICE_AMOUNT",
        "INVOICE_DATE",
        "VENDOR_NAME",
        "VENDOR_NUM",
        "VENDOR_SITE_CODE",
        "INVOICE_CURRENCY_CODE",
        "PAYMENT_CURRENCY_CODE",
        "TERMS_NAME",
    ]
    writer = csv.DictWriter(headers_buf, fieldnames=header_fields)
    writer.writeheader()
    for r in valid_rows:
        writer.writerow({k: r[k] for k in header_fields})

    lines_buf = io.StringIO()
    line_fields = ["INVOICE_ID", "LINE_NUMBER", "LINE_TYPE_LOOKUP_CODE", "AMOUNT", "TAX_CLASSIFICATION_CODE"]
    line_writer = csv.DictWriter(lines_buf, fieldnames=line_fields)
    line_writer.writeheader()
    for r in valid_rows:
        line_writer.writerow(
            {
                "INVOICE_ID": r["INVOICE_ID"],
                "LINE_NUMBER": 1,
                "LINE_TYPE_LOOKUP_CODE": "ITEM",
                "AMOUNT": r["INVOICE_AMOUNT"],
                "TAX_CLASSIFICATION_CODE": r["TAX_CODE"],
            }
        )

    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("ApInvoicesInterface.csv", headers_buf.getvalue())
        zf.writestr("ApInvoiceLinesInterface.csv", lines_buf.getvalue())

    zip_bytes = zip_buf.getvalue()
    preview_rows = [
        {
            "invoice_num": r["INVOICE_NUM"],
            "vendor_name": r["VENDOR_NAME"],
            "vendor_tin_masked": mask_pii(r["VENDOR_TIN_PII"]),
            "amount_cad": r["INVOICE_AMOUNT"],
            "tax_code": r["TAX_CODE"],
            "terms": r["TERMS_NAME"],
        }
        for r in valid_rows
    ]

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "package_name": "ApInvoicesImport_CA_Batch01.zip",
        "ess_job": "Load Interface File for Import -> Import Payables Invoices",
        "total_extracted": len(rows),
        "fbdi_ready_count": len(valid_rows),
        "quarantined_count": len(validation_errors),
        "zip_size_bytes": len(zip_bytes),
        "zip_bytes": zip_bytes,
        "preview_rows": preview_rows,
        "validation_errors": validation_errors,
    }
