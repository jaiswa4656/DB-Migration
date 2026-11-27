variable "name_prefix" {
  type        = string
  description = "Short lowercase prefix for all Azure demo resources."
  default     = "ebsfusiondemo"

  validation {
    condition     = can(regex("^[a-z0-9-]{3,20}$", var.name_prefix))
    error_message = "name_prefix must be 3-20 lowercase alphanumeric characters or hyphens."
  }
}

variable "location" {
  type        = string
  description = "Azure region (canadacentral enforces Canadian data residency)."
  default     = "canadacentral"
}

variable "resource_group_name" {
  type        = string
  description = "Resource group name for the AKS demo environment."
  default     = "rg-ebs-fusion-aks-demo"
}

variable "vnet_cidr" {
  type    = string
  default = "10.20.0.0/16"
}

variable "aks_subnet_cidr" {
  type    = string
  default = "10.20.1.0/24"
}

variable "db_subnet_cidr" {
  type    = string
  default = "10.20.2.0/24"
}

variable "acr_name" {
  type        = string
  description = "Optional custom ACR name. Leave empty to auto-generate a globally unique name."
  default     = ""
}

variable "acr_sku" {
  type    = string
  default = "Basic"
}

variable "aks_node_count" {
  type    = number
  default = 1
}

variable "aks_node_vm_size" {
  type    = string
  default = "Standard_B2s"
}

variable "enable_managed_postgres" {
  type        = bool
  description = "Set true to provision private Azure PostgreSQL Flexible Server (false uses SQLite demo mode)."
  default     = false
}

variable "tags" {
  type = map(string)
  default = {
    Project     = "EBS-to-Fusion-Migration"
    Environment = "Client-Demo"
    ManagedBy   = "Terraform"
    Security    = "Zero-Vendor-Prod-Access"
  }
}
