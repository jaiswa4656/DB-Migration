variable "name_prefix" {
  type        = string
  description = "Prefix applied to all networking resources."
}

variable "resource_group_name" {
  type        = string
  description = "Name of the Azure Resource Group."
}

variable "location" {
  type        = string
  description = "Azure region (e.g., canadacentral for Canadian data residency)."
}

variable "vnet_cidr" {
  type        = string
  description = "Address space for the virtual network (must sit within 10.0.0.0/8 for K8s NetworkPolicy)."
}

variable "aks_subnet_cidr" {
  type        = string
  description = "CIDR block dedicated to AKS nodes and pods."
}

variable "db_subnet_cidr" {
  type        = string
  description = "CIDR block delegated to private PostgreSQL Flexible Server."
}

variable "tags" {
  type        = map(string)
  description = "Common resource tags."
  default     = {}
}
