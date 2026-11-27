output "resource_group_name" {
  value = module.networking.resource_group_name
}

output "location" {
  value = module.networking.location
}

output "acr_name" {
  value = module.acr.name
}

output "acr_login_server" {
  value = module.acr.login_server
}

output "aks_cluster_name" {
  value = module.aks.cluster_name
}

output "postgres_fqdn" {
  value       = var.enable_managed_postgres ? module.postgres[0].fqdn : "Disabled (running SQLite demo mode)"
  description = "Private FQDN of PostgreSQL Flexible Server when enable_managed_postgres = true."
}

output "postgres_admin_password" {
  value       = var.enable_managed_postgres ? random_password.pg_admin[0].result : null
  sensitive   = true
  description = "Generated PostgreSQL admin password (view with: terraform output -raw postgres_admin_password)."
}

output "next_steps" {
  value = <<-EOT
    1. Build & push image to ACR:
       az acr build --registry ${module.acr.name} --image ebs-fusion-validator:1.0.0 ../..
    2. Connect kubectl to AKS:
       az aks get-credentials --resource-group ${module.networking.resource_group_name} --name ${module.aks.cluster_name} --overwrite-existing
    3. Update image in k8s/deployment.yaml to: ${module.acr.login_server}/ebs-fusion-validator:1.0.0
       kubectl apply -f ../../k8s/deployment.yaml
    4. Open private port-forward for demo:
       kubectl port-forward -n ebs-fusion-migration svc/migration-validator-svc 8080:80
  EOT
}
