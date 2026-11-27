variable "acr_name" {
  type        = string
  description = "Globally unique alphanumeric name for Azure Container Registry."

  validation {
    condition     = can(regex("^[a-zA-Z0-9]{5,50}$", var.acr_name))
    error_message = "ACR name must be 5-50 alphanumeric characters."
  }
}

variable "resource_group_name" {
  type = string
}

variable "location" {
  type = string
}

variable "sku" {
  type    = string
  default = "Basic"

  validation {
    condition     = contains(["Basic", "Standard", "Premium"], var.sku)
    error_message = "ACR SKU must be Basic, Standard, or Premium."
  }
}

variable "public_network_access_enabled" {
  type        = bool
  description = "Set false when using Private Endpoints in production."
  default     = true
}

variable "tags" {
  type    = map(string)
  default = {}
}
