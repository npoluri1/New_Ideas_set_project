# AUTO-DOCUMENTATION: logical comments: terraform/azure/main.tf
# Purpose: Declare environment, deployment, build, or operational settings consumed by the project.
# Reading order: inputs and defaults first; service/resource definitions and execution commands follow.
# ─── Terraform: AI Trading Intelligence System on Azure ─────────────────────
# Provisions: AKS, ACR, PostgreSQL Flexible Server, Redis Cache, Storage Account,
# Key Vault, App Insights, Log Analytics.

terraform {
  required_version = ">= 1.7"
  required_providers {
    azurerm = { source = "hashicorp/azurerm", version = "~> 4.0" }
  }
}

provider "azurerm" {
  features {}
}

variable "location"     { default = "eastus" }
variable "environment"  { default = "production" }
variable "app_image"    { default = "ai-trading:2.0.0" }

resource "azurerm_resource_group" "main" {
  name     = "ai-trading-rg-${var.environment}"
  location = var.location
}

# ─── Networking ─────────────────────────────────────────────────────────────
resource "azurerm_virtual_network" "main" {
  name                = "ai-trading-vnet"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  address_space       = ["10.0.0.0/16"]
}

resource "azurerm_subnet" "aks" {
  name                 = "aks-subnet"
  resource_group_name  = azurerm_resource_group.main.name
  virtual_network_name = azurerm_virtual_network.main.name
  address_prefixes     = ["10.0.1.0/24"]
}

# ─── Container Registry ─────────────────────────────────────────────────────
resource "azurerm_container_registry" "main" {
  name                = "aitrading${var.environment}acr"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  sku                 = "Premium"
  admin_enabled       = true
}

# ─── AKS ─────────────────────────────────────────────────────────────────────
resource "azurerm_kubernetes_cluster" "main" {
  name                = "ai-trading-aks"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  dns_prefix          = "ai-trading"
  kubernetes_version  = "1.29.7"

  default_node_pool {
    name           = "system"
    node_count     = 3
    vm_size        = "Standard_D4s_v5"
    vnet_subnet_id = azurerm_subnet.aks.id
  }

  identity { type = "SystemAssigned" }

  oms_agent {
    log_analytics_workspace_id = azurerm_log_analytics_workspace.main.id
  }
}

resource "azurerm_kubernetes_cluster_node_pool" "gpu" {
  name                  = "gpu"
  kubernetes_cluster_id = azurerm_kubernetes_cluster.main.id
  vm_size               = "Standard_NC6s_v3"
  node_count            = 1
  node_taints           = ["nvidia.com/gpu=true:NoSchedule"]
}

# ─── PostgreSQL Flexible ────────────────────────────────────────────────────
resource "azurerm_postgresql_flexible_server" "main" {
  name                   = "ai-trading-psql-${var.environment}"
  resource_group_name    = azurerm_resource_group.main.name
  location               = azurerm_resource_group.main.location
  version                = "16"
  delegated_subnet_id    = azurerm_subnet.aks.id
  private_dns_zone_id    = azurerm_private_dns_zone.postgres.id
  administrator_login    = "aiadmin"
  administrator_password = "REPLACE_ME_IN_KEYVAULT"
  storage_mb             = 131072
  sku_name               = "GP_Standard_D4s_v3"
}

resource "azurerm_private_dns_zone" "postgres" {
  name                = "ai-trading.postgres.database.azure.com"
  resource_group_name = azurerm_resource_group.main.name
}

resource "azurerm_postgresql_flexible_database" "trading" {
  name      = "trading"
  server_id = azurerm_postgresql_flexible_server.main.id
  collation = "en_US.utf8"
}

# ─── Redis Cache ────────────────────────────────────────────────────────────
resource "azurerm_redis_cache" "main" {
  name                = "ai-trading-redis-${var.environment}"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  sku_name            = "Premium"
  family              = "P"
  capacity            = 2
  enable_non_ssl_port = false
  redis_version       = "7"

  redis_configuration {
    maxmemory_policy = "allkeys-lru"
  }
}

# ─── Storage ─────────────────────────────────────────────────────────────────
resource "azurerm_storage_account" "knowledge" {
  name                     = "aitrading${var.environment}sa"
  resource_group_name      = azurerm_resource_group.main.name
  location                 = azurerm_resource_group.main.location
  account_tier             = "Standard"
  account_replication_type = "GRS"
}

# ─── Key Vault ──────────────────────────────────────────────────────────────
resource "azurerm_key_vault" "main" {
  name                = "ai-trading-kv-${var.environment}"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  tenant_id           = data.azurerm_client_config.current.tenant_id
  sku_name            = "premium"
  enable_rbac_authorization = true
}

data "azurerm_client_config" "current" {}

# ─── Observability ───────────────────────────────────────────────────────────
resource "azurerm_log_analytics_workspace" "main" {
  name                = "ai-trading-logs"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  sku                 = "PerGB2018"
  retention_in_days   = 30
}

resource "azurerm_application_insights" "main" {
  name                = "ai-trading-ai"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  workspace_id        = azurerm_log_analytics_workspace.main.id
  application_type    = "python"
}

# ─── Outputs ─────────────────────────────────────────────────────────────────
output "aks_name"        { value = azurerm_kubernetes_cluster.main.name }
output "acr_login_server"{ value = azurerm_container_registry.main.login_server }
output "postgres_host"   { value = azurerm_postgresql_flexible_server.main.fqdn }
output "redis_hostname"  { value = azurerm_redis_cache.main.hostname }
output "key_vault_uri"   { value = azurerm_key_vault.main.vault_uri }
output "appinsights_key" {
  value     = azurerm_application_insights.main.instrumentation_key
  sensitive = true
}