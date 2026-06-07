from __future__ import annotations

import json
import logging
import os
import warnings
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

logger = logging.getLogger(__name__)

try:
    from evidently import ColumnMapping
    from evidently.report import Report
    from evidently.metric_preset import (
        DataDriftPreset,
        DataQualityPreset,
        TargetDriftPreset,
        RegressionPreset,
        ClassificationPreset,
        TextOverviewPreset,
    )
    from evidently.metrics import (
        DataDriftTable,
        ColumnDriftMetric,
        DatasetDriftMetric,
        RegressionQualityMetric,
        ClassificationQualityMetric,
        ColumnSummaryMetric,
        ColumnQuantileMetric,
        ColumnCorrelationsMetric,
        ConflictPredictionMetric,
        ConflictTargetMetric,
        EmbeddingsDriftMetric,
        TextDescriptorsDriftMetric,
    )
    from evidently.options import DataDriftOptions
    from evidently.test_suite import TestSuite
    from evidently.test_preset import (
        DataStabilityTestPreset,
        DataQualityTestPreset,
        NoTargetPerformanceTestPreset,
    )
    from evidently.tests import (
        TestColumnValueMean,
        TestColumnValueDrift,
        TestShareOfDriftedColumns,
        TestNumberOfDriftedColumns,
    )
    from evidently.ui.dashboards import DashboardPanel, PanelValue
    from evidently.ui.workspace import Workspace
    from evidently.ui.base import Project
    _EVIDENTLY_AVAILABLE = True
except ImportError:
    _EVIDENTLY_AVAILABLE = False
    Report = None
    TestSuite = None
    ColumnMapping = None

try:
    import pandas as pd
    _PANDAS_AVAILABLE = True
except ImportError:
    _PANDAS_AVAILABLE = False


@dataclass
class EvidentlyColumnMapping:
    target: Optional[str] = None
    prediction: Optional[str] = None
    id: Optional[str] = None
    datetime: Optional[str] = None
    numerical_features: Optional[List[str]] = None
    categorical_features: Optional[List[str]] = None
    text_features: Optional[List[str]] = None
    embeddings: Optional[Dict[str, str]] = None

    def to_evidently(self) -> Any:
        if not ColumnMapping:
            return None
        return ColumnMapping(
            target=self.target,
            prediction=self.prediction,
            id=self.id,
            datetime=self.datetime,
            numerical_features=self.numerical_features,
            categorical_features=self.categorical_features,
            text_features=self.text_features,
            embeddings=self.embeddings,
        )


@dataclass
class EvidentlyReportConfig:
    title: str = "Model Monitoring Report"
    metrics: List[str] = field(default_factory=lambda: ["data_drift", "data_quality"])
    column_mapping: Optional[EvidentlyColumnMapping] = None
    options: Optional[Dict[str, Any]] = None
    tags: List[str] = field(default_factory=list)
    include_tests: bool = False


class EvidentlyMonitor:
    def __init__(self, workspace_dir: Optional[str] = None):
        if not _EVIDENTLY_AVAILABLE:
            raise ImportError("Evidently AI is not installed. Install with: pip install evidently")

        self.workspace_dir = workspace_dir or "./evidently_workspace"
        self._workspace: Optional[Workspace] = None

    @property
    def workspace(self) -> Workspace:
        if self._workspace is None:
            self._workspace = Workspace(path=self.workspace_dir)
        return self._workspace

    # -- Data drift detection --------------------------------------------------

    def detect_data_drift(
        self,
        reference_data: Any,
        current_data: Any,
        column_mapping: Optional[EvidentlyColumnMapping] = None,
        drift_share: float = 0.5,
        stattest: Optional[str] = None,
        threshold: Optional[float] = None,
    ) -> Dict[str, Any]:
        try:
            mapping = column_mapping.to_evidently() if column_mapping else None

            data_drift_metrics = DataDriftPreset(
                columns=mapping.numerical_features + (mapping.categorical_features or []) if mapping else None,
                stattest=stattest or "wasserstein",
                threshold=threshold or 0.1,
            )

            report = Report(
                metrics=[
                    data_drift_metrics,
                    DatasetDriftMetric(),
                ],
                timestamp=datetime.now(),
            )
            report.run(reference_data=reference_data, current_data=current_data, column_mapping=mapping)

            return self._report_to_dict(report)
        except Exception as e:
            logger.error(f"Data drift detection failed: {e}")
            return {"error": str(e)}

    def detect_column_drift(
        self,
        reference_data: Any,
        current_data: Any,
        column_name: str,
        column_mapping: Optional[EvidentlyColumnMapping] = None,
    ) -> Dict[str, Any]:
        try:
            mapping = column_mapping.to_evidently() if column_mapping else None

            report = Report(
                metrics=[
                    ColumnDriftMetric(column_name=column_name),
                    ColumnSummaryMetric(column_name=column_name),
                ],
                timestamp=datetime.now(),
            )
            report.run(reference_data=reference_data, current_data=current_data, column_mapping=mapping)

            return self._report_to_dict(report)
        except Exception as e:
            logger.error(f"Column drift detection failed: {e}")
            return {"error": str(e)}

    def detect_embedding_drift(
        self,
        reference_data: Any,
        current_data: Any,
        embedding_name: str,
        column_mapping: Optional[EvidentlyColumnMapping] = None,
    ) -> Dict[str, Any]:
        try:
            mapping = column_mapping.to_evidently() if column_mapping else None

            report = Report(
                metrics=[
                    EmbeddingsDriftMetric(embedding_name=embedding_name),
                ],
                timestamp=datetime.now(),
            )
            report.run(reference_data=reference_data, current_data=current_data, column_mapping=mapping)

            return self._report_to_dict(report)
        except Exception as e:
            logger.error(f"Embedding drift detection failed: {e}")
            return {"error": str(e)}

    # -- Model quality monitoring ----------------------------------------------

    def evaluate_regression(
        self,
        reference_data: Any,
        current_data: Any,
        target: str,
        prediction: str,
        column_mapping: Optional[EvidentlyColumnMapping] = None,
    ) -> Dict[str, Any]:
        try:
            mapping = column_mapping or EvidentlyColumnMapping(target=target, prediction=prediction)
            report = Report(
                metrics=[RegressionPreset()],
                timestamp=datetime.now(),
            )
            report.run(reference_data=reference_data, current_data=current_data, column_mapping=mapping.to_evidently())

            return self._report_to_dict(report)
        except Exception as e:
            logger.error(f"Regression evaluation failed: {e}")
            return {"error": str(e)}

    def evaluate_classification(
        self,
        reference_data: Any,
        current_data: Any,
        target: str,
        prediction: str,
        probas: Optional[str] = None,
        column_mapping: Optional[EvidentlyColumnMapping] = None,
    ) -> Dict[str, Any]:
        try:
            if column_mapping:
                column_mapping.prediction = prediction
            else:
                column_mapping = EvidentlyColumnMapping(target=target, prediction=prediction)

            report = Report(
                metrics=[ClassificationPreset()],
                timestamp=datetime.now(),
            )
            report.run(
                reference_data=reference_data,
                current_data=current_data,
                column_mapping=column_mapping.to_evidently(),
            )
            return self._report_to_dict(report)
        except Exception as e:
            logger.error(f"Classification evaluation failed: {e}")
            return {"error": str(e)}

    def evaluate_text_descriptors(
        self,
        reference_data: Any,
        current_data: Any,
        text_columns: List[str],
        column_mapping: Optional[EvidentlyColumnMapping] = None,
    ) -> Dict[str, Any]:
        try:
            if column_mapping:
                column_mapping.text_features = text_columns
            else:
                column_mapping = EvidentlyColumnMapping(text_features=text_columns)

            report = Report(
                metrics=[TextOverviewPreset()],
                timestamp=datetime.now(),
            )
            report.run(reference_data=reference_data, current_data=current_data, column_mapping=column_mapping.to_evidently())

            return self._report_to_dict(report)
        except Exception as e:
            logger.error(f"Text descriptors evaluation failed: {e}")
            return {"error": str(e)}

    # -- Report generation -----------------------------------------------------

    def generate_report(
        self,
        reference_data: Any,
        current_data: Any,
        config: Optional[EvidentlyReportConfig] = None,
    ) -> Dict[str, Any]:
        cfg = config or EvidentlyReportConfig()
        mapping = cfg.column_mapping.to_evidently() if cfg.column_mapping else None

        metrics = []
        for m in cfg.metrics:
            metric_obj = self._get_metric(m)
            if metric_obj:
                metrics.extend(metric_obj if isinstance(metric_obj, list) else [metric_obj])

        if not metrics:
            logger.warning("No valid metrics specified")
            return {"error": "No valid metrics"}

        report = Report(
            metrics=metrics,
            timestamp=datetime.now(),
            tags=cfg.tags,
        )
        report.run(
            reference_data=reference_data,
            current_data=current_data,
            column_mapping=mapping,
        )

        if cfg.include_tests:
            suite = TestSuite(
                tests=[
                    DataStabilityTestPreset(),
                    DataQualityTestPreset(),
                ],
                timestamp=datetime.now(),
            )
            suite.run(
                reference_data=reference_data,
                current_data=current_data,
                column_mapping=mapping,
            )
            return {
                "report": self._report_to_dict(report),
                "test_suite": self._suite_to_dict(suite),
            }

        return self._report_to_dict(report)

    def _get_metric(self, metric_name: str) -> Any:
        presets = {
            "data_drift": [DataDriftPreset()],
            "data_quality": [DataQualityPreset()],
            "target_drift": [TargetDriftPreset()],
            "regression": [RegressionPreset()],
            "classification": [ClassificationPreset()],
            "text_overview": [TextOverviewPreset()],
        }
        individual = {
            "column_drift": ColumnDriftMetric(),
            "dataset_drift": DatasetDriftMetric(),
        }
        result = presets.get(metric_name) or individual.get(metric_name)
        if result is None:
            logger.warning(f"Unknown metric: {metric_name}")
        return result

    # -- Test suite ------------------------------------------------------------

    def run_tests(
        self,
        reference_data: Any,
        current_data: Any,
        column_mapping: Optional[EvidentlyColumnMapping] = None,
    ) -> Dict[str, Any]:
        try:
            mapping = column_mapping.to_evidently() if column_mapping else None

            suite = TestSuite(
                tests=[
                    DataStabilityTestPreset(),
                    DataQualityTestPreset(),
                    NoTargetPerformanceTestPreset() if mapping and mapping.target else None,
                    TestShareOfDriftedColumns(),
                    TestNumberOfDriftedColumns(),
                ],
                timestamp=datetime.now(),
            )
            suite.run(
                reference_data=reference_data,
                current_data=current_data,
                column_mapping=mapping,
            )

            return self._suite_to_dict(suite)
        except Exception as e:
            logger.error(f"Test suite run failed: {e}")
            return {"error": str(e)}

    # -- Dashboard integration -------------------------------------------------

    def create_project(
        self,
        name: str,
        description: Optional[str] = None,
    ) -> str:
        try:
            project = self.workspace.create_project(name, description=description or "")
            logger.info(f"Evidently project '{name}' created (id={project.id})")
            return project.id
        except Exception as e:
            logger.error(f"Failed to create project: {e}")
            return ""

    def add_report_to_project(
        self,
        project_id: str,
        report: Dict[str, Any],
    ) -> bool:
        try:
            project = self.workspace.get_project(project_id)
            if project:
                project.add_report(report)
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to add report to project: {e}")
            return False

    def run_dashboard(
        self,
        host: str = "0.0.0.0",
        port: int = 8080,
    ) -> None:
        try:
            from evidently.ui.server import run_server
            logger.info(f"Starting Evidently dashboard on {host}:{port}")
            run_server(workspace=self.workspace_dir, host=host, port=port)
        except ImportError:
            logger.error("Evidently dashboard server not available")
        except Exception as e:
            logger.error(f"Failed to run dashboard: {e}")

    # -- Column mapping helpers ------------------------------------------------

    def create_column_mapping(
        self,
        target: Optional[str] = None,
        prediction: Optional[str] = None,
        numerical_features: Optional[List[str]] = None,
        categorical_features: Optional[List[str]] = None,
        text_features: Optional[List[str]] = None,
        datetime_column: Optional[str] = None,
        id_column: Optional[str] = None,
        embeddings: Optional[Dict[str, str]] = None,
    ) -> EvidentlyColumnMapping:
        return EvidentlyColumnMapping(
            target=target,
            prediction=prediction,
            numerical_features=numerical_features,
            categorical_features=categorical_features,
            text_features=text_features,
            datetime=datetime_column,
            id=id_column,
            embeddings=embeddings,
        )

    # -- Serialization helpers -------------------------------------------------

    def save_report(self, report_data: Dict[str, Any], path: str) -> None:
        with open(path, "w") as f:
            json.dump(report_data, f, indent=2, default=str)
        logger.info(f"Report saved to {path}")

    def load_report(self, path: str) -> Dict[str, Any]:
        with open(path) as f:
            return json.load(f)

    def _report_to_dict(self, report: Any) -> Dict[str, Any]:
        try:
            result = report.as_dict()
            result["metrics"] = [
                {
                    "name": m.get("metric", {}).get("name", str(m)),
                    "result": m.get("result", {}),
                }
                for m in result.get("metrics", [])
            ]
            return result
        except Exception as e:
            return {"error": f"Serialization failed: {e}"}

    def _suite_to_dict(self, suite: Any) -> Dict[str, Any]:
        try:
            result = suite.as_dict()
            return result
        except Exception as e:
            return {"error": f"Serialization failed: {e}"}

    def __repr__(self) -> str:
        return f"EvidentlyMonitor(workspace='{self.workspace_dir}')"


class DataDriftDetector:
    def __init__(self, monitor: EvidentlyMonitor):
        self._monitor = monitor

    def check(self, reference, current, columns: Optional[List[str]] = None) -> Dict[str, Any]:
        cm = None
        if columns:
            cm = EvidentlyColumnMapping(
                numerical_features=columns,
            )
        return self._monitor.detect_data_drift(reference, current, column_mapping=cm)

    def is_drifted(self, drift_report: Dict[str, Any], threshold: float = 0.5) -> bool:
        if "error" in drift_report:
            return False
        for metric in drift_report.get("metrics", []):
            result = metric.get("result", {})
            if result.get("drift_share", 0) > threshold:
                return True
        return False


class ModelQualityMonitor:
    def __init__(self, monitor: EvidentlyMonitor):
        self._monitor = monitor

    def evaluate(self, reference, current, target: str, prediction: str, task: str = "regression") -> Dict[str, Any]:
        if task == "regression":
            return self._monitor.evaluate_regression(reference, current, target, prediction)
        elif task in ("classification", "binary", "multiclass"):
            return self._monitor.evaluate_classification(reference, current, target, prediction)
        else:
            logger.error(f"Unknown task type: {task}")
            return {"error": f"Unknown task type: {task}"}
