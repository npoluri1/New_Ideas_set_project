# AUTO-DOCUMENTATION: logical comments: Makefile
# Purpose: Declare environment, deployment, build, or operational settings consumed by the project.
# Reading order: inputs and defaults first; service/resource definitions and execution commands follow.
# ─── Makefile: AI Trading Intelligence System ──────────────────────────────

.PHONY: help install dev test lint typecheck docker-build docker-run compose-up compose-down clean terraform-init terraform-apply k8s-apply mlops-train mlops-eval deploy-aws deploy-azure deploy-gcp dashboard

PYTHON     := python3.11
DOCKER_REG ?= ghcr.io/your-org
IMAGE_TAG  ?= $(shell git rev-parse --short HEAD)

help:           ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-22s\033[0m %s\n", $$1, $$2}'

install:        ## Install Python deps
	$(PYTHON) -m pip install -U pip
	$(PYTHON) -m pip install -r requirements.txt

dev:            ## Run dev server (port 8189)
	uvicorn main:app --reload --host 0.0.0.0 --port 8189

test:           ## Run unit tests
	pytest tests/ -v --cov=src --cov-report=term-missing

lint:           ## Run ruff
	ruff check src/ main.py tests/

typecheck:      ## Run mypy
	mypy --ignore-missing-imports src/ main.py

docker-build:   ## Build production image
	docker build -f docker/Dockerfile.prod -t ai-trading:$(IMAGE_TAG) -t ai-trading:latest .

docker-run:     ## Run production container
	docker run --rm -p 8189:8189 --env-file .env ai-trading:latest

compose-up:     ## docker-compose up (full stack)
	docker compose -f docker/docker-compose.dev.yml up -d

compose-down:   ## docker-compose down
	docker compose -f docker/docker-compose.dev.yml down

compose-prod-up:    ## docker-compose prod up
	docker compose -f docker/docker-compose.prod.yml up -d

compose-prod-down:  ## docker-compose prod down
	docker compose -f docker/docker-compose.prod.yml down

clean:          ## Remove caches + build artefacts
	rm -rf .venv .pytest_cache .ruff_cache .mypy_cache __pycache__ */__pycache__ */*/__pycache__

terraform-init: ## Init all 3 cloud Terraform configs
	cd terraform/aws   && terraform init
	cd terraform/azure && terraform init
	cd terraform/gcp   && terraform init

terraform-apply: ## Plan + apply all 3 clouds
	cd terraform/aws   && terraform apply -auto-approve
	cd terraform/azure && terraform apply -auto-approve
	cd terraform/gcp   && terraform apply -auto-approve

terraform-plan: ## Plan all 3 clouds
	cd terraform/aws   && terraform plan
	cd terraform/azure && terraform plan
	cd terraform/gcp   && terraform plan

k8s-apply:      ## Apply K8s manifests
	kubectl apply -f k8s/

k8s-delete:     ## Delete K8s manifests
	kubectl delete -f k8s/

deploy-aws:     ## Deploy to AWS
	python -c "from src.cloud import aws; \
	  from src.cloud.aws import AWSDeploymentPlan, deploy_to_aws; \
	  print(deploy_to_aws(AWSDeploymentPlan(name='prod', services=['bedrock','s3','eks'])))"

deploy-azure:   ## Deploy to Azure
	python -c "from src.cloud import azure; \
	  from src.cloud.azure import AzureDeploymentPlan, deploy_to_azure; \
	  print(deploy_to_azure(AzureDeploymentPlan(name='prod', services=['azure_openai','aks','cosmos_db'])))"

deploy-gcp:     ## Deploy to GCP
	python -c "from src.cloud import gcp; \
	  from src.cloud.gcp import GCPDeploymentPlan, deploy_to_gcp; \
	  print(deploy_to_gcp(GCPDeploymentPlan(name='prod', services=['vertex_ai_model_garden','cloud_run','firestore'])))"

mlops-train:    ## Start an MLOps experiment
	curl -fsS -X POST http://localhost:8189/api/v1/mlops/experiment/start \
	  -H "Content-Type: application/json" \
	  -d '{"name":"cli-test","params":{"lr":0.001}}'

mlops-eval:     ## Run benchmark suite
	curl -fsS http://localhost:8189/api/v1/evaluations/run

dashboard:      ## Open unified HTML dashboard
	@echo "Visit: http://localhost:8189/dashboard/"

.DEFAULT_GOAL := help