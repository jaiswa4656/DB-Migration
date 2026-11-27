resource "random_string" "suffix" {
  length  = 6
  special = false
  upper   = false
}

resource "random_password" "pg_admin" {
  count   = var.enable_managed_postgres ? 1 : 0
  length  = 20
  special = true
}

locals {
  clean_prefix = replace(var.name_prefix, "-", "")
  acr_name     = var.acr_name != "" ? var.acr_name : "${local.clean_prefix}acr${random_string.suffix.result}"
}

module "networking" {
  source = "../../modules/networking"

  name_prefix         = var.name_prefix
  resource_group_name = var.resource_group_name
  location            = var.location
  vnet_cidr           = var.vnet_cidr
  aks_subnet_cidr     = var.aks_subnet_cidr
  db_subnet_cidr      = var.db_subnet_cidr
  tags                = var.tags
}

module "acr" {
  source = "../../modules/acr"

  acr_name                      = local.acr_name
  resource_group_name           = module.networking.resource_group_name
  location                      = module.networking.location
  sku                           = var.acr_sku
  public_network_access_enabled = true
  tags                          = var.tags
}

module "aks" {
  source = "../../modules/aks"

  name_prefix         = var.name_prefix
  resource_group_name = module.networking.resource_group_name
  location            = module.networking.location
  aks_subnet_id       = module.networking.aks_subnet_id
  acr_id              = module.acr.id
  node_count          = var.aks_node_count
  node_vm_size        = var.aks_node_vm_size
  tags                = var.tags
}

module "postgres" {
  count  = var.enable_managed_postgres ? 1 : 0
  source = "../../modules/postgres"

  name_prefix         = "${var.name_prefix}-${random_string.suffix.result}"
  resource_group_name = module.networking.resource_group_name
  location            = module.networking.location
  vnet_id             = module.networking.vnet_id
  db_subnet_id        = module.networking.db_subnet_id
  admin_password      = random_password.pg_admin[0].result
  tags                = var.tags
}
