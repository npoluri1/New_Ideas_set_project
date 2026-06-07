from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Sequence, Union

logger = logging.getLogger(__name__)

try:
    import whylabs
    from whylabs import WhyLabsClient
    from whylogs import WhyLogs
    from whylogs.core import DatasetProfile, DatasetProfileView
    from whylogs.core.statistics import (
        ColumnProfileView,
        NumberSummary,
        StringSummary,
    )
    from whylogs.viz import ProfileVisualizer
    _WHYLABS_AVAILABLE = True
except ImportError:
    _WHYLABS_AVAILABLE = False
    WhyLabsClient = None

try:
    import whylogs as why
    from whylogs.core.schema import DatasetSchema
    from whylogs.core.metrics import MetricConfig
    _WHYLOGS_AVAILABLE = True
except ImportError:
    _WHYLOGS_AVAILABLE = False

try:
    import pandas as pd
    _PANDAS_AVAILABLE = True
except ImportError:
    _PANDAS_AVAILABLE = False


@dataclass
class WhyLabsConfig:
    org_id: Optional[str] = None
    api_key: Optional[str] = None
    endpoint: str = "https://api.whylabsapp.com"
    default_dataset_id: Optional[str] = None


@dataclass
class WhyLabsAlertConfig:
    dataset_id: str = "default"
    metric: str = "accuracy"
    threshold: float = 0.8
    direction: str = "above"
    severity: str = "warn"
    min_notification_interval: int = 3600


class WhyLabsMonitor:
    def __init__(self, config: Optional[WhyLabsConfig] = None):
        if not _WHYLABS_AVAILABLE:
            raise ImportError("WhyLabs SDK is not installed. Install with: pip install whylabs")

        self.config = config or WhyLabsConfig()
        self._org_id = self.config.org_id or os.getenv("WHYLABS_ORG_ID")
        self._api_key = self.config.api_key or os.getenv("WHYLABS_API_KEY")
        self._client: Optional[WhyLabsClient] = None

    @property
    def client(self) -> WhyLabsClient:
        if self._client is None:
            self._client = WhyLabsClient(
                org_id=self._org_id,
                api_key=self._api_key,
                endpoint=self.config.endpoint,
            )
        return self._client

    # -- Profile logging -------------------------------------------------------

    def log_profile(
        self,
        dataset_id: Optional[str] = None,
        data: Optional[Any] = None,
        profile: Optional[Any] = None,
        schema: Optional[Any] = None,
        tags: Optional[Dict[str, str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        try:
            did = dataset_id or self.config.default_dataset_id
            if not did:
                raise ValueError("dataset_id is required")

            if profile is None and data is not None:
                profile = why.log(data, schema=schema)
                profile = profile.profile

            if profile is None:
                raise ValueError("Either data or profile must be provided")

            if tags:
                for k, v in tags.items():
                    profile.set_tag(k, v)
            if metadata:
                profile.set_metadata(json.dumps(metadata))

            self.client.log_profile(dataset_id=did, profile=profile)
            logger.info(f"Profile logged to WhyLabs dataset '{did}'")
            return {"success": True, "dataset_id": did}

        except Exception as e:
            logger.error(f"Failed to log profile: {e}")
            return {"success": False, "error": str(e)}

    def log_dataframe(
        self,
        df: Any,
        dataset_id: Optional[str] = None,
        schema: Optional[Any] = None,
        tags: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        if not _PANDAS_AVAILABLE:
            return {"success": False, "error": "pandas not available"}

        return self.log_profile(
            dataset_id=dataset_id,
            data=df,
            schema=schema,
            tags=tags,
        )

    def log_batch(
        self,
        dataset_id: Optional[str] = None,
        data_batches: Optional[List[Any]] = None,
        profile_batches: Optional[List[Any]] = None,
    ) -> List[Dict[str, Any]]:
        results = []
        if data_batches:
            for batch in data_batches:
                results.append(self.log_dataframe(batch, dataset_id=dataset_id))
        if profile_batches:
            for profile in profile_batches:
                results.append(self.log_profile(dataset_id=dataset_id, profile=profile))
        return results

    # -- Data drift detection --------------------------------------------------

    def get_drift_report(
        self,
        dataset_id: str,
        reference_profile_id: Optional[str] = None,
        target_profile_id: Optional[str] = None,
        columns: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        try:
            report = self.client.get_drift_report(
                dataset_id=dataset_id,
                reference_profile_id=reference_profile_id,
                target_profile_id=target_profile_id,
                columns=columns,
            )
            return report
        except Exception as e:
            logger.error(f"Failed to get drift report: {e}")
            return {}

    def get_drift_summary(
        self,
        dataset_id: str,
        columns: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        try:
            report = self.get_drift_report(dataset_id=dataset_id, columns=columns)
            summaries = []
            for col, metrics in report.items():
                if isinstance(metrics, dict):
                    summaries.append({
                        "column": col,
                        "drift_score": metrics.get("drift_score", 0.0),
                        "drifted": metrics.get("drift_score", 0.0) > 0.5,
                    })
            return summaries
        except Exception as e:
            logger.error(f"Failed to get drift summary: {e}")
            return []

    # -- Model performance monitoring ------------------------------------------

    def log_metrics(
        self,
        dataset_id: str,
        metrics: Dict[str, float],
        timestamp: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        try:
            self.client.log_metrics(
                dataset_id=dataset_id,
                metrics=metrics,
                timestamp=timestamp or datetime.utcnow(),
            )
            return {"success": True}
        except Exception as e:
            logger.error(f"Failed to log metrics: {e}")
            return {"success": False, "error": str(e)}

    def get_metric_history(
        self,
        dataset_id: str,
        metric: str,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
    ) -> List[Dict[str, Any]]:
        try:
            history = self.client.get_metric_history(
                dataset_id=dataset_id,
                metric=metric,
                from_date=from_date,
                to_date=to_date,
            )
            return [
                {"timestamp": h.timestamp, "value": h.value}
                for h in history
            ]
        except Exception as e:
            logger.error(f"Failed to get metric history: {e}")
            return []

    # -- Segment analysis ------------------------------------------------------

    def log_segment(
        self,
        dataset_id: str,
        segment_tags: Dict[str, str],
        data: Optional[Any] = None,
        profile: Optional[Any] = None,
    ) -> Dict[str, Any]:
        try:
            if profile is None and data is not None:
                profile = why.log(data).profile

            if profile is None:
                raise ValueError("Either data or profile must be provided")

            self.client.log_segment(
                dataset_id=dataset_id,
                segment_tags=segment_tags,
                profile=profile,
            )
            return {"success": True, "segment": segment_tags}
        except Exception as e:
            logger.error(f"Failed to log segment: {e}")
            return {"success": False, "error": str(e)}

    def get_segment_drift(
        self,
        dataset_id: str,
        segment_tags: Dict[str, str],
        columns: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        try:
            return self.client.get_segment_drift(
                dataset_id=dataset_id,
                segment_tags=segment_tags,
                columns=columns,
            )
        except Exception as e:
            logger.error(f"Failed to get segment drift: {e}")
            return {}

    # -- Profile management ----------------------------------------------------

    def list_profiles(
        self,
        dataset_id: str,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        try:
            profiles = self.client.list_profiles(dataset_id=dataset_id, limit=limit)
            return [
                {
                    "id": p.id,
                    "timestamp": p.timestamp.isoformat() if p.timestamp else None,
                    "tags": p.tags,
                }
                for p in profiles
            ]
        except Exception as e:
            logger.error(f"Failed to list profiles: {e}")
            return []

    def get_profile(
        self,
        dataset_id: str,
        profile_id: str,
    ) -> Optional[Dict[str, Any]]:
        try:
            profile = self.client.get_profile(dataset_id=dataset_id, profile_id=profile_id)
            return {
                "id": profile.id,
                "timestamp": profile.timestamp.isoformat() if profile.timestamp else None,
                "columns": {
                    name: {
                        "count": col_view.get_count(),
                        "types": col_view.get_types(),
                    }
                    for name, col_view in profile.get_columns().items()
                } if hasattr(profile, "get_columns") else {},
            }
        except Exception as e:
            logger.error(f"Failed to get profile {profile_id}: {e}")
            return None

    # -- Alert configuration ---------------------------------------------------

    def create_alert(
        self,
        config: WhyLabsAlertConfig,
    ) -> Dict[str, Any]:
        try:
            alert = self.client.create_alert(
                dataset_id=config.dataset_id,
                metric=config.metric,
                threshold=config.threshold,
                direction=config.direction,
                severity=config.severity,
                min_notification_interval=config.min_notification_interval,
            )
            return {"success": True, "alert_id": alert.id if hasattr(alert, "id") else None}
        except Exception as e:
            logger.error(f"Failed to create alert: {e}")
            return {"success": False, "error": str(e)}

    def list_alerts(self, dataset_id: str) -> List[Dict[str, Any]]:
        try:
            alerts = self.client.list_alerts(dataset_id=dataset_id)
            return [
                {
                    "id": a.id,
                    "metric": a.metric,
                    "threshold": a.threshold,
                    "direction": a.direction,
                    "severity": a.severity,
                    "enabled": a.enabled,
                }
                for a in alerts
            ]
        except Exception as e:
            logger.error(f"Failed to list alerts: {e}")
            return []

    def delete_alert(self, dataset_id: str, alert_id: str) -> bool:
        try:
            self.client.delete_alert(dataset_id=dataset_id, alert_id=alert_id)
            return True
        except Exception as e:
            logger.error(f"Failed to delete alert {alert_id}: {e}")
            return False

    # -- Dataset management ----------------------------------------------------

    def create_dataset(
        self,
        dataset_id: str,
        name: Optional[str] = None,
        model_type: str = "regression",
        schema: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        try:
            self.client.create_dataset(
                dataset_id=dataset_id,
                name=name or dataset_id,
                model_type=model_type,
                schema=schema or {},
            )
            return {"success": True, "dataset_id": dataset_id}
        except Exception as e:
            logger.error(f"Failed to create dataset: {e}")
            return {"success": False, "error": str(e)}

    def __repr__(self) -> str:
        return f"WhyLabsMonitor(org='{self._org_id}')"


class ProfileLogger:
    def __init__(self, monitor: WhyLabsMonitor, dataset_id: str):
        self._monitor = monitor
        self._dataset_id = dataset_id

    def log(self, data: Any, tags: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        return self._monitor.log_dataframe(data, dataset_id=self._dataset_id, tags=tags)
