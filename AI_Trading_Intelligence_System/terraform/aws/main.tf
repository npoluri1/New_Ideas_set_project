# AUTO-DOCUMENTATION: logical comments: terraform/aws/main.tf
# Purpose: Declare environment, deployment, build, or operational settings consumed by the project.
# Reading order: inputs and defaults first; service/resource definitions and execution commands follow.
# ─── Terraform: AI Trading Intelligence System on AWS ──────────────────────
# Provisions: VPC, ALB, ECS Fargate service, ECR, S3, DynamoDB, CloudWatch,
# IAM, Secrets Manager, EventBridge. Maps to FastAPI service in main.py.

terraform {
  required_version = ">= 1.7"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.40" }
  }
  backend "s3" {
    bucket = "ai-trading-tfstate"
    key    = "prod/terraform.tfstate"
    region = "us-east-1"
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = {
      Project     = "AI-Trading"
      Environment = var.environment
      ManagedBy   = "Terraform"
    }
  }
}

variable "region"      { default = "us-east-1" }
variable "environment" { default = "production" }
variable "app_image"   { default = "ai-trading:2.0.0" }
variable "app_count"   { default = 3 }

# ─── Networking ─────────────────────────────────────────────────────────────
resource "aws_vpc" "main" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  enable_dns_support   = true
}

resource "aws_subnet" "public_a" {
  vpc_id                  = aws_vpc.main.id
  cidr_block              = "10.0.1.0/24"
  availability_zone       = "${var.region}a"
  map_public_ip_on_launch = true
}

resource "aws_subnet" "public_b" {
  vpc_id                  = aws_vpc.main.id
  cidr_block              = "10.0.2.0/24"
  availability_zone       = "${var.region}b"
  map_public_ip_on_launch = true
}

resource "aws_internet_gateway" "main" { vpc_id = aws_vpc.main.id }

# ─── ECR + ECS Fargate ───────────────────────────────────────────────────────
resource "aws_ecr_repository" "api" {
  name                 = "ai-trading-api"
  image_tag_mutability = "IMMUTABLE"
  image_scanning_configuration { scan_on_push = true }
}

resource "aws_ecs_cluster" "main" {
  name = "ai-trading"
  setting {
    name  = "containerInsights"
    value = "enabled"
  }
}

resource "aws_ecs_task_definition" "api" {
  family                   = "ai-trading-api"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "2048"
  memory                   = "4096"
  execution_role_arn       = aws_iam_role.ecs_exec.arn
  task_role_arn            = aws_iam_role.ecs_task.arn

  container_definitions = jsonencode([{
    name      = "api"
    image     = "${aws_ecr_repository.api.repository_url}:2.0.0"
    essential = true
    portMappings = [{ containerPort = 8189, protocol = "tcp" }]
    environment = [
      { name = "APP_ENV",    value = var.environment },
      { name = "LOG_LEVEL",  value = "INFO" },
      { name = "AWS_REGION", value = var.region },
    ]
    secrets = [
      { name = "ANTHROPIC_API_KEY", valueFrom = aws_ssm_parameter.anthropic_key.arn },
      { name = "OPENAI_API_KEY",    valueFrom = aws_ssm_parameter.openai_key.arn },
    ]
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        "awslogs-group"         = aws_cloudwatch_log_group.api.name
        "awslogs-region"        = var.region
        "awslogs-stream-prefix" = "api"
      }
    }
  }])
}

resource "aws_ecs_service" "api" {
  name             = "ai-trading-api"
  cluster          = aws_ecs_cluster.main.id
  task_definition  = aws_ecs_task_definition.api.arn
  desired_count    = var.app_count
  launch_type      = "FARGATE"
  platform_version = "LATEST"

  network_configuration {
    subnets          = [aws_subnet.public_a.id, aws_subnet.public_b.id]
    security_groups  = [aws_security_group.api.id]
    assign_public_ip = true
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.api.arn
    container_name   = "api"
    container_port   = 8189
  }

  deployment_circuit_breaker { enable = true, rollback = true }
}

# ─── ALB ─────────────────────────────────────────────────────────────────────
resource "aws_lb" "main" {
  name               = "ai-trading-alb"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.alb.id]
  subnets            = [aws_subnet.public_a.id, aws_subnet.public_b.id]
}

resource "aws_lb_target_group" "api" {
  name        = "ai-trading-tg"
  port        = 8189
  protocol    = "HTTP"
  vpc_id      = aws_vpc.main.id
  target_type = "ip"
  health_check {
    path                = "/health"
    interval            = 30
    timeout             = 5
    healthy_threshold   = 2
    unhealthy_threshold = 3
    matcher             = "200"
  }
}

# ─── Storage ─────────────────────────────────────────────────────────────────
resource "aws_s3_bucket" "knowledge" {
  bucket = "ai-trading-knowledge-${var.environment}"
}
resource "aws_s3_bucket_versioning" "knowledge" {
  bucket = aws_s3_bucket.knowledge.id
  versioning_configuration { status = "Enabled" }
}
resource "aws_s3_bucket_public_access_block" "knowledge" {
  bucket                  = aws_s3_bucket.knowledge.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_dynamodb_table" "memory" {
  name           = "ai-trading-memory-${var.environment}"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "pk"
  range_key      = "sk"
  stream_enabled = true
  stream_view_type = "NEW_AND_OLD_IMAGES"

  attribute {
    name = "pk"; type = "S"
  }
  attribute {
    name = "sk"; type = "S"
  }
}

# ─── Observability ───────────────────────────────────────────────────────────
resource "aws_cloudwatch_log_group" "api" {
  name              = "/aws/ecs/ai-trading-api"
  retention_in_days = 30
}

resource "aws_cloudwatch_metric_alarm" "high_error_rate" {
  alarm_name          = "ai-trading-high-errors"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "2"
  threshold           = "5"
  metric_name         = "5XXError"
  namespace           = "AWS/ApplicationELB"
  period              = "60"
  statistic           = "Sum"
  dimensions = {
    LoadBalancer = aws_lb.main.arn_suffix
  }
  alarm_actions = [aws_sns_topic.alerts.arn]
}

resource "aws_sns_topic" "alerts" {
  name = "ai-trading-alerts"
}

# ─── IAM ─────────────────────────────────────────────────────────────────────
resource "aws_iam_role" "ecs_task" {
  name = "ai-trading-ecs-task"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = { Service = "ecs-tasks.amazonaws.com" }
      Action = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy" "ecs_task_bedrock" {
  role = aws_iam_role.ecs_task.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Effect = "Allow", Action = ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
        Resource = "*" },
      { Effect = "Allow", Action = ["s3:GetObject", "s3:PutObject"],
        Resource = "${aws_s3_bucket.knowledge.arn}/*" },
      { Effect = "Allow", Action = ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:Query", "dynamodb:UpdateItem"],
        Resource = aws_dynamodb_table.memory.arn },
    ]
  })
}

resource "aws_iam_role" "ecs_exec" {
  name = "ai-trading-ecs-exec"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = { Service = "ecs-tasks.amazonaws.com" }
      Action = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy_attachment" "ecs_exec" {
  role       = aws_iam_role.ecs_exec.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

# ─── Secrets (SSM Parameter Store) ───────────────────────────────────────────
resource "aws_ssm_parameter" "anthropic_key" {
  name  = "/ai-trading/anthropic-api-key"
  type  = "SecureString"
  value = "REPLACE_ME"
}

resource "aws_ssm_parameter" "openai_key" {
  name  = "/ai-trading/openai-api-key"
  type  = "SecureString"
  value = "REPLACE_ME"
}

# ─── Security Groups ─────────────────────────────────────────────────────────
resource "aws_security_group" "alb" {
  name   = "ai-trading-alb"
  vpc_id = aws_vpc.main.id
  ingress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
  egress { from_port = 0, to_port = 0, protocol = "-1", cidr_blocks = ["0.0.0.0/0"] }
}

resource "aws_security_group" "api" {
  name   = "ai-trading-api"
  vpc_id = aws_vpc.main.id
  ingress {
    from_port       = 8189
    to_port         = 8189
    protocol        = "tcp"
    security_groups = [aws_security_group.alb.id]
  }
  egress { from_port = 0, to_port = 0, protocol = "-1", cidr_blocks = ["0.0.0.0/0"] }
}

# ─── Outputs ─────────────────────────────────────────────────────────────────
output "alb_dns"        { value = aws_lb.main.dns_name }
output "ecr_repo"       { value = aws_ecr_repository.api.repository_url }
output "cluster_name"   { value = aws_ecs_cluster.main.name }
output "service_name"   { value = aws_ecs_service.api.name }
output "s3_knowledge"   { value = aws_s3_bucket.knowledge.bucket }
output "dynamo_memory"  { value = aws_dynamodb_table.memory.name }