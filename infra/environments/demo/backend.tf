# Default uses local state for fast PoC setup.
# For team/production client deployments, uncomment and supply an Azure Storage backend:
#
# terraform {
#   backend "azurerm" {
#     resource_group_name  = "rg-tfstate-client"
#     storage_account_name = "sttfstateclient001"
#     container_name       = "tfstate"
#     key                  = "ebs-fusion-demo.tfstate"
#   }
# }
