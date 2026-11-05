# AUTO-DOCUMENTATION: logical comments: terraform/gcp/main.tf
# Purpose: Declare environment, deployment, build, or operational settings consumed by the project.
# Reading order: inputs and defaults first; service/resource definitions and execution commands follow.
# ─── Terraform: AI Trading Intelligence System on GCP ───────────────────────
# Provisions: GKE, Cloud SQL, Memorystore, Cloud Storage, BigQuery, Cloud Run,
# Vertex AI Workbench, Cloud Monitoring.

terraform {
  required_version = ">= 1.7"
  required_providers {
    google = { source = "hashicorp/google", version = "~> 5.40" }
  }
}

provider "google" {
  project = var.project
  region  = var.region
}

variable "project"     { default = "ai-trading-prod" }
variable "region"      { default = "us-central1" }
variable "environment" { default = "production" }

resource "google_project_service" "enabled" {
  for_each = toset([
    "container.googleapis.com",
    "sqladmin.googleapis.com",
    "redis.googleapis.com",
    "storage.googleapis.com",
    "run.googleapis.com",
    "aiplatform.googleapis.com",
    "monitoring.googleapis.com",
    "secretmanager.googleapis.com",
    "artifactregistry.googleapis.com",
    "cloudbuild.googleapis.com",
  ])
  service            = each.value
  disable_on_destroy = false
}

# ─── Networking ─────────────────────────────────────────────────────────────
resource "google_compute_network" "main" {
  name                    = "ai-trading-vpc"
  auto_create_subnetworks = false
}

resource "google_compute_subnetwork" "gke" {
  name          = "gke-subnet"
  ip_cidr_range = "10.0.0.0/20"
  region        = var.region
  network       = google_compute_network.main.id
  secondary_ip_range {
    range_name    = "pods"
    ip_cidr_range = "10.1.0.0/16"
  }
  secondary_ip_range {
    range_name    = "services"
    ip_cidr_range = "10.2.0.0/20"
  }
}

# ─── Artifact Registry ──────────────────────────────────────────────────────
resource "google_artifact_registry_repository" "api" {
  location      = var.region
  repository_id = "ai-trading-api"
  format        = "DOCKER"
  description   = "AI Trading API images"
}

# ─── GKE ─────────────────────────────────────────────────────────────────────
resource "google_container_cluster" "main" {
  name     = "ai-trading-gke"
  location = "${var.region}-a"

  network    = google_compute_network.main.name
  subnetwork = google_compute_subnetwork.gke.name

  ip_allocation_policy {
    cluster_secondary_range_name  = "pods"
    services_secondary_range_name = "services"
  }

  remove_default_node_pool = true
  initial_node_count       = 1

  workload_identity_config {
    workload_pool = "${var.project}.svc.id.goog"
  }
}

resource "google_container_node_pool" "primary" {
  name     = "primary"
  cluster  = google_container_cluster.main.name
  location = "${var.region}-a"
  node_count = 3
  autoscaling {
    min_node_count = 1
    max_node_count = 10
  }
  node_config {
    machine_type = "e2-standard-4"
    oauth_scopes = ["https://www.googleapis.com/auth/cloud-platform"]
  }
}

resource "google_container_node_pool" "gpu" {
  name     = "gpu"
  cluster  = google_container_cluster.main.name
  location = "${var.region}-a"
  node_count = 0
  autoscaling {
    min_node_count = 0
    max_node_count = 5
  }
  node_config {
    machine_type = "g2-standard-4"
    guest_accelerator {
      type  = "nvidia-l4"
      count = 1
    }
    oauth_scopes = ["https://www.googleapis.com/auth/cloud-platform"]
    taint {
      key    = "nvidia.com/gpu"
      value  = "present"
      effect = "NO_SCHEDULE"
    }
  }
}

# ─── Cloud SQL Postgres ─────────────────────────────────────────────────────
resource "google_sql_database_instance" "main" {
  name             = "ai-trading-pg-${var.environment}"
  database_version = "POSTGRES_16"
  region           = var.region
  settings {
    tier              = "db-custom-4-16384"
    availability_type = "REGIONAL"
    disk_size         = 100
    disk_type         = "PD_SSD"
    backup_configuration {
      enabled                        = true
      point_in_time_recovery_enabled = true
      start_time                     = "03:00"
    }
    ip_configuration {
      ipv4_enabled = false
      private_network = google_compute_network.main.id
    }
  }
}

resource "google_sql_database" "trading" {
  name     = "trading"
  instance = google_sql_database_instance.main.name
}

# ─── Memorystore Redis ──────────────────────────────────────────────────────
resource "google_redis_instance" "main" {
  name           = "ai-trading-redis-${var.environment}"
  tier           = "STANDARD_HA"
  memory_size_gb = 4
  region         = var.region
  authorized_network = google_compute_network.main.id
  redis_version      = "REDIS_7_2"
}

# ─── Cloud Storage ───────────────────────────────────────────────────────────
resource "google_storage_bucket" "knowledge" {
  name          = "${var.project}-ai-trading-knowledge"
  location      = var.region
  force_destroy = false
  uniform_bucket_level_access = true
  versioning {
    enabled = true
  }
  lifecycle_rule {
    action { type = "SetStorageClass"; storage_class = "COLDLINE" }
    condition { age = 90 }
  }
}

# ─── BigQuery (feature store + eval data) ───────────────────────────────────
resource "google_bigquery_dataset" "main" {
  dataset_id                 = "ai_trading_${var.environment}"
  location                   = var.region
  delete_contents_on_destroy = false
}

resource "google_bigquery_table" "feature_store" {
  dataset_id = google_bigquery_dataset.main.dataset_id
  table_id   = "feature_store"
  time_partitioning { type = "DAY"; field = "event_ts" }
  schema = <<EOT
  entity_id:STRING,
  feature_name:STRING,
  feature_value:JSON,
  event_ts:TIMESTAMP
  EOT
}

resource "google_bigquery_table" "eval_results" {
  dataset_id = google_bigquery_dataset.main.dataset_id
  table_id   = "eval_results"
  time_partitioning { type = "DAY"; field = "ts" }
  schema = <<EOT
  run_id:STRING,
  experiment:STRING,
  metric:STRING,
  value:FLOAT,
  ts:TIMESTAMP
  EOT
}

# ─── Cloud Run (front door for stateless endpoints) ─────────────────────────
resource "google_cloud_run_service" "api" {
  name     = "ai-trading-api"
  location = var.region

  template {
    spec {
      containers {
        image = "${var.region}-docker.pkg.dev/${var.project}/ai-trading-api/api:2.0.0"
        ports { container_port = 8189 }
        env {
          name  = "APP_ENV"
          value = var.environment
        }
        resources {
          limits = { cpu = "2", memory = "4Gi" }
        }
      }
      container_concurrency = 80
    }
    metadata {
      annotations = {
        "run.googleapis.com/cpu-throttling" = "false"
        "autoscaling.knative.dev/minScale"  = "3"
        "autoscaling.knative.dev/maxScale"  = "100"
      }
    }
  }

  traffic {
    percent         = 100
    latest_revision = true
  }
}

# ─── Vertex AI Workbench (MLOps notebook host) ──────────────────────────────
resource "google_notebooks_instance" "mlops" {
  name         = "ai-trading-mlops"
  location     = "${var.region}-a"
  machine_type = "n1-standard-8"
  vm_image {
    project      = "deeplearning-platform"
    family       = "tf-latest-cpu"
  }
}

# ─── Monitoring ──────────────────────────────────────────────────────────────
resource "google_monitoring_alert_policy" "high_error_rate" {
  display_name = "AI Trading — High 5xx Error Rate"
  combiner     = "OR"

  condition_threshold {
    filter          = "metric.type=\"loadbalancing.googleapis.com/https/request_count\" AND metric.label.response_code_class=\"5xx\""
    threshold_value = 5
    comparison      = "COMPARISON_GT"
    duration        = "300s"

    aggregations {
      alignment_period   = "60s"
      per_series_aligner = "ALIGN_RATE"
    }
  }
}

# ─── Outputs ─────────────────────────────────────────────────────────────────
output "gke_name"        { value = google_container_cluster.main.name }
output "cloudsql_host"   { value = google_sql_database_instance.main.private_ip_address }
output "redis_host"      { value = google_redis_instance.main.host }
output "storage_bucket"  { value = google_storage_bucket.knowledge.name }
output "cloud_run_url"   { value = google_cloud_run_service.api.status[0].url }