# Azure AKS Demo Infrastructure (Terraform)

Modular Terraform infrastructure for deploying the **Oracle EBS to Fusion Cloud Migration & Validation Demo** inside a client-controlled **Azure Kubernetes Service (AKS)** environment in **Canada Central** (`canadacentral`).

## Architecture & Modules

```text
infra/
├── environments/
│   └── demo/                 # Environment root composition
│       ├── backend.tf        # Remote azurerm state template
│       ├── main.tf
│       ├── outputs.tf
│       ├── providers.tf
│       ├── terraform.tfvars.example
│       └── variables.tf
└── modules/
    ├── networking/           # Resource Group, VNet (10.20.0.0/16), AKS & DB subnets, NSG
    ├── acr/                  # Private Azure Container Registry (admin disabled)
    ├── aks/                  # AKS with Azure CNI, Azure NetworkPolicy, Log Analytics, AcrPull RBAC
    └── postgres/             # Optional private PostgreSQL Flexible Server + Private DNS Zone
```

### Key Security Controls Built Into This Terraform
- **Canadian Data Residency:** Defaults to `canadacentral`.
- **NetworkPolicy Enforcement Ready:** AKS uses `network_plugin = "azure"` and `network_policy = "azure"` so [`k8s/deployment.yaml`](../k8s/deployment.yaml)'s `zero-external-egress` policy is actively enforced.
- **No Public DB Access:** When `enable_managed_postgres = true`, PostgreSQL deploys into a delegated private subnet (`10.20.2.0/24`) with `public_network_access_enabled = false` and a Private DNS Zone.
- **Least-Privilege Image Pull:** AKS kubelet identity receives `AcrPull` via Azure RBAC (`admin_enabled = false` on ACR).

---

## Step-by-Step Deployment on Azure AKS

### Prerequisites
- [Terraform](https://developer.hashicorp.com/terraform/downloads) `>= 1.5.0`
- [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli) (`az login`)
- `kubectl`

### 1. Initialize & Review Plan
```powershell
cd C:\Users\Lenovo\OneDrive\Desktop\9-Aug\DB-Migration\infra\environments\demo
Copy-Item terraform.tfvars.example terraform.tfvars
terraform init
terraform plan -out tfplan
```

### 2. Provision Infrastructure
```powershell
terraform apply tfplan
```

### 3. Build Image in ACR & Deploy to AKS
After `terraform apply` finishes, follow the printed `next_steps` output:
```powershell
# 1. Build container image directly in ACR (no local Docker daemon needed)
az acr build --registry <acr_name_from_output> --image ebs-fusion-validator:1.0.0 ../..

# 2. Fetch AKS credentials
az aks get-credentials --resource-group rg-ebs-fusion-aks-demo --name ebsfusiondemo-aks --overwrite-existing

# 3. Update image in k8s/deployment.yaml to <acr_login_server>/ebs-fusion-validator:1.0.0 and apply
kubectl apply -f ../../k8s/deployment.yaml
kubectl get pods -n ebs-fusion-migration
```

### 4. Access the Demo Privately (Zero Public IP)
```powershell
kubectl port-forward -n ebs-fusion-migration svc/migration-validator-svc 8080:80
```
Open **http://127.0.0.1:8080** in your browser.

### 5. Clean Up After the Client Demo
```powershell
cd C:\Users\Lenovo\OneDrive\Desktop\9-Aug\DB-Migration\infra\environments\demo
terraform destroy
```
