from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.catalog import get_ebs_config_snapshot, get_fusion_config_snapshot


def run_config_comparison(apply_remediation: bool = False) -> dict[str, Any]:
    """Compare pre-migration EBS configuration against post-migration Fusion FSM export."""
    ebs_items = get_ebs_config_snapshot()
    fusion_map = get_fusion_config_snapshot()

    if apply_remediation:
        # Simulate applying FSM hotfix package for the demo
        fusion_map["CFG-004"] = {
            "fusion_object": "Manage Tax Rates (FSM)",
            "fusion_value": "TaxRate=QC_QST_9975, Rate=9.975%, Regime=CA_QST, Compounding=N",
            "fsm_task": "Manage Tax Rates and Tax Recovery Rates",
        }
        fusion_map["CFG-006"] = {
            "fusion_object": "Manage Invoice Tolerances",
            "fusion_value": "MatchOption=3-Way, PriceTolerance=2.0%, QtyTolerance=5.0%",
            "fsm_task": "Manage Invoice Tolerances",
        }
        fusion_map["CFG-010"] = {
            "fusion_object": "Manage Bank Accounts & Payment Formats",
            "fusion_value": "Bank=RBC Royal Bank, Currency=CAD, EFT_Format=CPA_005",
            "fsm_task": "Manage Bank Accounts",
        }

    results: list[dict[str, Any]] = []
    counts = {"MATCHED": 0, "MAPPED": 0, "DRIFT": 0, "MISSING": 0}

    for item in ebs_items:
        cid = item["id"]
        fusion_entry = fusion_map.get(cid)
        if not fusion_entry:
            status = "MISSING"
            severity = "HIGH"
            fusion_val = "<Not Found in Fusion FSM Export>"
            remediation = (
                f"Import missing setup via FSM Task '{item['expected_fusion_object']}' "
                f"for key {item['key']}."
            )
        elif fusion_entry["fusion_value"] == item["expected_fusion_value"]:
            if item["ebs_value"] == fusion_entry["fusion_value"]:
                status = "MATCHED"
            else:
                status = "MAPPED"
            severity = "NONE"
            fusion_val = fusion_entry["fusion_value"]
            remediation = "Verified parity"
        else:
            status = "DRIFT"
            severity = "HIGH" if "Tax" in item["domain"] or "Payable" in item["domain"] else "MEDIUM"
            fusion_val = fusion_entry["fusion_value"]
            remediation = (
                f"Update FSM Task '{fusion_entry['fsm_task']}': expected "
                f"'{item['expected_fusion_value']}'."
            )

        counts[status] += 1
        results.append(
            {
                "id": cid,
                "domain": item["domain"],
                "key": item["key"],
                "ebs_object": item["ebs_object"],
                "ebs_value": item["ebs_value"],
                "fusion_object": item["expected_fusion_object"],
                "fusion_value": fusion_val,
                "expected_fusion_value": item["expected_fusion_value"],
                "mapping_rule": item["mapping_rule"],
                "status": status,
                "severity": severity,
                "remediation": remediation,
            }
        )

    total = len(results)
    passed = counts["MATCHED"] + counts["MAPPED"]
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_configs": total,
        "passed": passed,
        "parity_pct": round((passed / total) * 100, 1) if total else 0.0,
        "counts": counts,
        "remediated": apply_remediation,
        "items": results,
    }
