# Oracle EBS to Fusion Cloud — Client-Hosted Migration & Validation Accelerator

A ready-to-demo, air-gap-ready accelerator built for **Oracle E-Business Suite (EBS R12) → Oracle Fusion Cloud** migrations with **Zero Vendor Production Access**, **Before/After Configuration Comparison**, **1,500+ Table Migration & Reconciliation**, and **FBDI Package Generation**.

---

## 1. Client Requirements Covered

| # | Client Requirement | How This Solution Solves It | Module / File |
| :--- | :--- | :--- | :--- |
| 1 | **Oracle EBS to Fusion Cloud migration** | Two-track design: FSM configurations + validated **FBDI ZIP** batch packages (`ApInvoicesInterface.csv` + `ApInvoiceLinesInterface.csv`) for Fusion SaaS, plus bulk DB migration for historical tables | [`app/fbdi.py`](app/fbdi.py), [`app/catalog.py`](app/catalog.py) |
| 2 | **Configuration comparison & validation (before & after)** | Automated diff engine comparing Pre-Migration EBS setups (`GL_LEDGERS`, `HR_OPERATING_UNITS`, `ZX_RATES_B`, `AP_SYSTEM_PARAMETERS_ALL`, `CE_BANK_ACCOUNTS`) vs. Post-Migration Fusion FSM exports | [`app/comparator.py`](app/comparator.py) |
| 3 | **Database migration involving 1,500+ tables** | Dependency-tiered parallel batch engine (`1,520` tables across 13 EBS modules & 4 tiers) checking row counts, SHA-256 checksums, financial totals, and retryable recovery | [`app/migrator.py`](app/migrator.py) |
| 4 | **Secure client cloud / on-prem deployment without vendor prod access** | Runs inside client's VPC/on-prem via non-root Docker (`internal: true` network) or Kubernetes (`zero-external-egress` `NetworkPolicy`); client injects secrets via `.env` / K8s `Secret`; exports PII-masked HTML/JSON audit reports | [`Dockerfile`](Dockerfile), [`docker-compose.yml`](docker-compose.yml), [`k8s/deployment.yaml`](k8s/deployment.yaml), [`app/audit_report.py`](app/audit_report.py) |
| 5 | **Existing, proven, cost-effective solution (no building from scratch)** | Uses Oracle's included **FSM + FBDI** and proven **Data Pump / Ora2Pg** patterns inside a lightweight containerized validator (`$0` third-party SaaS licensing), with clear comparison against ConfigSnapshot & ChainSys | [`app/static/index.html`](app/static/index.html) |

---

## 2. Solution Architecture

```mermaid
flowchart LR
    subgraph ClientBoundary["Client On-Prem / Private Cloud VPC (Zero Vendor Prod Access)"]
        EBS["Oracle EBS R12 DB<br/>(Read-Only Extract User)"]
        FSM_EXP["Fusion FSM Setup Export<br/>(Pre/Post Snapshots)"]
        subgraph Runner["Containerized Migration & Validation Runner (No Internet Egress)"]
            MIG["1,500+ Table Parallel<br/>Migrator & Checksum Reconciler"]
            CMP["Pre/Post Config<br/>Comparison Engine"]
            FBDI["FBDI CSV/ZIP Builder<br/>& Quarantine Validator"]
            AUDIT["Zero-PII Audit<br/>Report Generator"]
        end
        ARCH["Client Archive DB<br/>(OCI ADW / PostgreSQL)"]
        FUSION["Oracle Fusion Cloud<br/>(UCM + ESS Import)"]
    end
    VENDOR["Vendor / Consultant Team<br/>(Receives Masked HTML/JSON Report Only)"]

    EBS -->|"1,500+ Historical Tables"| MIG --> ARCH
    EBS -->|"Active Master & Open Txns"| FBDI -->|"Validated FBDI ZIP"| FUSION
    EBS -->|"Pre-Migration Config"| CMP
    FSM_EXP -->|"Post-Migration Config"| CMP
    MIG --> AUDIT
    CMP --> AUDIT
    FBDI --> AUDIT
    AUDIT -->|"Zero PII / No Prod Credentials"| VENDOR
```

### Why the Two-Track Split Matters (Important for Client Calls)
Oracle Fusion Cloud is **SaaS** — neither the client nor any vendor gets direct SQL access to insert 1,500 EBS tables into Fusion Cloud's internal database. Every proven, cost-effective EBS → Fusion migration splits into:
1. **Track 1 — Oracle Fusion Cloud SaaS:** Configurations migrate via **Functional Setup Manager (FSM)**; master data & open balances/invoices migrate via **FBDI / HDL / REST APIs**.
2. **Track 2 — Client Archive / Reporting DB (1,500+ Tables):** Closed historical transactions and legacy custom tables (required for Canadian CRA 7-year audit retention) migrate via **Oracle Data Pump / Ora2Pg** into a client-hosted Oracle/PostgreSQL database.

---

## 3. Repository File Guide

```text
DB-Migration/
├── app/
│   ├── __init__.py
│   ├── audit_report.py      # Builds vendor-safe HTML & JSON audit reports with masked PII
│   ├── catalog.py           # 1,520-table Oracle EBS catalog + Canadian setup & AP invoice fixtures
│   ├── comparator.py        # Compares EBS vs. Fusion FSM configs (MATCHED / MAPPED / DRIFT / MISSING)
│   ├── config.py            # Loads CLIENT_NAME, DB_BACKEND, DSNs, WORKERS from environment
│   ├── fbdi.py              # Validates AP invoices, quarantines bad terms, builds FBDI ZIP
│   ├── main.py              # FastAPI web server & REST endpoints
│   ├── migrator.py          # 4-tier parallel worker migration & SHA-256 reconciliation engine
│   └── static/
│       └── index.html       # Self-contained 4-tab executive dashboard (zero external CDN calls)
├── infra/
│   ├── README.md            # Azure AKS Terraform deployment & teardown guide
│   ├── environments/demo/   # Demo environment root (canadacentral, ACR, AKS, optional Postgres)
│   └── modules/             # Reusable Terraform modules (networking, acr, aks, postgres)
├── k8s/
│   └── deployment.yaml      # Namespace, Secret template, non-root Deployment, ClusterIP Service, NetworkPolicy
├── tests/
│   └── test_demo.py         # Automated unittest suite (1,520-table parity, config drift, FBDI ZIP, PII masking)
├── .env.example             # Client-side secret/config template (never commit real .env)
├── .gitignore
├── docker-compose.yml       # 3-service isolated demo (ebs-source-db, target-archive-db, migration-validator)
├── Dockerfile               # Python 3.13-slim non-root air-gapped image
├── README.md                # This step-by-step guide
├── requirements.txt         # FastAPI, Uvicorn, Pydantic, asyncpg, python-dotenv, PyYAML
└── run_demo.py              # Single-command local launcher
```

---

## 4. Step-by-Step Setup & Demo Guide

### Prerequisites
- **For Local Laptop Demo (Fastest):** Python `3.10+` installed.
- **For Container Demo (Optional):** Docker Desktop installed and running.

### Step 1: Open Terminal in the Project Folder
```powershell
cd C:\Users\Lenovo\OneDrive\Desktop\9-Aug\DB-Migration
```

### Step 2: Install Python Packages (Skip if Already Installed)
If setting up on a fresh machine:
```powershell
pip install -r requirements.txt
```
*(Optional virtual environment: `python -m venv .venv` then `.\.venv\Scripts\Activate.ps1` before `pip install`.)*

### Step 3: Run Automated Tests Before the Demo
Confirm all 5 test cases pass with zero warnings:
```powershell
python -W error::ResourceWarning -m unittest discover -s tests -v
```
Expected result:
```text
Ran 5 tests in ...s

OK
```

### Step 4: Launch the Live Demo Server
```powershell
python run_demo.py
```
Expected console output:
```text
====================================================================
 EBS-to-Fusion Migration & Validation Accelerator
 Client Mode : Canadian Enterprise Client (Client-Hosted Air-Gapped)
 Vendor Prod : False (Strictly Isolated)
 Demo URL    : http://127.0.0.1:8080
====================================================================
```
Open your browser to **http://127.0.0.1:8080**.
*(Keep the terminal open during the demo; press `Ctrl + C` when done.)*

---

## 5. Step 5: Exact 20-Minute Client Demo Walkthrough

Walk through the 4 tabs in the browser from left to right:

### Tab 1 — `1. Architecture & Proven Stack` (3 mins)
1. Highlight the green top-right badge: **`ZERO VENDOR PROD ACCESS • PII MASKED • CLIENT VPC`**.
2. Walk through the **Two-Track Proven Migration Architecture** diagram (Fusion SaaS via FSM/FBDI + 1,500+ legacy tables via Archive DB).
3. Review the **Cost-Effective Ready-Made Tooling Options** comparison:
   - **Hybrid Native Oracle + Open-Source Container** (this accelerator — `$0` third-party license fee, client-hosted).
   - **ConfigSnapshot** (commercial local-install tool if client wants enterprise vendor support for deep EBS vs. Fusion config/SoD auditing).
   - **ChainSys (`dataZap`) / eAppSys (`DMOne`)** (commercial platforms if client wants pre-built bulk FBDI/HDL adapters).

### Tab 2 — `2. 1,500+ Table Migration & Validation` (6 mins)
1. Click **`Run 1,520-Table Parallel Migration`**.
2. Point out the execution metrics:
   - **1,520 tables** processed across **4 dependency tiers** (`Tier 1 - Setup & Reference` → `Tier 4 - Historical Archive & Custom`) using **16 parallel workers**.
   - **3 realistic discrepancies** automatically surfaced at the top:
     - `AP_INVOICES_ALL` (`MISMATCH` — 2 staging rows missing in target)
     - `XXCA_CRA_TAX_AUDIT` (`DRIFT` — NLS UTF-8 whitespace normalization difference)
     - Transient snapshot lock (`FAILED` — retryable)
3. Demonstrate filtering by status (`MISMATCH`, `DRIFT`, `FAILED`) or table name (`AP_INVOICES`).
4. Click **`Auto-Reconcile & Retry Failed Batch`** → watch pass rate hit **`100%` (`1520/1520`)**, **Row Delta = `0`**, and **Financial Delta = `$0 CAD`**.

### Tab 3 — `3. Pre/Post Config Comparison` (6 mins)
1. Click **`Compare Pre-EBS vs Post-Fusion FSM`**.
2. Highlight Canadian enterprise configuration checks:
   - `CFG-001` (`CA_PRIMARY_LEDGER`) & `CFG-002` (`CA_TORONTO_OU` → `CA Toronto BU`): **`MAPPED`**
   - `CFG-003` (`CA_ON_HST_13` — 13% Ontario HST): **`MATCHED`**
   - `CFG-004` (`CA_QC_QST_9975` — Quebec QST `9.975%` vs `9.98%`): **`DRIFT`**
   - `CFG-006` (`AP_INV_MATCH_TOLERANCE` — `3-Way / 2.0%` vs `2-Way / 5.0%`): **`DRIFT`**
   - `CFG-010` (`CA_RBC_EFT_MAIN` — RBC Royal Bank `CPA_005` EFT format): **`MISSING`**
3. Click **`Simulate FSM Hotfix & Re-Verify`** → watch config parity reach **`100%` (`10/10`)**.

### Tab 4 — `4. FBDI & Zero-PII Audit Export` (5 mins)
1. Show the **FBDI Ready Batch Preview**:
   - `TOR-2026-00412` and `MTL-2026-00891` are formatted for `Load Interface File for Import -> Import Payables Invoices`.
   - `Masked TIN` displays `***********0001` (raw taxpayer PII never leaves the client environment).
   - `VAN-2026-01105` (`Net 45`) is **quarantined pre-load** because `Net 45` is not mapped in Fusion FSM yet.
2. Click **`Download Fusion FBDI ZIP`** to inspect `ApInvoicesImport_CA_Batch01.zip` (`ApInvoicesInterface.csv` + `ApInvoiceLinesInterface.csv`).
3. Click **`Download Zero-PII HTML Audit Report`** (or **`View Masked JSON Audit`**) to show the sign-off artifact that can safely be shared with the vendor/management without granting production access.

---

## 6. Step 6: Run with Air-Gapped Docker Compose

To demonstrate isolated container execution:

1. Start **Docker Desktop** and wait until the Docker engine is running.
2. Create a local `.env` from the template:
   ```powershell
   Copy-Item .env.example .env
   ```
3. Build and start all 3 services (`ebs-source-db`, `target-archive-db`, `migration-validator`):
   ```powershell
   docker compose up --build
   ```
4. Open **http://127.0.0.1:8080**.
5. Point out in [`docker-compose.yml`](docker-compose.yml) that `airgapped-client-net` sets `internal: true`, preventing any container from making outbound internet calls.
6. Stop the stack when finished:
   ```powershell
   docker compose down
   ```

---

## 7. Step 7: Provision Azure AKS Infra (Terraform) & Deploy to Kubernetes

### 7A. Provision AKS Infrastructure with Terraform (`infra/`)
The [`infra/`](infra/README.md) folder contains modular Terraform code to spin up a client-controlled **Azure Kubernetes Service (AKS)** environment in `canadacentral` (Canadian data residency):
- **`modules/networking`:** Resource Group, VNet (`10.20.0.0/16`), AKS subnet (`10.20.1.0/24`), delegated DB subnet (`10.20.2.0/24`), and NSG (`DenyInternetInbound`).
- **`modules/acr`:** Private Azure Container Registry (`admin_enabled = false`).
- **`modules/aks`:** AKS cluster with `network_plugin = "azure"` and `network_policy = "azure"` (required so Kubernetes `NetworkPolicy` blocks external egress), Log Analytics, and `AcrPull` RBAC.
- **`modules/postgres`:** Optional private PostgreSQL Flexible Server (`enable_managed_postgres = true`) with zero public access and Private DNS Zone.

```powershell
cd C:\Users\Lenovo\OneDrive\Desktop\9-Aug\DB-Migration\infra\environments\demo
Copy-Item terraform.tfvars.example terraform.tfvars
terraform init
terraform plan -out tfplan
terraform apply tfplan
```

Build the image in ACR and connect `kubectl` using the values printed by `terraform output`:
```powershell
az acr build --registry <acr_name> --image ebs-fusion-validator:1.0.0 ../..
az aks get-credentials --resource-group rg-ebs-fusion-aks-demo --name ebsfusiondemo-aks --overwrite-existing
```
*(See [`infra/README.md`](infra/README.md) for full details and `terraform destroy` cleanup.)*

### 7B. Deploy Application Manifests to Kubernetes (Zero Vendor Access)
[`k8s/deployment.yaml`](k8s/deployment.yaml) deploys the validator pod into the client's AKS / EKS / OKE / on-premise cluster:

1. Update the `image:` field in [`k8s/deployment.yaml`](k8s/deployment.yaml) to your private registry (`<acr_login_server>/ebs-fusion-validator:1.0.0`).
2. Client updates `db-migration-secrets` (`SOURCE_DSN`, `TARGET_DSN`) locally — vendor never sees credentials.
3. Pod runs as non-root (`runAsNonRoot: true`, `allowPrivilegeEscalation: false`).
4. `NetworkPolicy` (`zero-external-egress`) blocks all public internet egress and permits traffic **only** to internal CIDR `10.0.0.0/8` ports `5432` (PostgreSQL) / `1521` (Oracle) and cluster DNS (`53`).

```powershell
kubectl apply -f k8s/deployment.yaml
kubectl port-forward -n ebs-fusion-migration svc/migration-validator-svc 8080:80
```

---

## 8. REST API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Returns client mode, `vendor_prod_access: false`, and catalog count (`1520`) |
| `POST` | `/api/migrate/run?reconcile=false&workers=16` | Executes 4-tier parallel migration & checksum validation |
| `GET` | `/api/migrate/summary` | Returns latest migration summary, module breakdown, and tier breakdown |
| `GET` | `/api/migrate/tables?search=&module=&status=&limit=50` | Filters persisted table reconciliation results |
| `GET` | `/api/config/compare?remediate=false` | Runs pre-EBS vs. post-Fusion FSM setup comparison |
| `GET` | `/api/fbdi/preview` | Returns FBDI readiness summary, masked preview rows, and quarantined exceptions |
| `GET` | `/api/fbdi/download` | Downloads `ApInvoicesImport_CA_Batch01.zip` |
| `GET` | `/api/audit/export?format=html&reconcile=false` | Downloads PII-masked HTML or JSON sign-off report |

---

## 9. Transitioning from Demo to Live Client Production

When moving from this demo into the client's live project:
1. **Source Extraction:** Connect `SOURCE_DSN` to a **read-only** Oracle EBS user (`oracledb` / `Ora2Pg` / Data Pump) inside the client's network.
2. **Archive Target:** Connect `TARGET_DSN` to the client's OCI Autonomous DB or PostgreSQL archive instance.
3. **Fusion Cloud Sync:** Upload generated FSM packages & FBDI ZIPs via Oracle Fusion UCM / OIC using client-held service account tokens, and pull post-load counts from Fusion BI Publisher (BIP) / REST APIs into the comparator.

---

## 10. Troubleshooting

- **Port `8080` already in use:**
  ```powershell
  $env:APP_PORT = "8090"
  python run_demo.py
  ```
- **Docker Compose fails to connect:** Ensure Docker Desktop is open and shows **Engine running**.
- **Reset local demo database:** Stop `run_demo.py`, delete the `data/` directory, and run `python run_demo.py` again.
