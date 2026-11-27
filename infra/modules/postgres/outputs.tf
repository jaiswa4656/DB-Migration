output "fqdn" {
  value = azurerm_postgresql_flexible_server.this.fqdn
}

output "databases" {
  value = [
    azurerm_postgresql_flexible_server_database.ebs_source.name,
    azurerm_postgresql_flexible_server_database.fusion_archive.name,
  ]
}
