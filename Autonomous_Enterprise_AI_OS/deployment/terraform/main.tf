terraform {
  required_version = ">= 1.5"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
    kubernetes = { source = "hashicorp/kubernetes", version = "~> 2.0" }
    helm = { source = "hashicorp/helm", version = "~> 2.0" }
  }
}

provider "aws" { region = var.aws_region }

module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "~> 5.0"
  name = "aios-${var.environment}"
  cidr = "10.0.0.0/16"
  azs = ["${var.aws_region}a", "${var.aws_region}b", "${var.aws_region}c"]
  private_subnets = ["10.0.1.0/24", "10.0.2.0/24", "10.0.3.0/24"]
  public_subnets  = ["10.0.101.0/24", "10.0.102.0/24", "10.0.103.0/24"]
  enable_nat_gateway = true
  enable_dns_hostnames = true
}

module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "~> 20.0"
  cluster_name    = "aios-${var.environment}"
  cluster_version = "1.30"
  vpc_id     = module.vpc.vpc_id
  subnet_ids = module.vpc.private_subnets
  enable_cluster_creator_admin_permissions = true
  node_groups = {
    agents = {
      desired_size   = var.agent_node_count
      min_size       = 1
      max_size       = 10
      instance_types = ["m6i.large", "m6i.xlarge"]
      labels = { workload = "agents" }
    }
    services = {
      desired_size   = 2
      min_size       = 1
      max_size       = 5
      instance_types = ["m6i.large"]
      labels = { workload = "services" }
    }
  }
}

resource "aws_msk_cluster" "aios" {
  cluster_name           = "aios-${var.environment}"
  kafka_version          = "3.7.0"
  number_of_broker_nodes = 3
  broker_node_group_info {
    instance_type   = "kafka.m5.large"
    client_subnets  = module.vpc.private_subnets
    security_groups = [aws_security_group.kafka.id]
  }
}

resource "aws_elasticache_replication_group" "aios" {
  replication_group_id = "aios-${var.environment}"
  description          = "AI OS Redis"
  node_type            = "cache.r6g.large"
  num_cache_clusters   = 2
  parameter_group_name = "default.redis7"
  subnet_group_name    = aws_elasticache_subnet_group.main.name
  security_group_ids   = [aws_security_group.redis.id]
}

resource "aws_db_instance" "aios" {
  identifier        = "aios-${var.environment}"
  engine            = "postgres"
  engine_version    = "16.3"
  instance_class    = "db.r6g.large"
  allocated_storage = 100
  db_name  = "aios"
  username = var.db_username
  password = var.db_password
  vpc_security_group_ids = [aws_security_group.rds.id]
  db_subnet_group_name   = aws_db_subnet_group.main.name
  backup_retention_period = 30
  storage_encrypted = true
}

output "cluster_endpoint" { value = module.eks.cluster_endpoint }
output "kafka_brokers"    { value = aws_msk_cluster.aios.bootstrap_brokers }
output "redis_endpoint"   { value = aws_elasticache_replication_group.aios.primary_endpoint_address }
output "rds_endpoint"     { value = aws_db_instance.aios.endpoint }
