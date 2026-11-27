from __future__ import annotations

from dataclasses import dataclass
from typing import Any

# Authentic Oracle EBS module prefixes and representative base tables
EBS_MODULES: list[tuple[str, str, int, list[str]]] = [
    ("GL", "General Ledger", 1, ["GL_LEDGERS", "GL_JE_HEADERS", "GL_JE_LINES", "GL_BALANCES", "GL_CODE_COMBINATIONS"]),
    ("AP", "Accounts Payable", 2, ["AP_SUPPLIERS", "AP_SUPPLIER_SITES_ALL", "AP_INVOICES_ALL", "AP_INVOICE_LINES_ALL", "AP_CHECKS_ALL"]),
    ("AR", "Accounts Receivable", 2, ["HZ_PARTIES", "HZ_CUST_ACCOUNTS", "RA_CUSTOMER_TRX_ALL", "RA_CUSTOMER_TRX_LINES_ALL", "AR_CASH_RECEIPTS_ALL"]),
    ("PO", "Purchasing", 2, ["PO_HEADERS_ALL", "PO_LINES_ALL", "PO_DISTRIBUTIONS_ALL", "RCV_SHIPMENT_HEADERS", "PO_VENDORS"]),
    ("INV", "Inventory", 3, ["MTL_SYSTEM_ITEMS_B", "MTL_MATERIAL_TRANSACTIONS", "MTL_ONHAND_QUANTITIES_DETAIL", "ORG_ORGANIZATION_DEFINITIONS"]),
    ("FA", "Fixed Assets", 3, ["FA_ADDITIONS_B", "FA_BOOKS", "FA_DEPRN_SUMMARY", "FA_CATEGORIES_B"]),
    ("OM", "Order Management", 3, ["OE_ORDER_HEADERS_ALL", "OE_ORDER_LINES_ALL", "WSH_DELIVERY_DETAILS", "QP_LIST_HEADERS_B"]),
    ("CE", "Cash Management", 3, ["CE_BANK_ACCOUNTS", "CE_STATEMENT_HEADERS", "CE_STATEMENT_LINES"]),
    ("ZX", "E-Business Tax (CA GST/HST)", 1, ["ZX_RATES_B", "ZX_TAXES_B", "ZX_REGIMES_B", "ZX_JURISDICTIONS_B"]),
    ("HR", "Human Resources / Org", 1, ["HR_OPERATING_UNITS", "HR_ALL_ORGANIZATION_UNITS", "PER_ALL_PEOPLE_F", "HR_LOCATIONS_ALL"]),
    ("FND", "Application Object Library", 1, ["FND_PROFILE_OPTION_VALUES", "FND_LOOKUP_VALUES", "FND_FLEX_VALUES", "FND_CURRENCIES"]),
    ("PA", "Projects & Costing", 4, ["PA_PROJECTS_ALL", "PA_TASKS", "PA_EXPENDITURE_ITEMS_ALL"]),
    ("XXCA", "Canadian Custom Extensions", 4, ["XXCA_CRA_TAX_AUDIT", "XXCA_EFT_PAYMENTS_EXT", "XXCA_LEGACY_ARCHIVE_MAP"]),
]

TIER_LABELS = {
    1: "Tier 1 - Setup & Reference",
    2: "Tier 2 - Master & Subledgers",
    3: "Tier 3 - Operational & Assets",
    4: "Tier 4 - Historical Archive & Custom",
}


@dataclass(frozen=True)
class TableSpec:
    table_name: str
    module: str
    module_name: str
    tier: int
    tier_label: str
    row_count: int
    financial_total: float
    has_pii: bool
    inject_drift: str | None = None


def build_table_catalog(total_tables: int = 1520) -> list[TableSpec]:
    """Generate a deterministic catalog of 1,500+ Oracle EBS tables across modules."""
    catalog: list[TableSpec] = []
    seen: set[str] = set()

    # First add all core named Oracle EBS tables
    for idx, (prefix, mod_name, tier, base_tables) in enumerate(EBS_MODULES):
        for t_idx, tname in enumerate(base_tables):
            seen.add(tname)
            row_count = 1200 + ((idx * 17 + t_idx * 43) % 48000)
            is_fin = prefix in {"GL", "AP", "AR", "PO", "FA", "CE"}
            fin_total = round(row_count * (125.45 if is_fin else 0.0), 2)
            has_pii = prefix in {"AP", "AR", "HR", "XXCA"}
            drift = None
            if tname == "AP_INVOICES_ALL":
                drift = "count_mismatch"  # Simulated 2 orphan staging rows before cleanup
            elif tname == "XXCA_CRA_TAX_AUDIT":
                drift = "checksum_drift"  # Simulated encoding difference on legacy comment column
            catalog.append(
                TableSpec(
                    table_name=tname,
                    module=prefix,
                    module_name=mod_name,
                    tier=tier,
                    tier_label=TIER_LABELS[tier],
                    row_count=row_count,
                    financial_total=fin_total,
                    has_pii=has_pii,
                    inject_drift=drift,
                )
            )

    # Expand across modules until total_tables (1,520+) is reached
    seq = 1
    while len(catalog) < total_tables:
        prefix, mod_name, tier, _ = EBS_MODULES[seq % len(EBS_MODULES)]
        suffix_kind = ("INTERFACE", "ARCHIVE", "HIST", "STG", "TL", "ALL", "LINES")[seq % 7]
        tname = f"{prefix}_EBS_{suffix_kind}_{seq:04d}"
        if tname not in seen:
            seen.add(tname)
            row_count = 250 + ((seq * 97) % 95000)
            is_fin = prefix in {"GL", "AP", "AR", "PO", "FA", "CE"}
            fin_total = round((row_count * 42.15), 2) if is_fin else 0.0
            drift = "transient_lock" if seq == 842 else None
            catalog.append(
                TableSpec(
                    table_name=tname,
                    module=prefix,
                    module_name=mod_name,
                    tier=tier,
                    tier_label=TIER_LABELS[tier],
                    row_count=row_count,
                    financial_total=fin_total,
                    has_pii=(prefix in {"AP", "AR", "HR", "XXCA"}),
                    inject_drift=drift,
                )
            )
        seq += 1

    return catalog


def get_ebs_config_snapshot() -> list[dict[str, Any]]:
    """Pre-migration Oracle EBS R12 configuration snapshot (Canadian Enterprise)."""
    return [
        {
            "id": "CFG-001",
            "domain": "General Ledger",
            "ebs_object": "GL_SETS_OF_BOOKS / GL_LEDGERS",
            "key": "CA_PRIMARY_LEDGER",
            "ebs_value": "CA_CORP_CAD_SOB (Currency=CAD, Calendar=CA_FISCAL_445, COA=CA_CORP_AFF)",
            "expected_fusion_object": "Manage Primary Ledgers",
            "expected_fusion_value": "CA_CORP_CAD_LEDGER (Currency=CAD, Calendar=CA_FISCAL_445, COA=CA_CORP_AFF)",
            "mapping_rule": "EBS Set of Books maps 1:1 to Fusion Primary Ledger",
        },
        {
            "id": "CFG-002",
            "domain": "Enterprise Structure",
            "ebs_object": "HR_OPERATING_UNITS",
            "key": "CA_TORONTO_OU",
            "ebs_value": "Operating Unit: CA Toronto HQ (ORG_ID=204, LegalEntity=CA_INC_01)",
            "expected_fusion_object": "Manage Business Unit",
            "expected_fusion_value": "Business Unit: CA Toronto BU (LegalEntity=CA_INC_01)",
            "mapping_rule": "EBS Operating Unit translates to Fusion Business Unit",
        },
        {
            "id": "CFG-003",
            "domain": "Tax (Canada CRA)",
            "ebs_object": "ZX_RATES_B",
            "key": "CA_ON_HST_13",
            "ebs_value": "TaxRate=ON_HST_13, Rate=13.00%, Regime=CA_GST_HST, Recoverable=100%",
            "expected_fusion_object": "Manage Tax Rates (FSM)",
            "expected_fusion_value": "TaxRate=ON_HST_13, Rate=13.00%, Regime=CA_GST_HST, Recoverable=100%",
            "mapping_rule": "Direct parity required for CRA HST compliance",
        },
        {
            "id": "CFG-004",
            "domain": "Tax (Canada CRA)",
            "ebs_object": "ZX_RATES_B",
            "key": "CA_QC_QST_9975",
            "ebs_value": "TaxRate=QC_QST_9975, Rate=9.975%, Regime=CA_QST, Compounding=N",
            "expected_fusion_object": "Manage Tax Rates (FSM)",
            "expected_fusion_value": "TaxRate=QC_QST_9975, Rate=9.975%, Regime=CA_QST, Compounding=N",
            "mapping_rule": "Direct parity required for Revenu Quebec QST",
        },
        {
            "id": "CFG-005",
            "domain": "Accounts Payable",
            "ebs_object": "AP_TERMS_TL",
            "key": "PAY_TERM_NET_30",
            "ebs_value": "Name=Net 30, DueDays=30, CutoffDay=None, Discount=0%",
            "expected_fusion_object": "Manage Payment Terms",
            "expected_fusion_value": "Name=Net 30, DueDays=30, CutoffDay=None, Discount=0%",
            "mapping_rule": "Direct parity",
        },
        {
            "id": "CFG-006",
            "domain": "Accounts Payable",
            "ebs_object": "AP_SYSTEM_PARAMETERS_ALL",
            "key": "AP_INV_MATCH_TOLERANCE",
            "ebs_value": "MatchOption=3-Way, PriceTolerance=2.0%, QtyTolerance=5.0%",
            "expected_fusion_object": "Manage Invoice Tolerances",
            "expected_fusion_value": "MatchOption=3-Way, PriceTolerance=2.0%, QtyTolerance=5.0%",
            "mapping_rule": "Direct parity",
        },
        {
            "id": "CFG-007",
            "domain": "Security & Profiles",
            "ebs_object": "FND_PROFILE_OPTION_VALUES",
            "key": "CURRENCY:MIXED_PRECISION",
            "ebs_value": "SiteLevel=2, ExtendedPrecision=5",
            "expected_fusion_object": "Manage Profile Options",
            "expected_fusion_value": "SiteLevel=2, ExtendedPrecision=5",
            "mapping_rule": "Direct parity",
        },
        {
            "id": "CFG-008",
            "domain": "Purchasing",
            "ebs_object": "PO_SYSTEM_PARAMETERS_ALL",
            "key": "PO_APPROVAL_LIMIT_CAD",
            "ebs_value": "AutoApproveLimit=5000 CAD, EnforceBuyer=Y",
            "expected_fusion_object": "Manage Purchasing Document Approvals",
            "expected_fusion_value": "AutoApproveLimit=5000 CAD, EnforceBuyer=Y",
            "mapping_rule": "Workflow rule migrated to BPM Worklist",
        },
        {
            "id": "CFG-009",
            "domain": "Subledger Accounting",
            "ebs_object": "XLA_ACCT_LINE_TYPES_B",
            "key": "SLA_AP_LIABILITY_RULE",
            "ebs_value": "AccountDerivation=SupplierSite_Liability_01, Seg=21100",
            "expected_fusion_object": "Manage Account Rules (Fusion SLA)",
            "expected_fusion_value": "AccountDerivation=SupplierSite_Liability_01, Seg=21100",
            "mapping_rule": "EBS SLA ADR converted to Fusion Account Rule",
        },
        {
            "id": "CFG-010",
            "domain": "Cash Management",
            "ebs_object": "CE_BANK_ACCOUNTS",
            "key": "CA_RBC_EFT_MAIN",
            "ebs_value": "Bank=RBC Royal Bank, Currency=CAD, EFT_Format=CPA_005",
            "expected_fusion_object": "Manage Bank Accounts & Payment Formats",
            "expected_fusion_value": "Bank=RBC Royal Bank, Currency=CAD, EFT_Format=CPA_005",
            "mapping_rule": "Canadian CPA-005 EFT payment format parity",
        },
    ]


def get_fusion_config_snapshot() -> dict[str, dict[str, str]]:
    """Post-migration Oracle Fusion Cloud FSM setup export snapshot (with realistic drifts)."""
    return {
        "CFG-001": {
            "fusion_object": "Manage Primary Ledgers",
            "fusion_value": "CA_CORP_CAD_LEDGER (Currency=CAD, Calendar=CA_FISCAL_445, COA=CA_CORP_AFF)",
            "fsm_task": "Manage Primary Ledgers",
        },
        "CFG-002": {
            "fusion_object": "Manage Business Unit",
            "fusion_value": "Business Unit: CA Toronto BU (LegalEntity=CA_INC_01)",
            "fsm_task": "Manage Business Unit",
        },
        "CFG-003": {
            "fusion_object": "Manage Tax Rates (FSM)",
            "fusion_value": "TaxRate=ON_HST_13, Rate=13.00%, Regime=CA_GST_HST, Recoverable=100%",
            "fsm_task": "Manage Tax Rates and Tax Recovery Rates",
        },
        "CFG-004": {
            "fusion_object": "Manage Tax Rates (FSM)",
            # Intentional realistic drift caught by pre-cutover validation!
            "fusion_value": "TaxRate=QC_QST_9975, Rate=9.98%, Regime=CA_QST, Compounding=N",
            "fsm_task": "Manage Tax Rates and Tax Recovery Rates",
        },
        "CFG-005": {
            "fusion_object": "Manage Payment Terms",
            "fusion_value": "Name=Net 30, DueDays=30, CutoffDay=None, Discount=0%",
            "fsm_task": "Manage Payment Terms",
        },
        "CFG-006": {
            "fusion_object": "Manage Invoice Tolerances",
            # Intentional realistic drift caught by pre-cutover validation!
            "fusion_value": "MatchOption=2-Way, PriceTolerance=5.0%, QtyTolerance=5.0%",
            "fsm_task": "Manage Invoice Tolerances",
        },
        "CFG-007": {
            "fusion_object": "Manage Profile Options",
            "fusion_value": "SiteLevel=2, ExtendedPrecision=5",
            "fsm_task": "Manage Administrator Profile Values",
        },
        "CFG-008": {
            "fusion_object": "Manage Purchasing Document Approvals",
            "fusion_value": "AutoApproveLimit=5000 CAD, EnforceBuyer=Y",
            "fsm_task": "Manage Purchasing Document Approvals",
        },
        "CFG-009": {
            "fusion_object": "Manage Account Rules (Fusion SLA)",
            "fusion_value": "AccountDerivation=SupplierSite_Liability_01, Seg=21100",
            "fsm_task": "Manage Account Rules",
        },
        # CFG-010 intentionally missing in Fusion export until remediated
    }


def get_sample_ebs_ap_invoices() -> list[dict[str, Any]]:
    """Sample Canadian EBS AP Invoices ready for FBDI transformation."""
    return [
        {
            "INVOICE_ID": 900101,
            "OPERATING_UNIT": "CA Toronto BU",
            "SOURCE": "EBS_MIGRATION",
            "INVOICE_NUM": "TOR-2026-00412",
            "INVOICE_AMOUNT": 11300.00,
            "INVOICE_DATE": "2026-10-15",
            "VENDOR_NAME": "Maple Leaf Logistics Inc.",
            "VENDOR_NUM": "SUP-CA-1042",
            "VENDOR_SITE_CODE": "TORONTO_CAD",
            "INVOICE_CURRENCY_CODE": "CAD",
            "PAYMENT_CURRENCY_CODE": "CAD",
            "TERMS_NAME": "Net 30",
            "TAX_CODE": "ON_HST_13",
            "VENDOR_TIN_PII": "123456789RT0001",
        },
        {
            "INVOICE_ID": 900102,
            "OPERATING_UNIT": "CA Toronto BU",
            "SOURCE": "EBS_MIGRATION",
            "INVOICE_NUM": "MTL-2026-00891",
            "INVOICE_AMOUNT": 5498.75,
            "INVOICE_DATE": "2026-10-22",
            "VENDOR_NAME": "St-Laurent Cloud Services Ltée",
            "VENDOR_NUM": "SUP-CA-2098",
            "VENDOR_SITE_CODE": "MONTREAL_CAD",
            "INVOICE_CURRENCY_CODE": "CAD",
            "PAYMENT_CURRENCY_CODE": "CAD",
            "TERMS_NAME": "Net 30",
            "TAX_CODE": "QC_QST_9975",
            "VENDOR_TIN_PII": "987654321RT0001",
        },
        {
            "INVOICE_ID": 900103,
            "OPERATING_UNIT": "CA Toronto BU",
            "SOURCE": "EBS_MIGRATION",
            "INVOICE_NUM": "VAN-2026-01105",
            "INVOICE_AMOUNT": 24150.00,
            "INVOICE_DATE": "2026-11-02",
            "VENDOR_NAME": "Pacific Hydro Infrastructure Corp.",
            "VENDOR_NUM": "SUP-CA-3310",
            "VENDOR_SITE_CODE": "VANCOUVER_CAD",
            "INVOICE_CURRENCY_CODE": "CAD",
            "PAYMENT_CURRENCY_CODE": "CAD",
            "TERMS_NAME": "Net 45",
            "TAX_CODE": "BC_GST_5",
            "VENDOR_TIN_PII": "456789123RT0001",
        },
    ]
