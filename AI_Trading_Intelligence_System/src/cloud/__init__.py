"""Cloud deployment orchestration (AWS / Azure / GCP).

All three clouds share the same interface so the FastAPI boot can iterate
them uniformly via ``get_all_catalogs()`` and ``stats()``.

Usage::

    from src.cloud import aws, azure, gcp
    plan = aws.AWSDeploymentPlan(name="prod", services=["bedrock", "s3", "eks"])
    render = aws.deploy_to_aws(plan)
"""
# AUTO-DOCUMENTATION: logical comments: src/cloud/__init__.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from . import aws, azure, gcp  # noqa: F401

__all__ = ["aws", "azure", "gcp"]


# Purpose: Define the function `get_all_catalogs` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def get_all_catalogs() -> dict:
    return {
        "aws": aws.get_service_catalog(),
        "azure": azure.get_service_catalog(),
        "gcp": gcp.get_service_catalog(),
        "total_services": (
            aws.stats()["services_supported"]
            + azure.stats()["services_supported"]
            + gcp.stats()["services_supported"]
        ),
    }


# Purpose: Define the function `stats` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def stats() -> dict:
    return get_all_catalogs()