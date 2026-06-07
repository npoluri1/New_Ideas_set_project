from __future__ import annotations

import logging
import time

from fastapi import APIRouter, HTTPException

from ..monitoring import available_tools
from .models import (
    ArizeTraceRequest,
    EvidentlyReportRequest,
    LangSmithTraceRequest,
    MonitoringResponse,
    PhoenixSessionRequest,
    WhyLabsProfileRequest,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/monitoring", tags=["monitoring"])


@router.post("/arize/trace", response_model=MonitoringResponse)
async def arize_trace(req: ArizeTraceRequest):
    start = time.perf_counter()
    try:
        from ..monitoring.arize_monitor import ArizeMonitor, ArizeConfig
        monitor = ArizeMonitor()
        result = monitor.log_inference(
            model_id=req.model_id, model_type=req.model_type,
            environment=req.environment, prediction_id=req.prediction_id,
            features=req.features, prediction=req.prediction, actual=req.actual,
            tags=req.tags,
        )
        elapsed = (time.perf_counter() - start) * 1000
        return MonitoringResponse(
            tool="arize", action="trace", success=True,
            result={"status": str(result)}, duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return MonitoringResponse(tool="arize", action="trace", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/whylabs/profile", response_model=MonitoringResponse)
async def whylabs_profile(req: WhyLabsProfileRequest):
    start = time.perf_counter()
    try:
        from ..monitoring.whylabs_monitor import WhyLabsMonitor, WhyLabsConfig
        import pandas as pd
        monitor = WhyLabsMonitor()
        df = pd.DataFrame(req.data)
        profile = monitor.log_profile(dataset_id=req.dataset_id, data=df)
        elapsed = (time.perf_counter() - start) * 1000
        return MonitoringResponse(
            tool="whylabs", action="profile", success=True,
            result={"profile_id": str(profile)}, duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return MonitoringResponse(tool="whylabs", action="profile", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/evidently/report", response_model=MonitoringResponse)
async def evidently_report(req: EvidentlyReportRequest):
    start = time.perf_counter()
    try:
        from ..monitoring.evidently_monitor import EvidentlyMonitor
        import pandas as pd
        monitor = EvidentlyMonitor()
        ref_df = pd.DataFrame(req.reference_data)
        cur_df = pd.DataFrame(req.current_data)
        report = monitor.generate_report(
            report_type=req.report_type, reference_data=ref_df,
            current_data=cur_df, column_mapping=req.column_mapping,
        )
        elapsed = (time.perf_counter() - start) * 1000
        return MonitoringResponse(
            tool="evidently", action="report", success=True,
            result={"report": str(report)} if not hasattr(report, "as_dict") else {"metrics": report.as_dict()},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return MonitoringResponse(tool="evidently", action="report", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/langsmith/trace", response_model=MonitoringResponse)
async def langsmith_trace(req: LangSmithTraceRequest):
    start = time.perf_counter()
    try:
        from ..monitoring.langsmith_monitor import LangSmithMonitor
        monitor = LangSmithMonitor(project_name=req.project)
        run = monitor.create_run(
            name=req.run_name, run_type=req.run_type,
            inputs=req.inputs, outputs=req.outputs,
            tags=req.tags, metadata=req.metadata,
        )
        monitor.end_run(run)
        elapsed = (time.perf_counter() - start) * 1000
        return MonitoringResponse(
            tool="langsmith", action="trace", success=True,
            result={"run_id": str(run.id) if hasattr(run, "id") else "traced"},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return MonitoringResponse(tool="langsmith", action="trace", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/phoenix/session", response_model=MonitoringResponse)
async def phoenix_session(req: PhoenixSessionRequest):
    start = time.perf_counter()
    try:
        from ..monitoring.phoenix_monitor import PhoenixMonitor, PhoenixConfig
        monitor = PhoenixMonitor()
        session = monitor.create_session(name=req.session_name)
        for trace_data in req.traces:
            monitor.log_trace(session=session, trace_data=trace_data)
        elapsed = (time.perf_counter() - start) * 1000
        return MonitoringResponse(
            tool="phoenix", action="session", success=True,
            result={"session": req.session_name, "traces_logged": len(req.traces)},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return MonitoringResponse(tool="phoenix", action="session", success=False, duration_ms=round(elapsed, 2), error=str(e))
